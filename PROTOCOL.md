# Protocol

Written on 23 December 2026, before any method had scored a test message. Rules are added at the end, never rewritten.

## Question

After a bad night on a fictional night train, 300 messages wait. Which method puts the passengers who need help now at the top of the pile?

**Read now** means: someone is at risk, or is still stuck and needs help today. Every other message can wait its turn. All messages are read in the end; only the order changes.

## Messages

- 400 fictional messages to Velane Night Trains, in French, with an English translation: 100 for practice, 300 for the test.
- Writer A (OpenAI Codex) wrote the practice batch and half of the test. Writer B (Google Antigravity) wrote the other half. Neither saw the keyword list or knew the methods. The two batches were given different situations.
- About 40 of the 100 practice messages and 60 of the 300 test messages are meant to be urgent. One in five is a choice, not a real-life share.
- Fixed in advance: about 4 in 10 urgent messages are calm, and some messages that can wait are furious or mention a danger that is already over.
- The message followed on the page is chosen before any method scores the test, and stays whatever the result.

## Labels

Labels are given without seeing the writer's intention. Until the author has labelled the messages, two AI readers label them separately and a third settles the differences. The page and the README say whose labels are in use.

## Methods

1. **Order of arrival.** No tool.
2. **Word list.** Most hits first. May be improved on the practice batch.
3. **2023 question: “What is the sentiment?”** Most negative first. Asked to the same local model as method 5.
4. **Small classifier.** Word counts and logistic regression, trained on the 100 practice labels only.
5. **2026 question: “Does someone need help now?”** A free decision model running on a laptop, GLiNER2.5-multi-Decide.

At most three wordings are tried per model question, on the practice batch only. Ties keep the order of arrival.

## Measure

**Messages ahead:** for an urgent message, how many messages that can wait are placed before it, on average. Lower is better.

Four comparisons are planned, all for method 5: against methods 1, 2, 3 and 4. A winner is named only if a paired bootstrap over the 300 messages (10,000 draws, 98.75% interval) excludes zero, and if the order of the two methods is the same for both writers. Otherwise: no proven difference.

Also shown, never used to pick a winner: messages to read before 9 in 10 urgent ones have been seen, urgent messages still unread after a given number, results without the calm urgent and the furious messages, time per message, and whether ten runs give the same answer.

## Stops

- On the first 60 practice messages: stop if method 5 places more than 6 of 30 waiting messages ahead of an urgent one on average (chance gives 15), or if the word list is nearly perfect (1 or fewer).
- On the 100 practice messages: stop if method 5 is not ahead of the word list.
- The test is scored once. No wording, list or setting changes afterwards.

## Added on 23 December 2026, after the practice batch and before the test

- Labels in use: two AI readers read the 400 messages separately, without the writer's intention, and gave the same 400 answers. No third reader was needed.
- Wordings kept, the best of three on the practice batch. Method 3: "How does this passenger feel?". Method 5: "Is someone at risk, or still stuck and in need of help today?".
- Word list: five words removed (peur, pompier, malaise, tombé, froid), found on the practice batch at least as often in messages that can wait. This made the list better: 8.8 messages ahead on the 100 practice messages, 11.6 before.
- Stops: on the first 60 messages, method 5 places 2.1 waiting messages ahead of an urgent one and the word list 6.6. On the 100, method 5 places 5.7 and the word list 8.8. No stop applies, the test goes on.
- On the practice batch the small classifier is far ahead of every other method (0.9), measured on messages from one writer only.
- Message followed on the page: t269, chosen from its text and arrival time.

## Added on 23 December 2026, after the test

- The test was scored once, on the labels of the two AI readers.
- `src/explore.py` was written after the results, to understand why the small classifier is so far ahead. It changes no method and names no winner.
- The time per message was measured on a laptop that was busy with other work.
- The labels of the two AI readers stay in use: labelling 400 messages by hand was too long for the author. The author labelled the first 12 practice messages and gave the same 12 answers. Two of them had been quoted as examples in the instructions, so only 10 count. No test message was checked by hand.

## Added on 23 December 2026, before Claude Haiku saw any message

The results of the five methods above were already known. Messages, labels and wordings stay as they are.

- Two methods are added, 6 and 7: Claude Haiku 5.5 is asked the 2023 question and the 2026 question, through the Anthropic SDK, one message at a time.
- Same wordings as methods 3 and 5. Claude gives no probability, so it answers with a whole number from 0 to 100. No other wording is tried. The practice batch only checks that the program runs.
- Effort is `low`. A message without a usable answer gets 0, which puts it last, and is counted.
- Three comparisons are planned, all for method 7: against method 6 (same model, 2023 question), against method 5 (same question, small local model) and against method 4 (small classifier). Same rule as above to name a winner.
- Both AI readers who labelled the messages were Claude Opus 5.6, from the same family as Claude Haiku. They could share the same blind spots. One check limits this: the 400 labels are also what the two writers, which are not Claude models, meant each message to be.
- The test is asked once, and the result is published whatever it is. Spending stops at $0.50.
