import { useEffect, useId, useRef, useState, type CSSProperties, type ReactNode } from 'react'
import glossary from '../content/glossary.json'

export const css = (vars: Record<string, string | number>) => vars as CSSProperties
export const fmt = (n: number, digits = 0) => n.toLocaleString('en-US', { maximumFractionDigits: digits, minimumFractionDigits: digits })
export const pct = (x: number, digits = 0) => `${fmt(100 * x, digits)}%`
export const range = (n: number) => Array.from({ length: Math.max(0, n) }, (_, i) => i)
export const cleanDna = (s: string, max: number) => s.toUpperCase().replace(/[^ACGT]/g, '').slice(0, max)

const PATHS: Record<string, string> = {
  play: 'M7 4.5v15l12-7.5z', pause: 'M7 5h3.5v14H7zM13.5 5H17v14h-3.5z', back: 'M15 5l-7 7 7 7', next: 'M9 5l7 7-7 7',
  end: 'M6 5l7 7-7 7M17 5v14', start: 'M18 5l-7 7 7 7M7 5v14', redo: 'M19 12a7 7 0 1 1-2.2-5.1M19 4v4.5h-4.5', close: 'M6 6l12 12M18 6L6 18',
  code: 'M8.5 7L3.5 12l5 5M15.5 7l5 5-5 5', book: 'M5 5.5A2.5 2.5 0 0 1 7.5 3H19v15H7.5A2.5 2.5 0 0 0 5 20.5zM5 20.5A2.5 2.5 0 0 0 7.5 21H19',
  screen: 'M3.5 5h17v11h-17zM9 20h6M12 16v4', shuffle: 'M4 7h3.5l9 10H20M4 17h3.5l2.5-2.8M13.8 9.8 16.5 7H20M17.5 4.5 20 7l-2.5 2.5M17.5 14.5 20 17l-2.5 2.5', down: 'M12 4v11M7 11l5 5 5-5M5 20h14',
}
export function Icon({ name, size = 19 }: { name: string; size?: number }) {
  const solid = name === 'play' || name === 'pause'
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill={solid ? 'currentColor' : 'none'} stroke="currentColor"
      strokeWidth={solid ? 1.5 : 2.4} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={PATHS[name]} /></svg>
  )
}

export function Btn({ children, color, size = '', ...rest }:
  { color?: string; size?: string } & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button type="button" className={`btn ${size}`} style={color ? css({ '--bg': `var(--${color})` }) : undefined} {...rest}>{children}</button>
}

export function Seg<T extends string | number>({ label, value, options, onChange }:
  { label: string; value: T; options: [T, string][]; onChange: (v: T) => void }) {
  return (
    <div className="field">
      <span>{label}</span>
      <div className="seg" role="group" aria-label={label}>
        {options.map(([v, text]) => <button type="button" key={String(v)} aria-pressed={v === value} onClick={() => onChange(v)}>{text}</button>)}
      </div>
    </div>
  )
}

export function Slider({ label, value, min, max, step = 1, onChange, show, color }:
  { label: string; value: number; min: number; max: number; step?: number; onChange: (v: number) => void; show?: string; color?: string }) {
  const id = useId()
  return (
    <div className="field">
      <span><label htmlFor={id}>{label}</label><b>{show ?? value}</b></span>
      <input id={id} type="range" min={min} max={max} step={step} value={value} onChange={(e) => onChange(+e.target.value)}
        aria-valuetext={show} style={css({ '--p': `${((value - min) / (max - min || 1)) * 100}%`, '--c': `var(--${color ?? 'sun'})` })} />
    </div>
  )
}

/** Less important settings, folded away so the main ones stand out. */
export function More({ children }: { children: ReactNode }) {
  return <details className="more"><summary>More options</summary><div className="controls">{children}</div></details>
}

export function Swatch({ c }: { c: string }) { return <i className="swatch" style={css({ '--c': `var(--${c})` })} /> }
export function Legend({ items }: { items: [string, string][] }) {
  return <div className="legend">{items.map(([c, t]) => <span key={t}><Swatch c={c} />{t}</span>)}</div>
}
export function Stat({ value, label, c }: { value: ReactNode; label: string; c?: string }) {
  return <div className="stat"><b>{value}</b><span>{c && <Swatch c={c} />}{label}</span></div>
}
export function Flag({ c, children }: { c: string; children: ReactNode }) {
  return <div className="flag" role="status" style={css({ '--c': `var(--${c})` })}>{children}</div>
}

/** A word with its plain-language meaning on hover, focus or tap. */
export function Term({ w, children }: { w: keyof typeof glossary; children?: ReactNode }) {
  const [at, setAt] = useState<{ x: number; y: number; up: boolean } | null>(null)
  const ref = useRef<HTMLButtonElement>(null)
  const open = () => {
    const r = ref.current!.getBoundingClientRect()
    const up = r.bottom + 190 > innerHeight
    setAt({ x: Math.min(Math.max(12, r.left), innerWidth - 302), y: up ? r.top - 8 : r.bottom + 8, up })
  }
  const close = () => setAt(null)
  return (
    <button type="button" ref={ref} className="term" onMouseEnter={open} onMouseLeave={close} onFocus={open} onBlur={close} onClick={open}>
      {children ?? w}
      {at && <span className="pop" role="tooltip" style={{ left: at.x, top: at.y, transform: at.up ? 'translateY(-100%)' : undefined }}><b>{w}</b>{glossary[w]}</span>}
    </button>
  )
}

/** Steps 0 .. n-1 with play and pause. Goes back to `from` whenever `key` changes. Playback pauses on its own at `stops`. */
export function useSteps(n: number, key: string, base = 420, from = 0, stops: number[] = []) {
  const stopKey = stops.join(',')
  const [t, setT] = useState(from)
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState(1)
  useEffect(() => { setT(from); setPlaying(false) }, [key, from])
  useEffect(() => {
    if (!playing) return
    if (t >= n - 1) { setPlaying(false); return }
    const id = setTimeout(() => {
      const next = Math.min(n - 1, t + 1)
      setT(next)
      if (stopKey.split(',').includes(String(next))) setPlaying(false)
    }, base / speed)
    return () => clearTimeout(id)
  }, [playing, t, n, speed, base, stopKey])
  const go = (v: number) => { setPlaying(false); setT(Math.max(0, Math.min(n - 1, v))) }
  const toggle = () => { if (t >= n - 1) { setT(from); setPlaying(true) } else setPlaying(!playing) }
  return { t: Math.min(t, Math.max(0, n - 1)), n, playing, speed, setSpeed, go, toggle }
}
export type Steps = ReturnType<typeof useSteps>

export function Transport({ s, color, noun = 'Step' }: { s: Steps; color?: string; noun?: string }) {
  const toggle = useRef(s.toggle)
  toggle.current = s.toggle
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement
      if (e.key !== ' ' || /^(INPUT|BUTTON|A|SELECT|SUMMARY)$/.test(el.tagName)) return
      e.preventDefault()
      toggle.current()
    }
    addEventListener('keydown', onKey)
    return () => removeEventListener('keydown', onKey)
  }, [])
  return (
    <>
      <Btn size="square" color={color ?? 'sun'} onClick={s.toggle} aria-label={s.playing ? 'Pause' : 'Play'}><Icon name={s.playing ? 'pause' : 'play'} /></Btn>
      <Btn size="square" onClick={() => s.go(s.t - 1)} disabled={s.t === 0} aria-label="One step back"><Icon name="back" /></Btn>
      <Btn size="square" onClick={() => s.go(s.t + 1)} disabled={s.t >= s.n - 1} aria-label="One step forward"><Icon name="next" /></Btn>
      <div className="grow">
        <Slider label={`${noun} ${fmt(s.t + 1)} of ${fmt(s.n)}`} show="" min={0} max={Math.max(1, s.n - 1)} value={s.t} onChange={s.go} color={color} />
      </div>
      <div className="seg hide-s" role="group" aria-label="Speed">
        {([[1, '1x'], [3, '3x'], [10, '10x']] as const).map(([v, l]) => <button type="button" key={v} aria-pressed={s.speed === v} onClick={() => s.setSpeed(v)}>{l}</button>)}
      </div>
    </>
  )
}

export function Waiting({ what = 'Starting Python in your browser' }: { what?: string }) {
  return (
    <div className="wait" role="status">
      <div className="bounce">{['mint', 'sky', 'sun', 'tanger'].map((c, i) => <i key={c} style={{ background: `var(--${c})`, animationDelay: `${i * 0.12}s` }} />)}</div>
      {what}
    </div>
  )
}

/** Ask for a guess before showing the answer. */
export function Predict({ question, options, answer, children }:
  { question: string; options: string[]; answer: number; children: (guess: number) => ReactNode }) {
  const [guess, setGuess] = useState<number | null>(null)
  if (guess !== null) return <>{children(guess)}</>
  return (
    <div className="panel predict" style={{ maxWidth: 520 }}>
      <h2 style={{ fontSize: '1.35rem' }}>{question}</h2>
      <div className="opts">{options.map((o, i) => <Btn key={o} onClick={() => setGuess(i)}>{o}</Btn>)}</div>
      <button type="button" className="term" style={{ justifySelf: 'start', cursor: 'pointer' }} onClick={() => setGuess(answer)}>Just show me</button>
    </div>
  )
}
