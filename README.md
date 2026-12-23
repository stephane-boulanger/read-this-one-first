# Read this one first

[![Tests](https://github.com/stephane-boulanger/read-this-one-first/actions/workflows/tests.yml/badge.svg)](https://github.com/stephane-boulanger/read-this-one-first/actions/workflows/tests.yml)
[![MIT license](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Snow stops the night trains and 300 messages are waiting. Which one do you read first?**

In 2023 I asked a language model how customers felt. The better question is who needs help now. This project asks both
questions about the same 300 messages, and measures what changes. All messages and the company are fictional.

[**Live demo**](https://stephane-boulanger.github.io/read-this-one-first/) · [How it was tested](PROTOCOL.md)

![The 300 windows of a night train change place: by feeling, by need for help, then with 100 labelled examples the lit windows gather at the front](docs/demo.gif)

## Result

Of 300 messages, 60 need help now. **Messages ahead** is the average number of messages that can wait placed in front of an
urgent one. Lower is better.

| Reading order | Messages ahead | Urgent messages seen in the first 60 |
|---|--:|--:|
| Order of arrival | 133 | 9 of 60 |
| 2023 question: how does this passenger feel? | 51 | 25 of 60 |
| 2026 question: does someone need help now? | 27 | 41 of 60 |
| Word list, no model | 22 | 39 of 60 |
| Small classifier, 100 labelled examples | 1.9 | 56 of 60 |

- **The question matters.** Same model, same messages: the 2026 question puts 24 fewer messages in front of an urgent one
  than the 2023 question does (98.75% interval: 10 to 37).
- **Most of that gain comes from tone.** By design, 24 of the 60 urgent messages are calm and 60 of the 240 others are
  furious. Without them the two questions are close: 13 messages ahead for 2023, 8 for 2026. Both also leave some people
  far down: to see 9 in 10 urgent messages, you must read 150 messages with the 2026 question, 152 with the 2023 one.
- **The AI model is not the best tool here.** It does no better than a word list (no proven difference). A small
  classifier trained on 100 labelled messages is far ahead of the model (interval: 11 to 42 fewer messages ahead).
- **How many labels?** Explored after the test: with about 20, the small classifier is level with the model; with 40, it
  is well ahead.

## How it works

1. A free decision model, [GLiNER2.5-multi-Decide](https://huggingface.co/fastino/GLiNER2.5-multi-Decide), runs on a
   laptop. It writes no text: it gives a score to each of a few fixed answers.
   The 2026 question in full: *Is someone at risk, or still stuck and in need of help today?*
2. The score only changes the reading order. Nothing is hidden or answered automatically.
3. The page replays recorded scores: no server, no key, no tracking.

## How it was tested

- The [rules](PROTOCOL.md) were written before the test was scored, and the test was scored once.
- Two AI writers wrote the messages. Neither is one of the methods compared.
- Labels come from two AI readers. They labelled every message separately, without seeing what the writer intended, and
  agreed on all 400. That shows how clear these messages are: real ones would be harder. The author labelled only ten
  practice messages by hand and agreed on all ten, which is too few to prove the labels right.
- The word list and the wording of each question were chosen on 100 labelled practice messages, never on the test. With
  no labelled messages to choose them on, expect worse results than in the table.
- A second, separate calculation in the tests finds the same table.

## Limits

- Fictional messages are easier to sort than real ones, and contain clues. The French word *depuis* (since) is in 53% of the
  urgent ones and 4% of the others. Urgent ones are also longer: sorting by length alone gives 41 messages ahead, no worse
  than the 2023 question.
- Practice and test describe the same night, which may help the small classifier.
- One message in five is urgent here. That is a choice, not a real-life share.
- No train company has used this. Messages written to trick the model were not tested.
- The 2026 question still makes serious mistakes. It places a blind passenger left alone on a snowy platform 269th of 300.

## Run it

You need Python 3.12 or later.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-test.txt
python -m pytest -q test                       # tests, no model
python src/evaluate.py && python src/page.py   # numbers and page, from recorded scores
```

`python src/explore.py` prints the figures explored after the test. To score the messages again, install
`requirements.txt`, delete `results/scores.json`, then run `python src/score.py --practice` and `python src/score.py --test`
(downloads the model, 1.2 GB).

## Where it comes from

I started this idea in 2023 as a personal project, while I was working at SNCF Connect: paste a customer comment, get one
word back, its sentiment. This version is rebuilt from scratch with fictional data. Nothing in it comes from SNCF Connect.
AI agents wrote the code; I set the question, the rules and the limits.

Same fictional company: [an agent that tests a survey before it is sent](https://github.com/stephane-boulanger/survey-test-agent).
More advanced: [an agent that investigates hotel reviews](https://github.com/stephane-boulanger/guest-feedback-insights).

[MIT license](LICENSE)
