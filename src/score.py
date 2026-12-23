"""Score every message with each method and write results/scores.json. Higher means read sooner."""
import argparse
import json
import time
from importlib.metadata import version
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline

from evaluate import messages_ahead, reading_order
from words import hits

ROOT = Path(__file__).resolve().parent.parent
MODEL = "fastino/GLiNER2.5-multi-Decide"
REVISION = "36e46e4c94b7307e8bd59b23b6dfa36519a23269"
SEED = 20261223

# Up to three wordings per question, compared on the practice batch only: (question, labels, label to score).
YES_NO = ["yes", "no"]
FEELINGS = ["positive", "negative", "neutral"]
WORDINGS = {
    "feel": {
        "a": ("What is the sentiment?", FEELINGS, "negative"),
        "b": ("How does this passenger feel?", FEELINGS, "negative"),
        "c": ("Quel est le sentiment ?", ["positif", "négatif", "neutre"], "négatif"),
    },
    "help": {
        "a": ("Does someone need help now?", YES_NO, "yes"),
        "b": ("Is someone at risk, or still stuck and in need of help today?", YES_NO, "yes"),
        "c": ("Does someone need help now?", {
            "yes": "Someone is at risk, or is still stuck and needs help today",
            "no": "The message can wait its turn, or the problem is over",
        }, "yes"),
    },
}
CHOSEN = {"feel": "b", "help": "b"}  # the best of each three on the practice batch


def load_model(folder):
    """The model from a local folder, or from the Hugging Face hub at the pinned revision."""
    from gliner2.classification import Classifier
    if folder:
        saved = folder / ".cache/huggingface/download/config.json.metadata"
        assert saved.read_text().split()[0] == REVISION, "the local model is not the pinned revision"
        return Classifier.from_pretrained(str(folder), device="cpu")
    return Classifier.from_pretrained(MODEL, revision=REVISION, device="cpu")


def ask(model, question, wording):
    """A function that gives the probability of the label to score, for one text."""
    from gliner2.classification import ClassificationSchema
    instruction, labels, target = WORDINGS[question][wording]
    schema = ClassificationSchema().single("answer", labels, instruction=instruction)
    return lambda text: round(model.score(text, schema).probability("answer", target), 6)


def small_classifier():
    return make_pipeline(TfidfVectorizer(ngram_range=(1, 2), strip_accents="unicode"),
                         LogisticRegression(class_weight="balanced"))


def cross_validate(messages, read_now):
    """Each practice message is scored by a classifier that has not seen its label."""
    texts, labels = [m["fr"] for m in messages], [read_now[m["id"]] for m in messages]
    folds = StratifiedKFold(5, shuffle=True, random_state=SEED)
    scores = cross_val_predict(small_classifier(), texts, labels, cv=folds, method="predict_proba")[:, 1]
    return {m["id"]: round(float(s), 6) for m, s in zip(messages, scores)}


def train_small(practice, read_now):
    """The small classifier, trained on the practice labels only."""
    assert all(m["batch"] == "practice" for m in practice)
    return small_classifier().fit([m["fr"] for m in practice], [read_now[m["id"]] for m in practice])


def score_all(messages, method):
    """Scores one message at a time, and the average time in milliseconds."""
    method(messages[0]["fr"])  # the first call is slower and is not timed
    start = time.perf_counter()
    scores = {m["id"]: method(m["fr"]) for m in messages}
    return scores, round((time.perf_counter() - start) * 1000 / len(messages), 2)


def practice_run(messages, read_now, model):
    found = {"words": score_all(messages, hits)[0], "small": cross_validate(messages, read_now)}
    for question, wordings in WORDINGS.items():
        for name in wordings:
            found[f"{question} {name}"] = score_all(messages, ask(model, question, name))[0]
    found["arrival"] = {m["id"]: 0 for m in messages}

    table = {}
    for label, part in (("first_60", messages[:60]), ("all", messages)):
        waiting = sum(not read_now[m["id"]] for m in part)
        print(f"\n{label}: {len(part)} messages, {waiting} can wait. Waiting messages ahead of an urgent one:")
        table[label] = {"messages": len(part), "waiting": waiting}
        for name, scores in found.items():
            table[label][name] = round(messages_ahead(reading_order(part, scores), read_now), 2)
            chosen = " (chosen)" if name in {f"{q} {w}" for q, w in CHOSEN.items()} else ""
            print(f"  {name:8} {table[label][name]:6}{chosen}")
    return {"words": found["words"], "small": found["small"],
            "feel": found[f'feel {CHOSEN["feel"]}'], "help": found[f'help {CHOSEN["help"]}'],
            "meta": {"chosen": CHOSEN, "practice": table}}


def test_run(practice, test, read_now, model):
    small = train_small(practice, read_now)
    methods = {
        "words": hits,
        "small": lambda text: round(float(small.predict_proba([text])[0, 1]), 6),
        "feel": ask(model, "feel", CHOSEN["feel"]),
        "help": ask(model, "help", CHOSEN["help"]),
    }
    scores, ms = {}, {"arrival": 0}
    for name, method in methods.items():
        scores[name], ms[name] = score_all(test, method)

    sample = test[::len(test) // 30][:30]
    runs = [score_all(sample, methods["help"])[0] for _ in range(10)]
    changed = sum(len({run[m["id"]] for run in runs}) > 1 for m in sample)
    meta = {
        "model": MODEL, "revision": REVISION, "ms_per_message": ms,
        "versions": {name: version(name) for name in ("gliner2", "torch", "transformers", "scikit-learn", "numpy")},
        "stability": {"messages": len(sample), "runs": len(runs), "changed": changed},
    }
    return scores, meta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    batch = parser.add_mutually_exclusive_group(required=True)
    batch.add_argument("--practice", action="store_true", help="score the practice batch and compare the wordings")
    batch.add_argument("--test", action="store_true", help="score the test, once")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--model", type=Path, help="local folder of the model; without it, the hub is used")
    args = parser.parse_args()

    read = lambda name: json.loads((args.root / name).read_text(encoding="utf-8"))
    messages = sorted(read("data/messages.json"), key=lambda m: m["n"])
    practice = [m for m in messages if m["batch"] == "practice"]
    test = [m for m in messages if m["batch"] == "test"]
    read_now = read("data/labels.json")["read_now"]
    out = args.root / "results/scores.json"
    saved = json.loads(out.read_text()) if out.exists() else {}
    if "stability" in saved.get("meta", {}):
        raise SystemExit("The test is already scored. It is scored once.")

    if args.practice:
        saved = practice_run(practice, read_now, load_model(args.model))
    else:
        followed = read("data/followed.json")["id"]  # chosen before the test is scored
        assert followed in {m["id"] for m in test}
        if saved.get("meta", {}).get("chosen") != CHOSEN:
            raise SystemExit("Run --practice with the chosen wordings before the test.")
        scores, meta = test_run(practice, test, read_now, load_model(args.model))
        for name in scores:
            saved[name].update(scores[name])
        saved["meta"].update(meta)
        print(json.dumps(meta, indent=1))
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(saved, indent=1) + "\n")


if __name__ == "__main__":
    main()
