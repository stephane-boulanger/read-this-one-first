"""Run after the test, to understand it. Nothing here changes a method or picks a winner."""
import json

import numpy as np

from evaluate import ROOT, messages_ahead, reading_order
from score import SEED, train_small

DRAWS = 20


def main():
    read = lambda name: json.loads((ROOT / name).read_text(encoding="utf-8"))
    messages = sorted(read("data/messages.json"), key=lambda m: m["n"])
    read_now = read("data/labels.json")["read_now"]
    practice = [m for m in messages if m["batch"] == "practice"]
    test = [m for m in messages if m["batch"] == "test"]

    print("How many labelled examples does the small classifier need? Messages ahead, lower is better:")
    rng = np.random.default_rng(SEED)
    for size in (10, 20, 40, 60, 80):
        found = []
        while len(found) < DRAWS:
            part = [practice[i] for i in rng.choice(len(practice), size, replace=False)]
            if len({read_now[m["id"]] for m in part}) == 2:
                model = train_small(part, read_now)
                chances = model.predict_proba([m["fr"] for m in test])[:, 1]
                scores = {m["id"]: float(c) for m, c in zip(test, chances)}
                found.append(messages_ahead(reading_order(test, scores), read_now))
        print(f"  {size:3} examples: {np.mean(found):5.1f} on average over {DRAWS} draws, from {min(found):.1f} to {max(found):.1f}")

    print("Clues in the fictional messages of the test:")
    urgent, waiting = ([m["fr"].lower() for m in test if read_now[m["id"]] == value] for value in (1, 0))
    for word in ("depuis", "101"):
        print(f'  "{word}": in {np.mean([word in t for t in urgent]):.0%} of urgent messages, {np.mean([word in t for t in waiting]):.0%} of the others')
    print(f"  length: {np.mean([len(t) for t in urgent]):.0f} characters for urgent messages, {np.mean([len(t) for t in waiting]):.0f} for the others")
    longest_first = reading_order(test, {m["id"]: len(m["fr"]) for m in test})
    print(f"  sorted by length alone: {messages_ahead(longest_first, read_now):.1f} messages ahead")


if __name__ == "__main__":
    main()
