// Pure functions, tested in test/learn.test.mjs. src/page.py copies them into the page

// Words and pairs of words, without accents: the same as TfidfVectorizer(ngram_range=(1, 2), strip_accents="unicode")
function terms(text) {
  const words = text.toLowerCase().normalize("NFKD").replace(/\p{Mn}/gu, "").match(/[\p{L}\p{N}_]{2,}/gu) ?? [], count = new Map()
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
  const text = new TextDecoder("utf-8").decode(bytes)
  return text.includes("\uFFFD") ? new TextDecoder("windows-1252").decode(bytes) : text
}

// Any separator, and line breaks inside quotes. raw: each line as written, to give it back unchanged
function readTable(text, cut) {
  text = text.replace(/^\uFEFF?(sep=.(\r\n|\r|\n))?/i, "")
  const first = text.split(/\r?\n|\r/, 1)[0]; cut ??= [",", ";", "\t"].sort((a, b) => first.split(b).length - first.split(a).length)[0]
  const rows = [], raw = []; let row = [], cell = "", quoted = false, start = 0
  const endCell = () => { row.push(cell.trim()); cell = "" }, endRow = end => { endCell(); if (row.some(Boolean)) { rows.push(row); raw.push(text.slice(start, end)) } row = [] }
  for (let i = 0; i < text.length; i++) {
    const c = text[i]
    if (quoted) { if (c !== '"') cell += c; else if (text[i + 1] === '"') { cell += c; i++ } else quoted = false }
    else if (c === '"' && !cell.trim()) { quoted = true; cell = "" }
    else if (c === cut) endCell()
    else if (c === "\n" || c === "\r") { endRow(i); if (c === "\r" && text[i + 1] === "\n") i++; start = i + 1 }
    else cell += c
  }
  endRow(text.length)
  return { rows, raw, cut }
}

// The messages are in the column with the longest texts. A first line as long as a message is not a title
const typical = list => [...list].sort((a, b) => a - b)[list.length >> 1] ?? 0
function readMessages(text, { plain = false, column } = {}) {
  const lines = !plain || /^[^\n"]*\t/.test(text) ? null : text.split(/\r?\n|\r/).filter(l => l.trim())
  const { rows, raw, cut } = lines && !/^\s*"/.test(text) ? { rows: lines.map(l => [l.trim()]), raw: lines, cut: "\t" } : readTable(text, plain ? "\t" : undefined)
  const width = Math.max(0, ...rows.map(r => r.length)), body = rows.slice(1), long = i => typical(body.map(r => (r[i] ?? "").length))
  const columns = Array.from({ length: width }, (_, i) => i), best = column ?? columns.reduce((a, b) => long(b) > long(a) ? b : a, 0)
  const titled = rows.length > 1 && !(plain && width === 1) && !rows[0].some(c => c.length > 60) && rows[0].every(c => !/\d{3}/.test(c))
  const start = titled ? 1 : 0, items = []
  rows.slice(start).forEach((r, i) => { if (r[best]) items.push({ text: r[best], raw: raw[i + start], count: terms(r[best]) }) })
  return { items, cut, column: best, columns: columns.map(i => (titled && rows[0][i]) || `Column ${i + 1}`), head: titled ? raw[0] : columns.map(i => width === 1 ? "message" : `column ${i + 1}`).join(cut) }
}

// The visitor's own lines, unchanged, after the reading order and the reason
function sortedFile({ items, head, cut }, score) {
  const why = ({ m, s }) => m.now === true ? "you said: read now" : m.now === false ? "you said: can wait" : `score ${Math.round(100 * s)} of 100`
  return "\uFEFF" + [["read order", "why", head], ...readingOrder(items, score).map((x, i) => [i + 1, why(x), x.m.raw])].map(l => l.join(cut)).join("\r\n") + "\r\n"
}
