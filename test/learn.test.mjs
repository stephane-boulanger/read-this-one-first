import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import test from "node:test"

const read = name => readFileSync(new URL("../" + name, import.meta.url), "utf8"), json = name => JSON.parse(read(name))
const { terms, learn, readingOrder, nextQuestion, shuffled, decode, readMessages, sortedFile } = new Function(read("page/learn.js") + "; return { terms, learn, readingOrder, nextQuestion, shuffled, decode, readMessages, sortedFile }")()

test("the browser gives the scores that Python recorded, and the same first 60", () => {
  const now = json("data/labels.json").read_now, recorded = json("results/scores.json").small, method = json("results/summary.json").methods.find(m => m.id === "small")
  const batch = name => json("data/messages.json").filter(m => m.batch === name).sort((a, b) => a.n - b.n).map(m => ({ id: m.id, count: terms(m.fr) }))
  const score = learn(batch("practice").map(m => ({ ...m, now: now[m.id] === 1 }))), night = batch("test")
  for (const m of night) assert.ok(Math.abs(score(m.count) - recorded[m.id]) < 0.0002, m.id)
  const order = readingOrder(night, score).map(x => x.m.id)
  order.slice(1).forEach((id, i) => assert.ok(recorded[id] - recorded[order[i]] < 0.0002, `${id} is a real change of place`)) // near ties may swap
  assert.equal(order.indexOf(json("results/summary.json").followed) + 1, method.followed_rank)
  assert.equal(order.slice(0, 60).filter(id => now[id]).length, method.urgent_in_first_60)
})

test("20 answers bring 3 in 4 urgent messages to the top, and 40 answers 9 in 10", () => {
  const now = json("data/labels.json").read_now, night = json("data/messages.json").filter(m => m.batch === "test").sort((a, b) => a.n - b.n).map(m => ({ id: m.id, count: terms(m.fr) }))
  const found = { 20: 0, 40: 0 }, runs = 60
  for (let seed = 1; seed <= runs; seed++) {
    const items = night.map(m => ({ ...m })), line = shuffled(items, seed * 7919); let score = null
    for (let n = 1; n <= 40; n++) {
      const m = nextQuestion(line, score); m.now = now[m.id] === 1; score = learn(items.filter(m => m.now != null))
      if (found[n] != null) found[n] += readingOrder(items, score).slice(0, 60).filter(x => now[x.m.id]).length / 60 / runs
    }
  }
  assert.ok(Math.abs(found[20] - .75) < .03, found[20]); assert.ok(Math.abs(found[40] - .91) < .02, found[40]) // the averages over 400 random orders
})

test("words are cut like scikit-learn does", () => {
  assert.deepEqual([...terms("L'Été à Noël, l'été !")], [["ete", 2], ["noel", 1], ["ete noel", 1], ["noel ete", 1]])
})

test("nothing is learned before both answers exist", () => {
  const one = { count: terms("blocked outside"), now: true }, two = { count: terms("cold croissant"), now: false }
  assert.equal(learn([]), null); assert.equal(learn([one]), null)
  const score = learn([one, two]); assert.ok(score(terms("still blocked")) > .5 && score(terms("a croissant")) < .5)
  assert.ok(Number.isFinite(score(terms("unrelated"))) && Number.isFinite(score(terms(""))))
})

test("the reading order keeps the visitor's answers, then the scores, then the order of arrival", () => {
  const items = [["a", false], ["b"], ["c"], ["d", true], ["e"]].map(([id, now]) => ({ id, now, count: id })), score = c => ({ b: .2, c: .9, e: .2 })[c]
  assert.equal(readingOrder(items, score).map(x => x.m.id).join(""), "dcbea")
  assert.equal(readingOrder(items.map(m => ({ ...m, now: undefined })), null).map(x => x.m.id).join(""), "abcde")
  assert.equal(nextQuestion(items, c => ({ b: .4, c: .9, e: .1 })[c]).id, "b"); assert.equal(nextQuestion(items, null).id, "b")
  assert.equal(nextQuestion(items.map(m => ({ ...m, skipped: true })), null), undefined)
})

const texts = (text, options) => readMessages(text, options).items.map(m => m.text)
test("files from real tools", () => {
  assert.deepEqual(texts("id,date,comment\n1,2026-01-02,\"Late, and cold\nin the car\"\n2,2026-01-03,Nice trip thank you"), ["Late, and cold\nin the car", "Nice trip thank you"])
  assert.deepEqual(texts("sep=;\r\nid;verbatim\r\n1;Bloqué à Lyon\r\n2;\r\n3;Merci beaucoup\r\n"), ["Bloqué à Lyon", "Merci beaucoup"])
  assert.deepEqual(texts("id\tmessage\r\r1\tHello there you\r2\tGood bye you"), ["Hello there you", "Good bye you"])
  assert.equal(decode(Uint8Array.from([0x42, 0xE9])), "Bé"); assert.equal(decode(Uint8Array.from([0xFF, 0xFE, 0x42, 0])), "B"); assert.equal(decode(new TextEncoder().encode("Bé")), "Bé")
})

test("no title, another column, and pasted lines", () => {
  const long = "My train has been standing in the snow for three hours, with no news at all."
  assert.deepEqual(texts(`1,${long.replace(",", "")}\n2,Thank you`), [long.replace(",", ""), "Thank you"])
  const two = "short,a long column of text\nx,this one is long enough\ny,this one is long as well"
  assert.equal(readMessages(two).column, 1); assert.deepEqual(texts(two, { column: 0 }), ["x", "y"]); assert.deepEqual(readMessages(two).columns, ["short", "a long column of text"])
  assert.deepEqual(texts("Where is my bag, please?\n\nI am locked out", { plain: true }), ["Where is my bag, please?", "I am locked out"])
  assert.deepEqual(texts("\"two\nlines\"\nbye", { plain: true }), ["two\nlines", "bye"])
  assert.deepEqual(texts("id\tcomment\n1\tWhere is my bag", { plain: true }), ["Where is my bag"])
  assert.deepEqual(texts(""), [])
})

test("files that went wrong in the first review", () => {
  assert.deepEqual(texts("Date;Qu'avez-vous aimé, ou pas ?\n10/12/2026;Je suis bloquée à Lyon, sans taxi\n11/12/2026;Rien, merci"), ["Je suis bloquée à Lyon, sans taxi", "Rien, merci"])
  assert.deepEqual(texts("Comment\nI am stuck, cold, and alone\nThank you, bye\nNo news"), ["I am stuck, cold, and alone", "Thank you, bye", "No news"])
  assert.deepEqual(texts("url,name,comment\nhttps://example.com/a/very/long/address/indeed/0001,Jean Dupont,\nhttps://example.com/a/very/long/address/indeed/0002,Anne Martin,I am locked out of my compartment"), ["I am locked out of my compartment"])
  assert.deepEqual(texts("survey,comment\nWinter satisfaction survey for night trains,Cold food\nWinter satisfaction survey for night trains,No heating at all\nWinter satisfaction survey for night trains,Still waiting for a taxi"), ["Cold food", "No heating at all", "Still waiting for a taxi"])
  const google = readMessages("Timestamp,\"How was your night on board? Please tell us everything, in your own words\",Comment 2026\n12/10/2026,Cold and very long,ok\n12/11/2026,The bed was fine,ok")
  assert.deepEqual(google.items.map(m => m.text), ["Cold and very long", "The bed was fine"]); assert.ok(google.head.startsWith("Timestamp,"))
  assert.deepEqual(texts('ResponseId,Q1\nResponse ID,"What went wrong, if anything?"\n"{""ImportId"":""_recordId""}","{""ImportId"":""QID1_TEXT""}"\nR_1,The door is stuck\nR_2,Nothing at all'), ["The door is stuck", "Nothing at all"])
  assert.equal(decode(new TextEncoder().encode("Bloquée \uFFFD")), "Bloquée \uFFFD")
  assert.equal(readMessages("id,text\n" + "1,hello there\n".repeat(150000)).items.length, 150000)
})

test("files that went wrong in the second review", () => {
  const mail = "Hello, the heating in my berth stopped; nobody came\n".repeat(50).trim(), mails = readMessages("id,subject,description\n" + Array.from({ length: 60 }, (_, i) => `${i},No heating,"${mail} ${i}"`).join("\n"))
  assert.equal(mails.items.length, 60); assert.equal(mails.items[0].text, mail + " 0")
  assert.deepEqual(texts("Horodateur,Avis\n10/12/2026 08:00:01,Froid\n10/12/2026 08:00:02,Très bien\n10/12/2026 08:00:03,Pas mal"), ["Froid", "Très bien", "Pas mal"])
  assert.deepEqual(texts("•\tNo heating\n•\tCold food", { plain: true }), ["•\tNo heating", "•\tCold food"])
  const start = performance.now(); for (let i = 0; i < 300; i++) terms("รถไฟติดอยู่ในหิมะ".repeat(60)); assert.ok(performance.now() - start < 1500)
})

test("a quote that is never closed does not swallow the next messages", () => {
  const open = readMessages("\"Your train is cancelled\nHelp me\nthe sign says \"wait\"\n\"two\nlines\"\nbye", { plain: true })
  assert.deepEqual(open.items.map(m => m.text), ["\"Your train is cancelled", "Help me", "the sign says \"wait\"", "two\nlines", "bye"])
  open.items[0].now = true; open.items[4].now = false
  assert.equal(readMessages(sortedFile(open, learn(open.items.filter(m => m.now != null))), { column: 2 }).items.length, 5)
  assert.deepEqual(texts("1;\"Help me\n2;\"fine; thanks\"\n3;bye now"), ["\"Help me", "fine; thanks", "bye now"])
})

test("a language without spaces is learned too", () => {
  const score = learn([{ count: terms("電車に閉じ込められています"), now: true }, { count: terms("朝食はおいしかったです"), now: false }])
  assert.ok(score(terms("駅に閉じ込められています")) > .55)
})

test("the download gives every line back unchanged", () => {
  const file = readMessages("id;text\n1;\"cold; croissant\"\n2;blocked outside now\n3;blocked again\n4;a warm croissant")
  file.items[0].now = false; file.items[1].now = true
  const lines = sortedFile(file, learn(file.items.filter(m => m.now != null))).replace("\uFEFF", "").trimEnd().split("\r\n")
  assert.equal(lines[0], "read order;why;id;text"); assert.equal(lines[1], "1;you said: read now;2;blocked outside now")
  assert.equal(lines[2], "2;looks like: read now;3;blocked again"); assert.equal(lines[4], '4;you said: can wait;1;"cold; croissant"')
})
