"""Read the data and the scores, write results/summary.json."""
import argparse
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
METHODS = ("arrival", "words", "feel", "small", "help", "claude_feel", "claude_help")
PLANNED = {"help": ("arrival", "words", "feel", "small"),  # who is compared, and against whom: see PROTOCOL.md
           "claude_help": ("claude_feel", "help", "small")}
DRAWS = 10_000
SEED = 20261223
TAIL = (1 - 0.9875) / 2
CALM_AND_FURIOUS = ("urgent_calm", "wait_angry")


def reading_order(messages, scores):
    """Highest score first. Ties keep the order of arrival."""
    return [m["id"] for m in sorted(messages, key=lambda m: (-scores[m["id"]], m["n"]))]


def waiting_ahead(order, read_now):
    """For each urgent message, how many messages that can wait are placed before it."""
    ahead, waiting = {}, 0
    for i in order:
        if read_now[i]:
            ahead[i] = waiting
        else:
            waiting += 1
    return ahead


def messages_ahead(order, read_now):
    """The main measure: the average over the urgent messages. Lower is better."""
    return float(np.mean(list(waiting_ahead(order, read_now).values())))


def before(order, urgent, waiting):
    """Table of 0 and 1: is this waiting message placed before this urgent one?"""
    rank = {i: r for r, i in enumerate(order)}
    return np.array([[rank[w] < rank[u] for w in waiting] for u in urgent], dtype=float)


def interval(difference):
    """Paired bootstrap of the gap: urgent and waiting messages are drawn again separately."""
    rng = np.random.default_rng(SEED)
    urgent, waiting = difference.shape
    u = rng.multinomial(urgent, np.full(urgent, 1 / urgent), size=DRAWS)
    w = rng.multinomial(waiting, np.full(waiting, 1 / waiting), size=DRAWS)
    gaps = ((u @ difference) * w).sum(axis=1) / urgent
    return np.quantile(gaps, [TAIL, 1 - TAIL])


def read_for_9_in_10(order, read_now):
    """How many messages to read until 9 in 10 urgent ones have been seen."""
    ranks = [r for r, i in enumerate(order, 1) if read_now[i]]
    return ranks[int(np.ceil(0.9 * len(ranks))) - 1]


def load_scores(read):
    """The scores of the local methods and of Claude, together."""
    scores, claude = read("results/scores.json"), read("results/claude.json")
    meta = scores["meta"] | {"claude": claude["meta"]}
    meta["ms_per_message"] = meta["ms_per_message"] | claude["meta"]["ms_per_message"]
    return {**scores, **claude, "meta": meta}


def summarize(messages, labels, kinds, scores, followed):
    messages = sorted((m for m in messages if m["batch"] == "test"), key=lambda m: m["n"])
    read_now = {m["id"]: labels["read_now"][m["id"]] for m in messages}
    urgent = [i for i in read_now if read_now[i]]
    waiting = [i for i in read_now if not read_now[i]]
    writers = {w: [m["id"] for m in messages if m["writer"] == w and read_now[m["id"]]] for w in ("A", "B")}
    left_out = {i for i in read_now if kinds[i] in CALM_AND_FURIOUS}

    scores = {**scores, "arrival": {i: 0 for i in read_now}}
    orders = {name: reading_order(messages, scores[name]) for name in METHODS}

    methods, by_writer = [], {}
    for name in METHODS:
        order = orders[name]
        ahead = waiting_ahead(order, read_now)
        by_writer[name] = {w: float(np.mean([ahead[i] for i in ids])) for w, ids in writers.items()}
        methods.append({
            "id": name,
            "ahead": round(messages_ahead(order, read_now), 2),
            "ahead_by_writer": {w: round(value, 1) for w, value in by_writer[name].items()},
            "ahead_without_calm_and_furious": round(
                messages_ahead([i for i in order if i not in left_out], read_now), 1),
            "read_for_9_in_10": read_for_9_in_10(order, read_now),
            "urgent_in_first_60": sum(read_now[i] for i in order[:60]),
            "followed_rank": order.index(followed) + 1,
            "ms_per_message": scores["meta"]["ms_per_message"].get(name, 0),
            "order": order,
        })

    comparisons = []
    for method, name in ((method, name) for method in PLANNED for name in PLANNED[method]):
        difference = before(orders[name], urgent, waiting) - before(orders[method], urgent, waiting)
        low, high = interval(difference)
        a, b = (by_writer[name][w] - by_writer[method][w] for w in ("A", "B"))
        same = bool(a * b > 0)
        winner = method if low > 0 else name if high < 0 else None
        comparisons.append({
            "method": method,
            "against": name,
            "gap": round(float(difference.sum() / len(urgent)), 1),
            "low": round(float(low), 1),
            "high": round(float(high), 1),
            "same_for_both_writers": same,
            "winner": winner if same else None,
        })

    return {"labels_by": labels["by"], "messages": len(messages), "urgent": len(urgent), "followed": followed,
            "methods": methods, "comparisons": comparisons, "stability": scores["meta"]["stability"],
            "claude": scores["meta"]["claude"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    root = parser.parse_args().root
    read = lambda name: json.loads((root / name).read_text())
    summary = summarize(read("data/messages.json"), read("data/labels.json"), read("data/kinds.json"),
                        load_scores(read), read("data/followed.json")["id"])
    (root / "results/summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    for m in summary["methods"]:
        print(f'{m["id"]:12} {m["ahead"]:6} waiting messages ahead of an urgent one')
    for c in summary["comparisons"]:
        print(f'{c["method"]} against {c["against"]}: gap {c["gap"]} [{c["low"]}, {c["high"]}] winner: {c["winner"]}')


if __name__ == "__main__":
    main()
