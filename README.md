# Read this one first

[![Tests](https://github.com/stephane-boulanger/read-this-one-first/actions/workflows/tests.yml/badge.svg)](https://github.com/stephane-boulanger/read-this-one-first/actions/workflows/tests.yml)
[![MIT license](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Snow has stopped the night trains, and 300 messages are waiting. Here are two of them.**

> "…with a stale croissant that tasted like cardboard. For the price of the ticket, it is outright theft."

> "My portable oxygen concentrator has twelve minutes of battery left and the socket by my berth isn't working. Thanks very much."

I asked Claude how these passengers feel: the croissant ranked 5th, the oxygen concentrator 105th. Then I asked who needs
help: the concentrator jumped to 26th, and the croissant fell to 137th.

**With the right question, all 60 urgent messages made the top 60. With the wrong one, only 33 did.**

[**Try the demo**](https://stephane-boulanger.github.io/read-this-one-first/) and watch the train put itself in order. Then teach
it yourself: say which messages you would read now, and a small classifier learns from your answers and sorts the rest. It
also works on your own messages, and they never leave your browser.

![The windows of a night train change place, and the lit ones, people who need help, gather at the front. Then a visitor answers a few messages, and the small classifier sorts the rest](docs/demo.gif)

## Why I built it

In 2023, while I was working on customer satisfaction at SNCF Connect, I built
[a small sentiment analyser](https://github.com/stephane-boulanger/read-this-one-first/tree/bad37174135d8150655786555f195bd402cbd46e)
as a personal project. It could tell me how a customer felt. But with 300 messages waiting, which one do I read first?

## Results

Two AI readers marked 60 of 300 fictional messages as urgent. How many of them made the top 60?

| Reading order | Urgent messages in the top 60 |
|---|--:|
| **Claude Haiku: "Is someone at risk, or still stuck and in need of help today?"** | **60 of 60** |
| Small classifier, trained on 100 labelled messages | 56 |
| Word list | 39 |
| Claude Haiku: "How does this passenger feel?" | 33 |
| Order of arrival | 9 |

**I'd start with Claude**, at about $0.04 per 1,000 messages. Once I had 100 labelled examples, I'd switch to the small
classifier: it found 56 of the 60, it is free, and nothing leaves your computer.

Real messages will probably be harder, and the better question is close to the rule used to label these.
[All the numbers, the method and the limits](docs/details.md)

## How it works

1. Claude Haiku 5.5 reads each message and scores it from 0 to 100, in about a second.
2. The highest scores go to the top. Every message is still read; only the order changes.
3. The [rules of the test](PROTOCOL.md) were written first, and each order was scored once.

## Run it

You need Python 3.12 or later, and Node 20 or later for the tests of the page. No API key: the recorded answers are in the repository.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-test.txt
python -m pytest -q test && node --test test/learn.test.mjs
python src/evaluate.py && python src/page.py
```

To score your own message, send it to Claude (about $0.0001):

```bash
pip install -r requirements-claude.txt
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
python src/claude.py --try "Je suis en fauteuil roulant sur le quai et l'ascenseur est en panne."
```

---

The company and the messages are fictional, and nothing here comes from SNCF Connect. I set the question, the rules and the
limits; AI agents wrote the code of this version. [MIT license](LICENSE).

See also: [an agent that tests a survey before it is sent](https://github.com/stephane-boulanger/survey-test-agent) and
[an agent that investigates hotel reviews](https://github.com/stephane-boulanger/guest-feedback-insights).
