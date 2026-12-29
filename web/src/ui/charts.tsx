import { useState, type ReactNode } from 'react'
import { fmt, Swatch } from './kit'

export type Series = { name: string; color: string; points: [number, number][]; dash?: boolean }
type Axis = { label: string; log?: boolean; show?: (v: number) => string; ticks?: number[]; max?: number; min?: number }
const W = 560, H = 300, L = 62, R = 118, T = 14, B = 46

const decades = (lo: number, hi: number) => {
  const a = Math.floor(Math.log10(lo)), b = Math.ceil(Math.log10(hi)), step = Math.max(1, Math.ceil((b - a) / 5)), out = []
  for (let e = a; e <= b; e += step) out.push(10 ** e)
  return out
}
const nice = (hi: number) => {
  const raw = hi / 4, p = 10 ** Math.floor(Math.log10(raw)), s = [1, 2, 2.5, 5, 10].find((m) => m * p >= raw)! * p
  return Array.from({ length: Math.ceil(hi / s - 1e-9) + 1 }, (_, i) => +(i * s).toPrecision(6))
}
const short = (v: number) => v >= 1e6 ? `${fmt(v / 1e6, v % 1e6 ? 1 : 0)}M` : v >= 1e3 ? `${fmt(v / 1e3, v % 1e3 ? 1 : 0)}k` : v >= 1 || v === 0 ? fmt(v, v % 1 ? 1 : 0) : String(+v.toPrecision(2))

function Frame({ title, note, head, rows, full, children }: { title: string; note?: ReactNode; head: string[]; rows: (string | number)[][]; full?: boolean; children: ReactNode }) {
  return (
    <figure className={`chart ${full ? 'full' : ''}`} style={{ margin: 0 }}>
      <h3>{title}</h3>{note && <p>{note}</p>}{children}
      <details><summary>Show the numbers</summary><div className="scroll-x"><table className="tbl"><thead><tr>{head.map((h) => <th key={h}>{h}</th>)}</tr></thead>
        <tbody>{rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j} className="num">{c}</td>)}</tr>)}</tbody></table></div></details>
    </figure>
  )
}

export function LineChart({ title, note, series, x, y, full }: { title: string; note?: ReactNode; series: Series[]; x: Axis; y: Axis; full?: boolean }) {
  const [hover, setHover] = useState<number | null>(null)
  const xs = [...new Set(series.flatMap((s) => s.points.map((p) => p[0])))].sort((a, b) => a - b)
  const ys = series.flatMap((s) => s.points.map((p) => p[1]))
  const yt = y.ticks ?? (y.log ? decades(Math.min(...ys), Math.max(...ys)) : nice(y.max ?? Math.max(...ys)))
  const xt = x.ticks ?? xs
  const map = (v: number, a: Axis, lo: number, hi: number) => a.log ? (Math.log10(v) - Math.log10(lo)) / (Math.log10(hi) - Math.log10(lo)) : (v - lo) / (hi - lo)
  const px = (v: number) => L + map(v, x, Math.min(xs[0], ...xt), Math.max(xs[xs.length - 1], ...xt)) * (W - L - R)
  const py = (v: number) => H - B - map(v, y, yt[0], yt[yt.length - 1]) * (H - T - B)
  const xf = x.show ?? short, yf = y.show ?? short
  // keep end labels apart
  const ends = series.map((s) => ({ s, y: py(s.points[s.points.length - 1][1]), x: px(s.points[s.points.length - 1][0]) })).sort((a, b) => a.y - b.y)
  ends.forEach((e, i) => { if (i && e.y - ends[i - 1].y < 17) e.y = ends[i - 1].y + 17 })
  return (
    <Frame title={title} note={note} full={full} head={[x.label, ...series.map((s) => s.name)]} rows={xs.map((v) => [xf(v), ...series.map((s) => { const p = s.points.find((q) => q[0] === v); return p ? yf(p[1]) : 'not run' })])}>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${title}. Values are in the table below.`} onPointerLeave={() => setHover(null)}
        onPointerMove={(e) => { const r = e.currentTarget.getBoundingClientRect(), mx = ((e.clientX - r.left) / r.width) * W; setHover(xs.reduce((a, b) => (Math.abs(px(b) - mx) < Math.abs(px(a) - mx) ? b : a))) }}>
        {yt.map((v) => <g key={v}><line x1={L} x2={W - R} y1={py(v)} y2={py(v)} stroke={v === yt[0] ? '#0b0c10' : '#d8d0bf'} strokeWidth={v === yt[0] ? 2 : 1} /><text x={L - 8} y={py(v) + 4} textAnchor="end" className="axis">{yf(v)}</text></g>)}
        {xt.map((v) => <text key={v} x={px(v)} y={H - B + 18} textAnchor="middle" className="axis">{xf(v)}</text>)}
        <text x={(L + W - R) / 2} y={H - 6} textAnchor="middle" className="axis">{x.label}</text>
        {hover !== null && <line x1={px(hover)} x2={px(hover)} y1={T} y2={H - B} stroke="#0b0c10" strokeDasharray="3 4" />}
        {series.map((s) => (
          <g key={s.name}>
            <polyline points={s.points.map(([a, b]) => `${px(a)},${py(b)}`).join(' ')} fill="none" stroke="#0b0c10" strokeWidth="5.5" strokeLinejoin="round" strokeLinecap="round" strokeDasharray={s.dash ? '7 8' : undefined} />
            <polyline points={s.points.map(([a, b]) => `${px(a)},${py(b)}`).join(' ')} fill="none" stroke={`var(--${s.color})`} strokeWidth="2.8" strokeLinejoin="round" strokeLinecap="round" strokeDasharray={s.dash ? '7 8' : undefined} />
            {s.points.map(([a, b]) => <circle key={a} cx={px(a)} cy={py(b)} r={hover === a ? 6.5 : 4.5} fill={`var(--${s.color})`} stroke="#0b0c10" strokeWidth="1.8" />)}
          </g>
        ))}
        {ends.map((e) => <text key={e.s.name} x={e.x + 11} y={e.y + 4} className="vlabel">{e.s.name}</text>)}
        {hover !== null && (() => {
          const at = series.flatMap((s) => { const p = s.points.find((q) => q[0] === hover); return p ? [{ s, v: p[1] }] : [] })
          const w = 172, h = 26 + at.length * 18, tx = px(hover) + 14 + w > W ? px(hover) - w - 14 : px(hover) + 14
          return <g pointerEvents="none"><rect x={tx} y={T} width={w} height={h} rx="9" fill="#0b0c10" /><text x={tx + 12} y={T + 18} className="vlabel" style={{ fill: '#f5f0e6' }}>{x.label.split(',')[0]}: {xf(hover)}</text>
            {at.map(({ s, v }, i) => <g key={s.name}><rect x={tx + 12} y={T + 27 + i * 18} width="10" height="10" rx="3" fill={`var(--${s.color})`} /><text x={tx + 28} y={T + 36 + i * 18} className="axis" style={{ fill: '#f5f0e6' }}>{s.name}: {yf(v)}</text></g>)}</g>
        })()}
      </svg>
    </Frame>
  )
}

export type Bar = { name: string; color: string; value: number | null }
/** Horizontal bars in groups. With `stack`, one bar per group split into its parts. */
export function Bars({ title, note, groups, show, stack, log, full }: { title: string; note?: ReactNode; groups: { name: string; bars: Bar[] }[]; show: (v: number) => string; stack?: boolean; log?: boolean; full?: boolean }) {
  const names = [...new Map(groups.flatMap((g) => g.bars.map((b) => [b.name, b.color])))]
  const top = stack ? 1 : Math.max(...groups.flatMap((g) => g.bars.map((b) => b.value ?? 0)))
  const len = (v: number) => `${log ? (100 * Math.log10(Math.max(1, v))) / Math.log10(top) : (100 * v) / top}%`
  return (
    <Frame title={title} note={note} full={full} head={['', ...names.map(([n]) => n)]} rows={groups.map((g) => [g.name, ...names.map(([n]) => { const v = g.bars.find((b) => b.name === n)?.value; return v == null ? 'not run' : show(v) })])}>
      <div className="legend">{names.map(([n, c]) => <span key={n}><Swatch c={c} />{n}</span>)}</div>
      <div style={{ display: 'grid', gap: 16 }}>
        {groups.map((g) => (
          <div key={g.name} style={{ display: 'grid', gridTemplateColumns: '104px 1fr', gap: 12, alignItems: 'center' }}>
            <span style={{ fontWeight: 600, fontSize: '0.95rem' }}>{g.name}</span>
            {stack ? (
              <div style={{ display: 'flex', gap: 2 }}>
                {g.bars.filter((b) => b.value).map((b) => <div key={b.name} title={`${b.name}: ${show(b.value!)}`} style={{ flex: `${b.value} 0 5px`, height: 30, background: `var(--${b.color})`, border: '2px solid var(--ink)', borderRadius: 6, padding: '3px 8px', fontWeight: 640, fontSize: '0.88rem', whiteSpace: 'nowrap', overflow: 'hidden' }}>{b.value! > 0.12 ? show(b.value!) : ''}</div>)}
              </div>
            ) : (
              <div style={{ display: 'grid', gap: 5 }}>
                {g.bars.filter((b) => b.value !== null).map((b) => (
                  <div key={b.name} title={`${b.name}: ${show(b.value!)}`} style={{ display: 'flex', alignItems: 'center', gap: 9, paddingRight: 62 }}>
                    <div style={{ width: len(b.value!), minWidth: 6, height: 21, background: `var(--${b.color})`, border: '2px solid var(--ink)', borderRadius: '3px 6px 6px 3px' }} />
                    <span className="num" style={{ fontWeight: 640, fontSize: '0.9rem', marginRight: -62 }}>{show(b.value!)}</span>
                  </div>))}
              </div>
            )}
          </div>
        ))}
      </div>
    </Frame>
  )
}
