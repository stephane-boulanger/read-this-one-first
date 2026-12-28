"""Build page/index.html: the template with the test messages and the results inside, so it opens offline."""
import json
from pathlib import Path

from claude import QUESTIONS

ROOT = Path(__file__).resolve().parent.parent
MARK = "/*DATA*/null"
LEARN = "/*LEARN*/"


def build():
    read = lambda name: json.loads((ROOT / name).read_text(encoding="utf-8"))
    messages = sorted((m for m in read("data/messages.json") if m["batch"] == "test"), key=lambda m: m["n"])
    now = read("data/labels.json")["read_now"]
    kinds = read("data/kinds.json")
    kinds = [kinds[m["id"]] for m in messages]
    data = {
        "messages": [{k: m[k] for k in ("id", "n", "time", "channel", "fr", "en")} for m in messages],
        "urgent": [m["id"] for m in messages if now[m["id"]]],
        "calm": kinds.count("urgent_calm"),
        "furious": kinds.count("wait_angry"),
        "questions": {q: text.split("?")[0] + "?" for q, text in QUESTIONS.items()},
        "summary": read("results/summary.json"),
    }
    template = (ROOT / "page/template.html").read_text(encoding="utf-8")
    assert template.count(MARK) == template.count(LEARN) == 1
    template = template.replace(LEARN, (ROOT / "page/learn.js").read_text(encoding="utf-8"))
    return template.replace(MARK, json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))


if __name__ == "__main__":
    (ROOT / "page/index.html").write_text(build(), encoding="utf-8")
