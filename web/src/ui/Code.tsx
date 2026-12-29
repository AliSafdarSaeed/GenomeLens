import type { CodeRef } from '../chapters'

const files = import.meta.glob<string>(['../../../src/genomelens/**/*.py', '!**/plots.py'], { query: '?raw', import: 'default', eager: true })
const source = (file: string) => Object.entries(files).find(([p]) => p.endsWith(`/genomelens/${file}`))?.[1] ?? ''

/** The text of one top-level function, exactly as it is in the repo. */
export function extract(file: string, fn: string): string {
  const lines = source(file).split(/\r?\n/)
  const from = lines.findIndex((l) => l.startsWith(`def ${fn}(`))
  if (from < 0) return ''
  let to = from + 1
  while (to < lines.length && (/^(\s|\)|$)/.test(lines[to]))) to++
  return lines.slice(from, to).join('\n').trimEnd()
}

const TOKEN = /("""[\s\S]*?"""|'[^'\n]*'|"[^"\n]*")|(#[^\n]*)|\b(def|return|for|in|while|if|elif|else|not|and|or|is|None|True|False|break|continue|import|from|lambda|range|len|raise)\b/g
function paint(code: string) {
  const out = []
  let last = 0
  for (const m of code.matchAll(TOKEN)) {
    out.push(code.slice(last, m.index), <span key={m.index} className={m[1] ? (m[1].startsWith('"""') ? 'c' : 's') : m[2] ? 'c' : 'k'}>{m[0]}</span>)
    last = m.index + m[0].length
  }
  return [...out, code.slice(last)]
}

export default function Code({ refs }: { refs: CodeRef[] }) {
  return (
    <>
      <p>This is not a copy. The site runs these exact Python files in your browser.</p>
      {refs.map((r) => (
        <section key={r.fn} style={{ display: 'grid', gap: 10, minWidth: 0 }}>
          <h3 style={{ fontSize: '1.25rem' }}>{r.name}</h3>
          <dl className="facts"><dt>Time</dt><dd>{r.cost}</dd><dt>Course topic</dt><dd>{r.topic}</dd><dt>File</dt><dd className="mono">src/genomelens/{r.file}</dd></dl>
          <pre className="code" tabIndex={0}><code>{paint(extract(r.file, r.fn))}</code></pre>
        </section>
      ))}
    </>
  )
}
