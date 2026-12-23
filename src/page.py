"""Build page/index.html: the template with the test messages and the results inside, so it opens offline."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARK = "/*DATA*/null"


def build(root=ROOT):
    read = lambda name: json.loads((root / name).read_text())
    messages = sorted((m for m in read("data/messages.json") if m["batch"] == "test"), key=lambda m: m["n"])
    now = read("data/labels.json")["read_now"]
    data = {
        "messages": [{k: m[k] for k in ("id", "n", "time", "channel", "fr", "en")} for m in messages],
        "urgent": [m["id"] for m in messages if now[m["id"]]],
        "summary": read("results/summary.json"),
    }
    template = (root / "page/template.html").read_text()
    assert template.count(MARK) == 1
    return template.replace(MARK, json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))


if __name__ == "__main__":
    (ROOT / "page/index.html").write_text(build())
