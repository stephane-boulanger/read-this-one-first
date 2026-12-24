# Read this one first

[![Tests](https://github.com/stephane-boulanger/read-this-one-first/actions/workflows/tests.yml/badge.svg)](https://github.com/stephane-boulanger/read-this-one-first/actions/workflows/tests.yml)
[![MIT license](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Snow stops the night trains and 300 messages are waiting. Which one do you read first?**

In 2023 I asked a language model how customers felt. The better question is who needs help now. This project compares
both. The messages and the company are fictional.

[**Live demo**](https://stephane-boulanger.github.io/read-this-one-first/) · [How it was tested](PROTOCOL.md)

![The windows of a night train change place, and the lit ones, people who need help, gather at the front](docs/demo.gif)

## Result

**Same AI, same messages. Read the first 60: the 2023 question reaches 33 of the 60 people who need help, the 2026
question all 60.** The 2026 question has a head start: it is almost the rule used to write and label these fictional
messages. Real ones may be harder.

2023: *How does this passenger feel?* 2026: *Is someone at risk, or still stuck and in need of help today?*

| Reading order | People who need help, in the first 60 messages |
|---|--:|
| **Claude Haiku, 2026 question** | **60 of 60** |
| Small classifier, 100 labels | 56 |
| Claude Haiku, 2023 question | 33 |
| Order of arrival | 9 |

- **Which to use here?** With 100 labelled messages (marked urgent or not): the small classifier. It is free, it runs on
  your computer, and Claude is not clearly ahead of it. With no labelled messages: Claude, but messages go to Anthropic,
  and I did choose the questions on 100 labelled ones.
- **A perfect score also means the test is too easy for Claude.** Two Claude readers labelled it. It promises nothing
  about real messages.
- **The gap between Claude's two questions comes from tone.** By design, 24 urgent messages are calm, and 60 messages
  that can wait are furious. Without them, both questions give a perfect order.

<details>
<summary>All seven orders, and the measure set in the rules</summary>

The [rules](PROTOCOL.md) name a winner on another measure. **Messages ahead**: how many that can wait come before an urgent
one, on average. Lower is better.

| Reading order | Messages ahead | Urgent in the first 60 |
|---|--:|--:|
| **Claude Haiku, 2026 question** | **0** | **60** |
| Small classifier, 100 labels | 1.9 | 56 |
| Word list | 22 | 39 |
| Laptop model, 2026 question | 27 | 41 |
| Claude Haiku, 2023 question | 32 | 33 |
| Laptop model, 2023 question | 51 | 25 |
| Order of arrival | 133 | 9 |

- With the 2026 question: 32 fewer messages ahead with Claude (likely range, a 98.75% interval: 21 to 45), 24 fewer with
  the laptop model (10 to 37). But with the laptop model, you still read 150 messages to reach 9 in 10 urgent ones,
  against 152 with the 2023 question.
- Without the calm and furious messages, Claude gives 0 with both questions, the laptop model 13 (2023) and 8 (2026).
- Claude wins against the small classifier by the written rule, but only just (0.03 to 5.9): a score of 0 cannot lose.

</details>

## How it works

1. Claude Haiku 5.5, through the Anthropic SDK, scores each message from 0 to 100: about $0.04 per 1,000 messages and
   0.8 seconds each, for one question.
2. The free model, [GLiNER2.5-multi-Decide](https://huggingface.co/fastino/GLiNER2.5-multi-Decide), runs on a laptop.
   The small classifier only counts words.
3. The page replays recorded answers: no key, no API call.

## How it was tested

- Each test was scored once, with [rules](PROTOCOL.md) written before. The three comparisons with Claude were added once
  the other results were known.
- OpenAI Codex and Google Antigravity wrote the messages. Two AI readers labelled them, without seeing what the writers
  meant, and agreed on all 400. Both are Claude Opus 5.6, the same family as Claude Haiku: they could share blind spots.
- The labels match what the writers meant, but all had the same rule: this shows clear messages, not correct labels. I
  checked only ten by hand.
- The word list and questions were chosen on the 100 practice messages, and the small classifier learned from them. On
  another night, expect worse results.

## Limits

- Messages contain clues: *depuis* (since) is in 53% of urgent ones and 4% of the others, train number 101 in 45% and
  6%. Sorting by length alone gives 41 ahead.
- One urgent message in five is a choice, not a real-life share.
- The order among the 60 is not tested: Claude puts someone with trouble breathing 57th.
- Asked ten times, Claude changed its 2026 score on 22 of 30 messages, by at most 7 points.
- Vague messages can fool Claude. In four tries outside the test, *Je suis seul sur le quai et il neige* (I am alone on the
  platform and it is snowing) got 25 to 35 out of 100.
- The laptop model is not proven better than a word list. With the 2026 question, it puts a blind passenger, alone on a
  snowy platform, 269th.
- No train company has used this. Trick messages were not tested.

## Run it

With Python 3.12 or later:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-test.txt
python -m pytest -q test
python src/evaluate.py && python src/page.py
```

Try your own message (sent to Anthropic, about $0.0001):

```bash
pip install -r requirements-claude.txt
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
python src/claude.py --try "Je suis en fauteuil roulant sur le quai et l'ascenseur est en panne."
```

## Where it comes from

I started this idea in 2023 as a personal project, while I was working on customer satisfaction at SNCF Connect: paste a
customer comment, get one word back, its sentiment. The first three commits are
[that 2023 version](https://github.com/stephane-boulanger/read-this-one-first/tree/bad37174135d8150655786555f195bd402cbd46e),
with their real dates. I only took out an API key and the folder paths of my computer, and replaced my user name and e-mail
address. The rest is rebuilt from scratch, with fictional data. Nothing in this repository comes from SNCF Connect.
AI agents wrote the new code; I set the question, the rules and the limits.

Same fictional company: [an agent that tests a survey before it is sent](https://github.com/stephane-boulanger/survey-test-agent).
More advanced: [an agent that investigates hotel reviews](https://github.com/stephane-boulanger/guest-feedback-insights).
