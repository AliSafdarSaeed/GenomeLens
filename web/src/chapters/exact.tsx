import { motion } from 'motion/react'
import { useMemo, useState, type ReactNode } from 'react'
import { correctAt, naiveExtra, worstCase } from '../data/results'
import { usePy } from '../py/client'
import { AlgoTag } from '../ui/algos'
import { Beat } from '../ui/Beat'
import { Btn, cleanDna, css, Flag, fmt, Icon, Legend, pct, Predict, range, Seg, Stat, Term, Transport, useSteps, Waiting } from '../ui/kit'
import { PHIX, type SimRead } from './problem'

type NaiveFrame = { shift: number; j: number; match: boolean; comparisons: number; found: number[] }
type KmpFrame = { phase: 'build' | 'scan'; i: number; q: number; match: boolean; action: string; new_q: number; found: number[]; comparisons: number; pi: number[] }
type Run<F> = { frames: F[]; positions: number[]; comparisons: number }
type Exact = { naive: Run<NaiveFrame>; kmp: Run<KmpFrame> }

// About 20 letters, so every tile is big enough to read from the back of a room
const EXAMPLES: Record<string, [string, string]> = {
  dna: [PHIX.slice(2010, 2030), PHIX.slice(2023, 2029)],
  repeat: ['ACACACAGTACACACACAGC', 'ACACAG'],
  worst: ['A'.repeat(20), 'AAAAAC'],
}

type Look = { i: number; j: number; shift: number; match: boolean; kept: number; full: boolean }
/** Naive and KMP frames in one shape: which text letter was looked at, and where the pattern sat. */
function looks(run: Exact, who: 'naive' | 'kmp'): Look[] {
  if (who === 'naive') return run.naive.frames.map((f) => ({ i: f.shift + f.j, j: f.j, shift: f.shift, match: f.match, kept: 0, full: false }))
  let kept = 0
  return run.kmp.frames.filter((f) => f.phase === 'scan').map((f) => {
    const look = { i: f.i, j: f.q, shift: f.action === 'found' ? f.i - f.q + 1 : f.i - f.q, match: f.match, kept, full: f.action === 'found' }
    if (f.action === 'jump' || f.action === 'found') kept = f.new_q
    else if (f.action === 'move_on') kept = 0
    return look
  })
}

/** Text on top with a tower per letter (how often it was read), pattern sliding underneath. */
function SearchBoard({ text, pattern, steps, t, slim, ghost }: { text: string; pattern: string; steps: Look[]; t: number; slim?: boolean; ghost?: number }) {
  const now = steps[t]
  const counts = useMemo(() => {
    const c = new Array(text.length).fill(0)
    for (const s of steps.slice(0, t + 1)) if (!s.full) c[s.i]++
    return c
  }, [steps, t, text])
  const block = slim ? 9 : 12
  return (
    <div className="strip" style={{ ...css({ '--n': text.length }), display: 'block' }}>
      {!slim && <p className="row-label" style={{ marginBottom: 6 }}>Text (the genome) on top, pattern (the read) below</p>}
      <div style={{ display: 'flex', alignItems: 'flex-end', height: block * (pattern.length + (slim ? 0 : 1)) + 6 }} aria-hidden="true">
        {counts.map((c, i) => (
          <div key={i} style={{ width: 'var(--t)', height: c * block, flex: 'none', padding: '0 calc(var(--t) * 0.12)', transition: 'height .16s' }}>
            <div style={{ height: '100%', visibility: c ? 'visible' : 'hidden', borderStyle: 'solid', borderColor: 'var(--ink)', borderWidth: '1.5px 1.5px 0', borderRadius: '4px 4px 0 0',
              background: `repeating-linear-gradient(to top, transparent 0 ${block - 1.5}px, var(--ink) ${block - 1.5}px ${block}px), linear-gradient(to top, var(--stone) ${block}px, var(--coral) ${block}px)` }} />
          </div>
        ))}
      </div>
      <div style={{ display: 'flex' }}>
        {text.split('').map((c, i) => <span key={i} className={`tile ${!slim && now && !now.full && i === now.i ? 'now' : ''}`}>{c}</span>)}
      </div>
      {!slim && now && (
        <>
          {/* a slow glide, so the jump is something you watch, not a teleport */}
          <motion.div className="piece" style={{ display: 'flex', marginTop: 16 }} initial={false} animate={{ x: `calc(var(--t) * ${now.shift})` }} transition={{ type: 'spring', stiffness: 110, damping: 19 }}>
            {pattern.split('').map((c, j) => {
              const state = now.full ? 'ok' : j === now.j ? (now.match ? 'ok' : 'bad') : j < now.j ? (j < now.kept ? 'kept' : 'ok') : ''
              return <span key={j} className={`tile ${state}`}>{c}</span>
            })}
          </motion.div>
          {ghost !== undefined && (
            <div style={{ marginTop: 10 }} aria-hidden="true">
              <div style={{ display: 'flex', opacity: 0.5, outline: '2px dashed var(--ink-3)', outlineOffset: 3, borderRadius: 7, width: 'max-content', transform: `translateX(calc(var(--t) * ${ghost}))` }}>
                {pattern.split('').map((c, j) => <span key={j} className="tile dim">{c}</span>)}
              </div>
              <p className="row-label muted" style={{ marginTop: 6 }}>Faded: where naive would restart, reading it all again</p>
            </div>
          )}
        </>
      )}
    </div>
  )
}

function ExampleTools({ ex, setEx, text, setText, pattern, setPattern }: {
  ex: string; setEx: (v: string) => void; text: string; setText: (v: string) => void; pattern: string; setPattern: (v: string) => void
}) {
  return (
    <>
      <Seg label="Example" value={ex} onChange={(v) => { setEx(v); if (EXAMPLES[v]) { setText(EXAMPLES[v][0]); setPattern(EXAMPLES[v][1]) } }}
        options={[['dna', 'Real DNA'], ['repeat', 'Repeats'], ['worst', 'Worst case']]} />
      <label className="field"><span>Or type your own pattern</span>
        <input className="text-in" value={pattern} spellCheck={false} onChange={(e) => { setPattern(cleanDna(e.target.value, 9)); setEx('own') }} />
      </label>
    </>
  )
}
function useExample(start: string) {
  const [ex, setEx] = useState(start)
  const [text, setText] = useState(EXAMPLES[start][0])
  const [pattern, setPattern] = useState(EXAMPLES[start][1])
  const run = usePy<Exact>('exact', pattern.length > 0 ? { text, pattern } : null)
  return { tools: { ex, setEx, text, setText, pattern, setPattern }, text, pattern, data: run.stale ? null : run.data }
}

function Search({ who, start }: { who: 'naive' | 'kmp'; start: string }) {
  const { tools, text, pattern, data } = useExample(start)
  const steps = useMemo(() => (data ? looks(data, who) : []), [data, who])
  const scan = useMemo(() => (data ? data.kmp.frames.filter((f) => f.phase === 'scan') : []), [data])
  // KMP's first real jump (a mismatch after some matches) is the moment to stop and look at
  const firstJump = who === 'kmp' ? steps.findIndex((x) => !x.match && !x.full && x.j > 0) : -1
  const s = useSteps(steps.length, who + text + pattern, 380, 0, firstJump > 0 ? [firstJump] : [])
  const now = steps[s.t]
  const build = data ? data.kmp.comparisons - data.kmp.frames.filter((f) => f.phase === 'scan' && f.action !== 'found').length : 0
  const reads = steps.slice(0, s.t + 1).filter((x) => !x.full).length
  const again = reads - new Set(steps.slice(0, s.t + 1).filter((x) => !x.full).map((x) => x.i)).size
  const jump = who === 'kmp' && now && !now.match && now.j > 0 ? scan[s.t].new_q : -1
  const resumed = who === 'kmp' && now && now.kept > 0 && now.j === now.kept
  const plural = (k: number) => (k === 1 ? 'letter' : 'letters')
  const say = !now ? 'Type a pattern to start.'
    : now.full ? <span><b>Found it</b> at position {now.shift}.</span>
      : resumed ? <span><b>The blue {plural(now.kept)} {now.kept === 1 ? 'is' : 'are'} already known to match,</b> so KMP skips {now.kept === 1 ? 'it' : 'them'} and compares the next one: {text[now.i]} {now.match ? 'matches' : 'is not'} {pattern[now.j]}.</span>
        : now.match ? <span><b>{text[now.i]} matches {pattern[now.j]}.</b> Move to the next letter{who === 'naive' && now.j === pattern.length - 1 ? <>. That was the last one: <b>found at {now.shift}</b></> : ''}.</span>
          : who === 'naive' ? <span><b>{text[now.i]} is not {pattern[now.j]}.</b> Slide one step right and start again from the pattern's first letter.</span>
            : jump > 0 ? <span><b>{text[now.i]} is not {pattern[now.j]}.</b> But KMP remembers what it just matched, <b>{pattern.slice(0, now.j)}</b>. Its end, <b>{pattern.slice(0, jump)}</b>, is how the pattern starts. So it slides {now.j - jump} and keeps those {jump} {plural(jump)}, without going back in the text.</span>
              : jump === 0 ? <span><b>{text[now.i]} is not {pattern[now.j]}.</b> Nothing it matched can be reused, so the pattern slides past. Still no going back in the text.</span>
                : <span><b>{text[now.i]} is not {pattern[now.j]}.</b> Nothing matched yet, so move on one letter.</span>
  return who === 'naive' ? (
    <Beat algo={['naive']} title="Simplest idea: try every position"
      text={<>
        <p>Find a short pattern (a read) inside a long text (the genome). Simplest way: compare letter by letter; on a mismatch, slide one step and start over.</p>
        <p>Blocks above a letter count how often it was read. <strong>Red blocks are wasted work.</strong></p>
      </>}
      controls={<ExampleTools {...tools} />}
      takeaway={tools.ex === 'worst' ? 'Naive forgets everything it learned at each slide, so it reads the same letters again and again: up to n x m comparisons.' : 'On real DNA a mismatch usually comes early, so little work is wasted. Now try the worst case.'}
      say={say} bar={data && <Transport s={s} color="stone" noun="Comparison" />}>
      {!data ? <Waiting /> : <>
        <SearchBoard text={text} pattern={pattern} steps={steps} t={s.t} />
        <div className="stats"><Stat value={reads} label="letters read" /><Stat c="coral" value={again} label="read again" /></div>
      </>}
    </Beat>
  ) : (
    <Beat algo={['kmp']} title="KMP never goes back"
      text={<>
        <p>Same search, one difference: <strong>KMP remembers what it has already matched.</strong> When a letter fails, it checks whether the end of what it matched is also how the pattern starts. If so, it keeps those letters.</p>
        <p>Press play. It stops by itself at the first time this happens. The faded row shows where naive would have gone instead.</p>
      </>}
      controls={<ExampleTools {...tools} />}
      takeaway="KMP never steps back in the text, so the work grows with the text's length (n + m), never n x m, whatever the input."
      say={say} bar={data && <Transport s={s} color="sky" noun="Comparison" />}>
      {!data ? <Waiting /> : <>
        <SearchBoard text={text} pattern={pattern} steps={steps} t={s.t} ghost={jump > 0 && now ? now.shift + 1 : undefined} />
        <div className="stats"><Stat value={reads} label="letters read" /><Stat c="coral" value={again} label="read again" /><Stat value={build} label="spent preparing (next step)" /><Legend items={[['mint', 'Matched now'], ['sky', 'Kept, not read again'], ['coral', 'Mismatch']]} /></div>
      </>}
    </Beat>
  )
}

// One first try that breaks, then where each method puts the pattern next.
const JT = 'ACACACAGTACA', JP = 'ACACAG'

/** How the pattern fares at shift s: KMP's 3 known letters are not compared again; after a mismatch the rest is never looked at. */
function tryAt(s: number) {
  let broke = false
  return JP.split('').map((c, j) => {
    if (broke) return 'dim'
    if (s === 2 && j < 3) return 'kept'
    if (JT[s + j] === c) return 'ok'
    broke = true
    return 'bad'
  })
}

function JumpRow({ label, shift, delay, note }: { label: ReactNode; shift: number; delay: number; note: ReactNode }) {
  return (
    <>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, margin: '12px 0 4px' }}>
        {label}
        <motion.span className="muted" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: delay + 0.6 }}>{note}</motion.span>
      </div>
      <motion.div className="piece" style={{ display: 'flex' }} initial={{ x: 0 }} animate={{ x: `calc(var(--t) * ${shift})` }} transition={{ type: 'spring', stiffness: 90, damping: 18, delay }}>
        {tryAt(shift).map((st, j) => <span key={j} className={`tile ${st}`}>{JP[j]}</span>)}
      </motion.div>
    </>
  )
}

function JumpChoice() {
  const { data } = usePy<{ pi: number[] }>('prefix', { pattern: JP })
  const pi = data?.pi
  return (
    <Beat algo={['kmp']} title="How far does each one jump?"
      text={<>
        <p><strong>KMP jumps 2</strong>: the end of what matched, ACA, is how the pattern starts, so those letters already line up.</p>
        <p><strong>Naive jumps 1</strong> and re-reads from the first letter.</p>
      </>}
      controls={pi && (
        <div style={{ display: 'grid', gap: 4 }}>
          <span className="row-label">How KMP knew: its cheat sheet</span>
          <div className="strip" style={{ ...css({ '--n': JP.length, '--max': '2.2rem' }), display: 'block' }}>
            <div style={{ display: 'flex' }}>{JP.split('').map((c, j) => <span key={j} className={`tile ${j < 5 ? 'ok' : 'dim'}`}>{c}</span>)}</div>
            <div style={{ display: 'flex' }}>{pi.map((v, j) => <span key={j} className={`tile ${j === 4 ? 'now' : ''}`}>{v}</span>)}</div>
          </div>
          <span className="muted">After 5 matched letters: keep {pi[4]}, so jump 5 - {pi[4]} = {5 - pi[4]}.</span>
        </div>
      )}
      takeaway={<>KMP works out each jump once, before searching, from the pattern alone. That list is its cheat sheet, the <Term w="prefix table">prefix table</Term>.</>}
      say={<span>First try: <b>ACACA</b> matched, then the text has <b>C</b> where the pattern needs <b>G</b>. <b>KMP jumps 2, naive jumps 1.</b></span>}>
      <div className="strip" style={{ ...css({ '--n': JT.length, '--max': '2.8rem' }), display: 'block' }}>
        <p className="row-label" style={{ marginBottom: 4 }}>Text (the genome)</p>
        <div style={{ display: 'flex' }}>{JT.split('').map((c, i) => <span key={i} className={`tile ${i === 5 ? 'now' : ''}`}>{c}</span>)}</div>
        <p className="row-label" style={{ margin: '12px 0 4px' }}>First try</p>
        <div className="piece" style={{ display: 'flex' }}>{JP.split('').map((c, j) => <span key={j} className={`tile ${j < 5 ? 'ok' : 'bad'}`}>{c}</span>)}</div>
        <JumpRow label={<AlgoTag a="kmp" plain />} shift={2} delay={0.4} note={<>jumps <b>2</b>, keeps ACA, checks the rest: <b>found</b></>} />
        <JumpRow label={<AlgoTag a="naive" plain />} shift={1} delay={1.4} note={<>jumps <b>1</b>: C is not A, fails and slides again</>} />
      </div>
    </Beat>
  )
}

function Race() {
  const { data } = usePy<Exact>('exact', { text: EXAMPLES.worst[0], pattern: EXAMPLES.worst[1] })
  const w = worstCase
  const per = 100_000
  const extra = [Math.min(...naiveExtra), Math.max(...naiveExtra)]
  return (
    <Beat algo={['naive', 'kmp']} title="Does the guarantee matter?"
      text={<>
        <p>Left alone on a hostile input, naive reads nearly every letter once per pattern position. KMP reads each at most about twice.</p>
        <p>Below is the same contest on {fmt(w.size)} letters with a 100-letter pattern, from our benchmark.</p>
      </>}
      takeaway={`On real DNA naive does only ${pct(extra[0])} to ${pct(extra[1])} more work than KMP. What KMP buys is a promise: no input can make it slow.`}>
      {!data ? <Waiting /> : <>
        <div style={{ display: 'grid', gap: 18, width: '100%', justifyItems: 'center' }}>
          {(['naive', 'kmp'] as const).map((who) => {
            const steps = looks(data, who)
            return (
              <div key={who}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}><AlgoTag a={who} plain /><span className="num">{data[who].comparisons} comparisons</span></div>
                <SearchBoard slim text={EXAMPLES.worst[0]} pattern={EXAMPLES.worst[1]} steps={steps} t={steps.length - 1} />
              </div>)
          })}
        </div>
        <Predict question={`On ${fmt(w.size)} letters, how many times fewer comparisons does KMP need?`} options={['2 times', '10 times', '50 times']} answer={2}>
          {(g) => (
            <div className="panel" style={{ display: 'grid', gap: 12, maxWidth: 640 }}>
              <strong>{g === 2 ? `Yes, about ${fmt(w.ratio)} times.` : `More than that: about ${fmt(w.ratio)} times.`} Each block is {fmt(per)} comparisons.</strong>
              {([['Naive', w.naive, 'stone'], ['KMP', w.kmp, 'sky']] as const).map(([name, v, c]) => (
                <div key={name} style={{ display: 'grid', gridTemplateColumns: '60px 1fr auto', gap: 12, alignItems: 'center' }}>
                  <b>{name}</b>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px 4px' }}>
                    {range(Math.max(1, Math.round(v / per))).map((i) => (
                      <motion.i key={i} initial={{ y: -26, opacity: 0 }} animate={{ y: 0, opacity: 1 }} transition={{ delay: i * 0.018 }}
                        style={{ width: 13, height: 13, background: `var(--${c})`, border: '1.5px solid var(--ink)', borderRadius: 4, boxShadow: '0 3px 0 var(--ink)' }} />))}
                  </div>
                  <span className="num">{fmt(v)}</span>
                </div>
              ))}
            </div>
          )}
        </Predict>
      </>}
    </Beat>
  )
}

const BASES = 'ACGT'
export const flip = (seq: string, i: number, home: string) => {
  const next = seq[i] === home[i] ? BASES[(BASES.indexOf(seq[i]) + 1) % 4] : home[i]
  return seq.slice(0, i) + next + seq.slice(i + 1)
}

function BreakIt() {
  const { data } = usePy<SimRead[]>('reads', { genome: 'phix174', n: 1, seed: 7 })
  const home = data?.[0].seq ?? ''
  const [edit, setEdit] = useState<string | null>(null)
  const read = edit ?? home
  const { data: hit, stale } = usePy<{ positions: number[]; comparisons: number }>('find_exact', read ? { genome: 'phix174', read } : null)
  const typos = range(home.length).filter((i) => read[i] !== home[i]).length
  const one = correctAt('kmp', 0.01)
  return (
    <Beat algo={['kmp']} title="Now break one letter"
      text={<>
        <p>A real 100-letter read, searched with KMP in all of phiX174. It is found at once.</p>
        <p><strong>Press any letter</strong> to turn it into a typo, and the search runs again.</p>
      </>}
      controls={<Btn onClick={() => setEdit(null)} disabled={!typos}><Icon name="redo" />Fix the typos</Btn>}
      takeaway={`Exact search is all or nothing. At 1% typos, KMP placed only ${pct(Math.min(...Object.values(one)))} to ${pct(Math.max(...Object.values(one)))} of reads in our benchmark.`}>
      {!home ? <Waiting /> : <>
        <div style={{ display: 'grid', gap: 10, width: '100%', justifyItems: 'center' }}>
          {range(4).map((row) => (
            <div key={row} className="strip" style={css({ '--n': 25 })}>
              {read.slice(row * 25, row * 25 + 25).split('').map((c, k) => {
                const i = row * 25 + k
                return <button type="button" key={i} className={`tile ${read[i] !== home[i] ? 'bad' : ''}`} aria-label={`Letter ${i + 1}: ${c}`} onClick={() => setEdit(flip(read, i, home))}>{c}</button>
              })}
            </div>
          ))}
        </div>
        <div style={{ opacity: stale ? 0.5 : 1, display: 'grid', justifyItems: 'center', gap: 10 }}>
          {hit && (hit.positions.length
            ? <Flag c="mint">Found at position {fmt(hit.positions[0])}</Flag>
            : <Flag c="coral">Found nowhere</Flag>)}
          {hit && <p className="muted num">{fmt(hit.comparisons)} comparisons{hit.positions.length ? '' : ', all for nothing'}</p>}
        </div>
      </>}
    </Beat>
  )
}

export const exactBeats = [
  () => <Search key="n" who="naive" start="dna" />, () => <Search key="k" who="kmp" start="repeat" />, JumpChoice, Race, BreakIt]
