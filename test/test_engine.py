"""Tests of the measure, the bootstrap, the small classifier and the summary. The model is not needed."""
import json
import random
import re
import sys
from pathlib import Path
from types import SimpleNamespace as Box

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import claude
import evaluate
import score
from words import hits

READ_NOW = {"u1": 1, "u2": 1, "w1": 0, "w2": 0, "w3": 0}


def test_measure_on_cases_done_by_hand():
    assert evaluate.messages_ahead(["u1", "u2", "w1", "w2", "w3"], READ_NOW) == 0
    assert evaluate.messages_ahead(["w1", "w2", "w3", "u1", "u2"], READ_NOW) == 3
    assert evaluate.messages_ahead(["w1", "u1", "w2", "w3", "u2"], READ_NOW) == 2


def test_ties_keep_the_order_of_arrival():
    messages = [{"id": "w1", "n": 2}, {"id": "u1", "n": 3}, {"id": "w2", "n": 1}]
    assert evaluate.reading_order(messages, {"w1": 0, "u1": 0, "w2": 0}) == ["w2", "w1", "u1"]
    assert evaluate.reading_order(messages, {"w1": 0, "u1": 5, "w2": 0}) == ["u1", "w2", "w1"]


def test_bootstrap_finds_an_obvious_gap():
    low, high = evaluate.interval(np.ones((60, 240)))
    assert low == pytest.approx(240) and high == pytest.approx(240)


def test_bootstrap_does_not_find_a_gap_that_is_not_there():
    rng = np.random.default_rng(1)
    urgent = [f"u{i}" for i in range(60)]
    waiting = [f"w{i}" for i in range(240)]
    one, two = (list(rng.permutation(urgent + waiting)) for _ in range(2))
    low, high = evaluate.interval(evaluate.before(one, urgent, waiting) - evaluate.before(two, urgent, waiting))
    assert low < 0 < high


def test_word_list_handles_accents_and_plurals():
    assert hits("Nous sommes BLOQUÉES") == hits("nous sommes bloque") == 1
    assert hits("Merci pour le voyage") == 0


def test_small_classifier_never_sees_a_test_label():
    class PracticeOnly(dict):
        def __getitem__(self, key):
            assert key.startswith("p"), "a test label was read"
            return super().__getitem__(key)

    messages, labels, *_ = fake_data()
    practice = [m for m in messages if m["batch"] == "practice"]
    score.train_small(practice, PracticeOnly(labels["read_now"]))
    with pytest.raises(AssertionError):
        score.train_small(messages, labels["read_now"])


def test_the_test_is_scored_once(tmp_path, monkeypatch):
    messages, labels, *_ = fake_data()
    (tmp_path / "data").mkdir()
    (tmp_path / "results").mkdir()
    (tmp_path / "data/messages.json").write_text(json.dumps(messages))
    (tmp_path / "data/labels.json").write_text(json.dumps(labels))
    (tmp_path / "results/scores.json").write_text(json.dumps({"meta": {"stability": {}}}))
    for batch in ("--test", "--practice"):
        monkeypatch.setattr(sys, "argv", ["score.py", batch, "--root", str(tmp_path)])
        with pytest.raises(SystemExit, match="scored once"):
            score.main()

    (tmp_path / "results/claude.json").write_text("{}")
    monkeypatch.setattr(claude, "ROOT", tmp_path)
    monkeypatch.setitem(sys.modules, "anthropic", None)  # nothing here can reach the API
    monkeypatch.setattr(sys, "argv", ["claude.py", "--test"])
    with pytest.raises(SystemExit, match="scored once"):
        claude.main()
    monkeypatch.setattr(sys, "argv", ["claude.py", "--try", ""])
    with pytest.raises(SystemExit, match="2"):
        claude.main()


class FakeClaude:
    """Answers with the number written in the message, and keeps every request."""
    def __init__(self, stop_reason="end_turn"):
        self.requests, self.stop_reason, self.messages = [], stop_reason, self

    def create(self, **request):
        self.requests.append(request)
        number = request["messages"][0]["content"].split("\n")[1]
        if number == "no network":
            raise ConnectionError
        content = [Box(type="thinking", thinking=""), Box(type="text", text=json.dumps({"score": int(number)}))]
        return Box(stop_reason=self.stop_reason, usage=Box(input_tokens=1000, output_tokens=100), content=content)


def test_claude_reads_the_message_and_counts_the_cost():
    client = FakeClaude()
    score_, dollars, _ = claude.ask(client, "claude_help", "42")
    assert score_ == 42 and dollars == pytest.approx(0.00015)
    assert client.requests[0]["model"] == "claude-haiku-5-5"
    assert client.requests[0]["output_config"] == {"effort": "low", "format": {"type": "json_schema", "schema": claude.SCHEMA}}
    assert score.WORDINGS["help"][score.CHOSEN["help"]][0] in client.requests[0]["messages"][0]["content"]
    assert score.WORDINGS["feel"][score.CHOSEN["feel"]][0] in claude.QUESTIONS["claude_feel"]


@pytest.mark.parametrize("client, text", [(FakeClaude("refusal"), "42"), (FakeClaude("max_tokens"), "42"), (FakeClaude(), "900")])
def test_an_unusable_answer_is_not_a_score(client, text):
    assert claude.ask(client, "claude_help", text)[0] is None


def test_claude_is_never_asked_twice_and_stops_at_the_limit():
    client, answers = FakeClaude(), {}
    jobs = [(f"claude_help/t{n:03}/0", "claude_help", str(n)) for n in range(20)]
    claude.ask_all(client, jobs, answers, lambda: None, 1)
    claude.ask_all(client, jobs, answers, lambda: None, 1)
    assert len(client.requests) == 20
    assert [answers[key]["score"] for key, *_ in jobs] == list(range(20))
    with pytest.raises(SystemExit, match="limit"):
        claude.ask_all(FakeClaude(), jobs, {}, lambda: None, 0.001)


def test_a_failed_call_does_not_lose_the_answers_already_paid_for():
    client, answers, saved = FakeClaude(), {}, []
    jobs = [(f"claude_help/t{n:03}/0", "claude_help", str(n)) for n in range(15)]
    jobs.append(("claude_help/t015/0", "claude_help", "no network"))
    with pytest.raises(ConnectionError):
        claude.ask_all(client, jobs, answers, lambda: saved.append(len(answers)), 1)
    assert saved == [15] and len(client.requests) == 16


def fake_data():
    """Fictional numbers with many ties: 20 practice and 80 test messages."""
    rng = random.Random(7)
    messages, read_now, kinds = [], {}, {}
    scores = {name: {} for name in ("words", "feel", "small", "help", "claude_feel", "claude_help")}
    for batch, size in (("practice", 20), ("test", 80)):
        for n in range(1, size + 1):
            i = f"{batch[0]}{n:03}"
            read_now[i] = int(n % 4 == 0)
            kinds[i] = rng.choice(["urgent_calm", "urgent_plain"] if read_now[i] else ["wait_angry", "wait_plain"])
            messages.append({"id": i, "batch": batch, "writer": rng.choice("AB"), "n": n,
                             "fr": "je suis bloqué dehors" if read_now[i] else "merci pour le voyage"})
            for strength, name in enumerate(scores):
                scores[name][i] = rng.randint(0, 6) + strength * read_now[i]
    rng.shuffle(messages)
    scores["meta"] = {"ms_per_message": {"arrival": 0, "words": 0.1, "feel": 50, "small": 0.4, "help": 50, "claude_feel": 800,
                                         "claude_help": 800},
                      "stability": {"messages": 30, "runs": 10, "changed": 0}, "claude": {"model": "fake"}}
    return messages, {"by": "ai_readers", "read_now": read_now}, kinds, scores, "t004"


def real_data():
    names = ("data/messages.json", "data/labels.json", "data/kinds.json", "data/followed.json",
             "results/summary.json", "results/scores.json", "results/claude.json")
    missing = [name for name in names if not (ROOT / name).exists()]
    if missing:
        pytest.skip(f"no real data yet: {', '.join(missing)}")
    read = lambda name: json.loads((ROOT / name).read_text(encoding="utf-8"))
    messages, labels, kinds, followed, summary = (read(name) for name in names[:5])
    return messages, labels, kinds, evaluate.load_scores(read), followed["id"], summary


def slow_ahead(ids_urgent, ids_waiting, value, arrival):
    """Counts pair by pair, without building any order."""
    total = 0
    for u in ids_urgent:
        for w in ids_waiting:
            if value[w] > value[u] or (value[w] == value[u] and arrival[w] < arrival[u]):
                total += 1
    return total / len(ids_urgent)


@pytest.mark.parametrize("source", ["fake", "real"])
def test_summary_equals_a_slow_second_calculation(source):
    if source == "fake":
        messages, labels, kinds, scores, followed = fake_data()
        summary = evaluate.summarize(messages, labels, kinds, scores, followed)
    else:
        messages, labels, kinds, scores, followed, summary = real_data()

    test = {m["id"]: m for m in messages if m["batch"] == "test"}
    arrival = {i: m["n"] for i, m in test.items()}
    urgent = [i for i in test if labels["read_now"][i] == 1]
    waiting = [i for i in test if labels["read_now"][i] == 0]
    scores["arrival"] = dict.fromkeys(test, 0)
    assert summary["messages"] == len(test)
    assert summary["urgent"] == len(urgent)
    assert summary["followed"] == followed
    assert summary["labels_by"] == labels["by"]
    assert summary["stability"] == scores["meta"]["stability"]
    assert [m["id"] for m in summary["methods"]] == ["arrival", "words", "feel", "small", "help", "claude_feel", "claude_help"]

    exact = {}
    for method in summary["methods"]:
        value = scores[method["id"]]
        rank = {i: 1 + sum(value[j] > value[i] or (value[j] == value[i] and arrival[j] < arrival[i]) for j in test)
                for i in test}
        assert method["order"] == sorted(test, key=rank.get)
        assert method["followed_rank"] == rank[followed]
        needed = next(k for k in range(1, len(test) + 1)
                      if 10 * sum(rank[u] <= k for u in urgent) >= 9 * len(urgent))
        assert method["read_for_9_in_10"] == needed
        assert method["urgent_in_first_60"] == sum(rank[u] <= 60 for u in urgent)

        by_writer = {w: slow_ahead([u for u in urgent if test[u]["writer"] == w], waiting, value, arrival)
                     for w in "AB"}
        exact[method["id"]] = slow_ahead(urgent, waiting, value, arrival), by_writer
        assert method["ahead"] == pytest.approx(exact[method["id"]][0], abs=0.051)
        assert method["ahead_by_writer"] == pytest.approx(by_writer, abs=0.051)
        louder = slow_ahead([u for u in urgent if kinds[u] != "urgent_calm"],
                            [w for w in waiting if kinds[w] != "wait_angry"], value, arrival)
        assert method["ahead_without_calm_and_furious"] == pytest.approx(louder, abs=0.051)

    rng = np.random.default_rng(99)
    assert [(c["method"], c["against"]) for c in summary["comparisons"]] == [
        ("help", "arrival"), ("help", "words"), ("help", "feel"), ("help", "small"),
        ("claude_help", "claude_feel"), ("claude_help", "help"), ("claude_help", "small")]
    for comparison in summary["comparisons"]:
        name, method = comparison["against"], comparison["method"]
        gap = exact[name][0] - exact[method][0]
        assert comparison["gap"] == pytest.approx(gap, abs=0.051)
        signs = [exact[name][1][w] - exact[method][1][w] for w in "AB"]
        same = min(signs) > 0 or max(signs) < 0
        assert comparison["same_for_both_writers"] == same

        def later(value):
            return np.array([[(value[w], -arrival[w]) > (value[u], -arrival[u]) for w in waiting] for u in urgent], int)
        table = later(scores[name]) - later(scores[method])
        gaps = [table[rng.integers(len(urgent), size=len(urgent))][:, rng.integers(len(waiting), size=len(waiting))]
                .sum() / len(urgent) for _ in range(10_000)]
        low, high = np.percentile(gaps, [0.625, 99.375])
        margin = 0.1 + 0.06 * (high - low)  # two random draws never agree exactly
        assert comparison["low"] == pytest.approx(low, abs=margin)
        assert comparison["high"] == pytest.approx(high, abs=margin)
        if low > margin or high < -margin or low < -margin < margin < high:
            expected = None if not same else method if low > 0 else name if high < 0 else None
            assert comparison["winner"] == expected


def test_word_scores_come_from_the_current_list():
    messages, _, _, scores, _, _ = real_data()
    assert scores["words"] == {m["id"]: hits(m["fr"]) for m in messages}


def test_claude_scores_come_from_the_recorded_answers():
    read = lambda name: json.loads((ROOT / name).read_text(encoding="utf-8"))
    recorded, answers = read("results/claude.json"), read("results/claude-answers.json")
    test = sorted((m for m in read("data/messages.json") if m["batch"] == "test"), key=lambda m: m["n"])
    assert recorded == claude.results(answers, [m["id"] for m in test[::10]])


def test_the_readme_gives_the_recorded_figures():
    read = lambda name: json.loads((ROOT / name).read_text(encoding="utf-8"))
    readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").replace("\n> ", "\n").split())
    messages = {m["id"]: m["en"] for m in read("data/messages.json")}
    methods = {m["id"]: m for m in read("results/summary.json")["methods"]}
    croissant, oxygen = "t073", "t024"
    quotes = re.findall(r'"(…?)([^"]{60,}?)"', readme)[:2]
    assert [bool(followed) for followed, _ in quotes] == [True, False]
    for followed, quote in quotes:
        assert quote in messages[croissant if followed else oxygen], quote
    place = lambda method, i: methods[method]["order"].index(i) + 1
    assert (f"the croissant ranked {place('claude_feel', croissant)}th, the oxygen concentrator "
            f"{place('claude_feel', oxygen)}th") in readme
    assert (f"the concentrator jumped to {place('claude_help', oxygen)}th, and the croissant fell to "
            f"{place('claude_help', croissant)}th") in readme
    reached = {name: m["urgent_in_first_60"] for name, m in methods.items()}
    assert (f"all {reached['claude_help']} urgent messages made the top 60. With the wrong one, only "
            f"{reached['claude_feel']} did") in readme
    assert f"it found {reached['small']} of the 60" in readme
    for row, name in (('today?"**', "claude_help"), ("100 labelled messages", "small"), ("Word list", "words"),
                      ('feel?"', "claude_feel"), ("Order of arrival", "arrival")):
        assert re.search(rf"{re.escape(row)} \| \**{reached[name]}\b", readme), row
