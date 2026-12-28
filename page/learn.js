// Pure functions, tested in test/learn.test.mjs. src/page.py copies them into the page

// Words and pairs of words, without accents: the same as TfidfVectorizer(ngram_range=(1, 2), strip_accents="unicode")
const pairs = signs => signs.slice(1).map((sign, i) => signs[i] + sign)
function terms(text) {
  const found = text.toLowerCase().normalize("NFKD").replace(/\p{Mn}/gu, "").match(/[\p{L}\p{N}_]{2,}/gu) ?? [], count = new Map()
  const words = found.flatMap(w => /[\p{scx=Han}\p{scx=Hira}\p{scx=Kana}\p{sc=Thai}]/u.test(w) ? pairs([...w]) : w) // no spaces between words: pairs of signs
  for (const t of [...words, ...words.slice(1).map((w, i) => words[i] + " " + w)]) count.set(t, (count.get(t) ?? 0) + 1)
  return count
}

// Each term weighs more when it is rare, and every message has the same length: 1
function vector(count, idf) {
  const x = new Map(); let sum = 0
  for (const [t, n] of count) if (idf.has(t)) { const v = n * idf.get(t); x.set(t, v); sum += v * v }
  for (const [t, v] of x) x.set(t, v / Math.sqrt(sum))
  return x
}
function dot(a, b) { if (a.size > b.size) [a, b] = [b, a]; let s = 0; for (const [t, v] of a) s += v * (b.get(t) ?? 0); return s }
const sigmoid = f => 1 / (1 + Math.exp(-f))

// Solves A x = b for each b, A symmetric and positive (Cholesky)
function solve(A, ...sides) {
  const n = A.length, L = A.map(row => Float64Array.from(row))
  for (let j = 0; j < n; j++) for (let i = j; i < n; i++) {
    let s = L[i][j]; for (let k = 0; k < j; k++) s -= L[i][k] * L[j][k]
    L[i][j] = i === j ? Math.sqrt(s) : s / L[j][j]
  }
  return sides.map(b => {
    const x = Float64Array.from(b)
    for (let i = 0; i < n; i++) { for (let k = 0; k < i; k++) x[i] -= L[i][k] * x[k]; x[i] /= L[i][i] }
    for (let i = n - 1; i >= 0; i--) { for (let k = i + 1; k < n; k++) x[i] -= L[k][i] * x[k]; x[i] /= L[i][i] }
    return x
  })
}

// LogisticRegression(class_weight="balanced"), by Newton's method. marks: [{ count, now }]. Returns the score of a message, or null until both answers exist
function learn(marks) {
  const n = marks.length, yes = marks.filter(m => m.now).length
  if (!yes || yes === n) return null
  const seen = new Map(); for (const { count } of marks) for (const t of count.keys()) seen.set(t, (seen.get(t) ?? 0) + 1)
  const idf = new Map([...seen].map(([t, d]) => [t, Math.log((1 + n) / (1 + d)) + 1]))
  const X = marks.map(m => vector(m.count, idf)), K = X.map(a => X.map(b => dot(a, b))), weight = marks.map(m => n / 2 / (m.now ? yes : n - yes))
  let alpha = new Float64Array(n), bias = 0
  for (let turn = 0, move = 1; turn < 50 && move > 1e-9; turn++) {
    const f = K.map(row => row.reduce((s, k, i) => s + k * alpha[i], bias)), p = f.map(sigmoid), v = p.map(p => p * (1 - p))
    const [u, z] = solve(K.map((row, i) => row.map((k, j) => i === j ? k + 1 / (weight[i] * v[i]) : k)), f.map(() => 1), f.map((f, i) => f + (marks[i].now - p[i]) / v[i]))
    const total = a => a.reduce((s, x) => s + x, 0), b = total(z) / total(u), next = z.map((z, i) => z - b * u[i])
    move = Math.max(Math.abs(b - bias), ...next.map((a, i) => Math.abs(a - alpha[i]))); alpha = next; bias = b
  }
  const w = new Map([...idf].map(([t, rare]) => [t, { rare, w: 0 }])); X.forEach((x, i) => { for (const [t, v] of x) w.get(t).w += alpha[i] * v })
  return count => {
    let sum = 0, size = 0
    for (const [t, n] of count) { const known = w.get(t); if (known) { const v = n * known.rare; size += v * v; sum += v * known.w } }
    return sigmoid((size && sum / Math.sqrt(size)) + bias)
  }
}

// What to read first: "read now" answers, then the rest by score, then "can wait" answers. Without scores, the order of arrival
function readingOrder(items, score) {
  const place = m => m.now === true ? 2 : m.now === false ? -1 : 0, scored = items.map((m, i) => ({ m, i, p: place(m), s: score && m.now == null ? score(m.count) : 0 }))
  return scored.sort((a, b) => b.p - a.p || b.s - a.s || a.i - b.i)
}

// The message that teaches the most: the one with a score closest to the middle. Before the first scores, the next one in line
function nextQuestion(line, score) {
  const left = line.filter(m => m.now == null && !m.skipped)
  if (!score) return left[0]
  let best, gap = 2; for (const m of left) { const g = Math.abs(score(m.count) - .5); if (g < gap) { best = m; gap = g } }
  return best
}

// The same random order at each visit
function shuffled(items, seed = 311) {
  const random = () => (seed = (seed * 1664525 + 1013904223) % 2 ** 32) / 2 ** 32
  return items.map(m => [random(), m]).sort((a, b) => a[0] - b[0]).map(x => x[1])
}

// UTF-8, UTF-16 from Excel, or the old Windows code page
function decode(bytes) {
  if (bytes[0] === 255 && bytes[1] === 254) return new TextDecoder("utf-16le").decode(bytes)
  try { return new TextDecoder("utf-8", { fatal: true }).decode(bytes) } catch { return new TextDecoder("windows-1252").decode(bytes) }
}

// Rows of cells. A quote opens a cell only if it is closed at the end of the cell. raw: each line as written, to give it back unchanged
function readTable(text, cut, most = Infinity) {
  const rows = [], raw = [], quoted = new RegExp(` *"([^"]*(?:""[^"]*)*)" *(?=${cut}|\r|\n|$)`, "y")
  let row = [], start = 0, i = 0
  while (i < text.length && rows.length < most) {
    quoted.lastIndex = i; const cell = quoted.exec(text), from = i
    if (cell) i = quoted.lastIndex; else while (i < text.length && !(cut + "\r\n").includes(text[i])) i++
    row.push((cell ? cell[1].replaceAll('""', '"') : text.slice(from, i)).trim())
    if (text[i] === cut && ++i < text.length) continue
    if (row.some(Boolean)) { rows.push(row); raw.push(text.slice(start, i)) }
    row = []; if (text[i] === "\r" && text[i + 1] === "\n") i++; start = ++i
  }
  return { rows, raw }
}

// The separator that cuts most lines like the first one. None: a single column
function separator(text) {
  const like = cut => { const { rows } = readTable(text, cut, 200), n = rows.filter(r => r.length === rows[0].length).length; return rows[0]?.length > 1 && n > rows.length / 2 ? n : 0 }
  return ["\t", ";", ","].reduce((a, b) => like(b) > like(a) ? b : a)
}

// The messages are in the column with the most different text. A code, a web address or a date is not text
const isCode = v => /^[!-~]*$/.test(v) || v.replace(/\D/g, "").length * 3 > v.length, isValue = v => /^[\d\s.,:/-]+$/.test(v)
function readMessages(text, { plain = false, column } = {}) {
  text = text.replace(/^\uFEFF?(sep=.(\r\n|\r|\n))?/i, "")
  const lines = plain && !/^[^\n\t"]*[\p{L}\p{N}][^\n\t"]*\t/u.test(text), // a bullet and a tab, from Word, are not a table
     cut = lines ? "\0" : plain ? "\t" : separator(text), { rows, raw } = readTable(text, cut)
  const width = rows.reduce((w, r) => Math.max(w, r.length), 0), columns = Array.from({ length: width }, (_, i) => i)
  const amount = columns.map(i => [...new Set(rows.slice(1).map(r => r[i] ?? ""))].reduce((sum, v) => sum + (isCode(v) ? 0 : v.length), 0)), best = column ?? Math.max(0, amount.indexOf(Math.max(...amount)))
  // Titles: short, and no number or date among them. Qualtrics adds two more lines, the last one with "ImportId"
  const titled = rows.length > 1 && !(plain && width === 1) && !rows[0].some(v => width === 1 ? v.length > 60 : isValue(v) || v.length > 160)
  const start = titled ? 1 + Math.max(0, rows.slice(0, 3).findIndex(r => r.some(v => v.startsWith('{"ImportId"')))) : 0, items = []
  rows.slice(start).forEach((r, i) => { if (r[best]) items.push({ text: r[best], raw: lines ? cell(r[best]) : raw[i + start], count: terms(r[best]) }) })
  return { items, cut: lines ? "\t" : cut, column: best, columns: columns.map(i => (titled && rows[0][i]) || `Column ${i + 1}`), head: titled ? raw[0] : width === 1 ? "message" : columns.map(i => `column ${i + 1}`).join(cut) }
}
const cell = text => /["\t\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text

// The visitor's own lines, unchanged, after the reading order and the reason
function sortedFile({ items, head, cut }, score) {
  const why = ({ m, s }) => m.now === true ? "you said: read now" : m.now === false ? "you said: can wait" : s > .5 ? "looks like: read now" : "looks like: can wait"
  return "\uFEFF" + [["read order", "why", head], ...readingOrder(items, score).map((x, i) => [i + 1, why(x), x.m.raw])].map(l => l.join(cut)).join("\r\n") + "\r\n"
}
