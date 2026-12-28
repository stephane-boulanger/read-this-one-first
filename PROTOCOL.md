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

## Added on 23 December 2026, after Claude Haiku's test

- The 300 test messages were asked once per question. No message was left without an answer. The 1,070 calls cost $0.045 in total: 200 for the practice batch, 600 for the test, 270 to repeat the 2026 question. On the test, one question costs $0.042 per 1,000 messages and takes 0.8 seconds per message on average.
- Method 6 (2023 question): 31.6 messages ahead, 33 of the 60 urgent messages in the first 60. Method 7 (2026 question): 0 messages ahead, 60 of 60.
- Method 7 is named the winner of its three comparisons. Against method 6, the gap is 31.6 messages (interval: 20.5 to 44.6). Against method 5, 27.2 (14.0 to 42.9). Against method 4, 1.9 (0.03 to 5.9).
- The win against method 4, the small classifier, is weak. The interval almost touches zero, and it could not go below: no method can be ahead of a perfect order. For the messages of writer B, the small classifier is only 0.2 behind.
- A perfect score also means that this test is too easy for method 7. The lowest score of an urgent message is 78, the highest score of a message that can wait is 35. These messages are fictional and clear. The result is not a promise about real ones.
- The whole gap between methods 6 and 7 comes from calm urgent messages and furious messages that can wait. Without them, both have 0 messages ahead.
- Stability: method 7 was asked ten times about the same 30 messages. The score changed on 22 of them, by at most 7 points out of 100. In all these runs, the 5 urgent messages stayed at 88 or more and the 25 others at 15 or less.
- Method 6 against method 5 was not planned, so no winner is named between them.

## Added on 23 December 2026, after a review of the page, the README and the code

No message, label, score or winner changes. These points were missing.

- The 2026 question is almost the same sentence as the definition of "read now" above. It asks for exactly what the test measures, and the 2023 question does not. The gap between them shows that asking for what you need works better than asking about feelings. It does not show that a model finds the right rule alone.
- The writers received the same definition, and exact numbers for each group of 50 messages. In the test, for each group: 4 calm urgent messages, 6 plain urgent ones, 10 furious ones that can wait, 6 about a danger that is over, 24 plain ones that can wait.
- For the calm urgent messages, the writers were told to use no word such as "urgent", "au secours" or "SOS". These words are on the word list, so this makes the test harder for the word list.
- The match between the labels and what the writers meant shows that the messages are clear. It does not show that the labels are right, because everyone used the same rule.
- Messages to read before 9 in 10 urgent ones have been seen: order of arrival 274, laptop model 152 (2023 question) and 150 (2026 question), Claude Haiku 115 (2023 question) and 54 (2026 question), word list 108, small classifier 54. The best possible is 54.
- The measure does not check the order among the 60 urgent messages. Claude Haiku with the 2026 question puts the followed passenger 57th, the small classifier 24th.
- Another clue, found by `src/explore.py`: the train number 101 is in 45% of the urgent messages of the test and 6% of the others.
- Both stability checks repeat the 2026 question only. The 2023 question was asked once per message.

## Added on 24 December 2026, about how the results are shown

No message, label, score or winner changes. The page and the README now show first how many of the 60 urgent messages are in the first 60 read, because it is easier to understand. This number still does not pick a winner. The measure that does, messages that can wait placed ahead, is one click below, with the seven comparisons.

## Added on 28 December 2026, about the part where the visitor teaches the classifier

No message, label, recorded score or winner changes.

- The page now trains method 4, the small classifier, in the browser, on the visitor's answers. With the 100 practice messages, it gives the recorded scores within 0.0002.
- The order of the questions was chosen on the practice batch only, among five: random, the highest score, the least certain, and two mixes. "The least certain" was the best after 40 answers (95% against about 90% for random) and as good as random before 20.
- It was then tried on the 300 test messages, with the labels as the visitor's answers. A first try with 20 random orders gave 72% of the urgent messages in the first 60 after 20 answers, and 90% after 40. A second set of 20 gave about 76% after 20. To settle it, 400 random orders were run: 54% after 10 answers, 75% after 20, 85% after 30, 91% after 40. These are the published figures.
- The messages already answered count in these figures: an urgent one goes to the top as soon as it is marked.
- A real visitor will not answer exactly like the labels. The demo on the page starts with two chosen messages, one of each kind, so its figures differ.
