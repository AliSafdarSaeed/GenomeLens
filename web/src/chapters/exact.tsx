import { motion } from 'motion/react'
import { useMemo, useState } from 'react'
import { correctAt, naiveExtra, worstCase } from '../data/results'
import { usePy } from '../py/client'
import { Beat } from '../ui/Beat'
import { Btn, cleanDna, css, Flag, fmt, Icon, Legend, pct, Predict, range, Seg, Stat, Term, Transport, useSteps, Waiting } from '../ui/kit'
import { PHIX, type SimRead } from './problem'

type NaiveFrame = { shift: number; j: number; match: boolean; comparisons: number; found: number[] }
type KmpFrame = { phase: 'build' | 'scan'; i: number; q: number; match: boolean; action: string; new_q: number; found: number[]; comparisons: number; pi: number[] }
type Run<F> = { frames: F[]; positions: number[]; comparisons: number }
type Exact = { naive: Run<NaiveFrame>; kmp: Run<KmpFrame> }

const EXAMPLES: Record<string, [string, string]> = {
  dna: [PHIX.slice(2000, 2036), PHIX.slice(2023, 2029)],
  repeat: ['ACACACAGTACACACACAGCACACAGACACACAC', 'ACACAG'],
  worst: ['A'.repeat(32), 'AAAAAC'],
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
function SearchBoard({ text, pattern, steps, t, slim }: { text: string; pattern: string; steps: Look[]; t: number; slim?: boolean }) {
  const now = steps[t]
  const counts = useMemo(() => {
    const c = new Array(text.length).fill(0)
    for (const s of steps.slice(0, t + 1)) if (!s.full) c[s.i]++
    return c
  }, [steps, t, text])
  const block = slim ? 9 : 12
  return (
    <div className="strip" style={{ ...css({ '--n': text.length }), display: 'block' }}>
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
        <motion.div className="piece" style={{ display: 'flex', marginTop: 16 }} initial={false} animate={{ x: `calc(var(--t) * ${now.shift})` }} transition={{ type: 'spring', stiffness: 420, damping: 34 }}>
          {pattern.split('').map((c, j) => {
            const state = now.full ? 'ok' : j === now.j ? (now.match ? 'ok' : 'bad') : j < now.j ? (j < now.kept ? 'kept' : 'ok') : ''
            return <span key={j} className={`tile ${state}`}>{c}</span>
          })}
        </motion.div>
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
  const s = useSteps(steps.length, who + text + pattern, 330)
  const now = steps[s.t]
  const build = data ? data.kmp.comparisons - data.kmp.frames.filter((f) => f.phase === 'scan' && f.action !== 'found').length : 0
  const reads = steps.slice(0, s.t + 1).filter((x) => !x.full).length
  const again = reads - new Set(steps.slice(0, s.t + 1).filter((x) => !x.full).map((x) => x.i)).size
  const jump = who === 'kmp' && now && !now.match && now.j > 0 ? data!.kmp.frames.filter((f) => f.phase === 'scan')[s.t].new_q : -1
  const say = !now ? 'Type a pattern to start.'
    : now.full ? <span><b>Full match</b> at position {now.shift}.</span>
      : now.match ? <span><b>{text[now.i]} matches {pattern[now.j]}.</b> Move to the next letter{who === 'naive' && now.j === pattern.length - 1 ? <>. That was the last one: <b>found at {now.shift}</b></> : ''}.</span>
        : who === 'naive' ? <span><b>{text[now.i]} is not {pattern[now.j]}.</b> Slide one step right and start again from the first letter.</span>
          : jump >= 0 ? <span><b>{text[now.i]} is not {pattern[now.j]}.</b> The table says: keep {jump} matched {jump === 1 ? 'letter' : 'letters'} and slide {now.j - jump}. Stay on the same text letter.</span>
            : <span><b>{text[now.i]} is not {pattern[now.j]}.</b> Nothing matched yet, so move on one letter.</span>
  return who === 'naive' ? (
    <Beat title="Simplest idea: try every position"
      text={<>
        <p>Put the pattern under the text and compare letter by letter. On a mismatch, slide one step and start over.</p>
        <p>The blocks above each letter count how often it was read. <strong>Red blocks are repeat work.</strong></p>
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
    <Beat title="KMP never goes back"
      text={<>
        <p>Same search, but on a mismatch KMP looks up how much of the match it can keep. The <strong>blue letters</strong> are known to match, so they are not read again.</p>
        <p>Only the letter that broke the match gets a second look. Compare the towers with the last search.</p>
      </>}
      controls={<ExampleTools {...tools} />}
      takeaway="The pointer in the text only moves forward. Work grows with n + m, not n x m, whatever the input."
      say={say} bar={data && <Transport s={s} color="sky" noun="Comparison" />}>
      {!data ? <Waiting /> : <>
        <SearchBoard text={text} pattern={pattern} steps={steps} t={s.t} />
        <div className="stats"><Stat value={reads} label="letters read" /><Stat c="coral" value={again} label="read again" /><Stat value={build} label="to build the table" /></div>
        <Legend items={[['mint', 'Matched now'], ['sky', 'Kept, not read again'], ['coral', 'Mismatch']]} />
      </>}
    </Beat>
  )
}

function PrefixTable() {
  const [pattern, setPattern] = useState('ACACAG')
  const [at, setAt] = useState(4)
  const { data } = usePy<{ pi: number[] }>('prefix', pattern.length > 1 ? { pattern } : null)
  const pi = data?.pi.length === pattern.length ? data.pi : null
  const q = Math.min(at, pattern.length - 1)
  const keep = pi?.[q] ?? 0
  const slide = q + 1 - keep
  return (
    <Beat title="KMP's trick: remember the pattern"
      text={<>
        <p>Say the first few letters matched and then it broke. We already know what those text letters are: they equal the pattern's own start.</p>
        <p>So ask once, before searching: <strong>does the matched part end the way the pattern begins?</strong> If so, slide straight there.</p>
      </>}
      controls={<label className="field"><span>Pattern</span><input className="text-in" value={pattern} spellCheck={false} onChange={(e) => setPattern(cleanDna(e.target.value, 10))} /></label>}
      takeaway={<>These numbers are the <Term w="prefix table">prefix table</Term>. It depends only on the pattern and takes O(m) to build.</>}
      say={pi ? <span>After matching <b>{pattern.slice(0, q + 1)}</b>, {keep ? <>its last {keep} {keep === 1 ? 'letter' : 'letters'} (<b>{pattern.slice(0, keep)}</b>) also start the pattern. Keep {keep}, slide {slide}.</> : <>nothing at its end starts the pattern. Keep 0, slide past it.</>}</span> : 'Type at least two letters.'}>
      {!pi ? <Waiting /> : (
        <div className="strip" style={{ ...css({ '--n': pattern.length * 2 - 1, '--max': '58px' }), display: 'block' }}>
          <p className="row-label" style={{ marginBottom: 8 }}>Matched so far (press a letter to choose how many)</p>
          <div style={{ display: 'flex' }}>
            {pattern.split('').map((c, j) => (
              <button type="button" key={j} aria-label={`${j + 1} letters matched`} aria-pressed={j === q} className={`tile ${j > q ? 'dim' : j > q - keep ? 'kept' : 'ok'}`} onClick={() => setAt(j)}>{c}</button>
            ))}
          </div>
          <motion.div className="piece" style={{ display: 'flex', marginTop: 14 }} initial={false} animate={{ x: `calc(var(--t) * ${slide})` }} transition={{ type: 'spring', stiffness: 220, damping: 22 }}>
            {pattern.split('').map((c, j) => <span key={j} className={`tile ${j < keep ? 'kept' : ''}`}>{c}</span>)}
          </motion.div>
          <p className="row-label" style={{ margin: '42px 0 8px' }}>The table: letters kept after matching up to here</p>
          <div style={{ display: 'flex', alignItems: 'flex-end', height: 'calc(var(--t) * 2.2)' }}>
            {pi.map((v, j) => (
              <button type="button" key={j} onClick={() => setAt(j)} aria-label={`Table entry ${j}: ${v}`} style={{ width: 'var(--t)', padding: 0, border: 0, background: 'none', display: 'grid', justifyItems: 'center', gap: 4 }}>
                <motion.span initial={false} animate={{ height: 4 + v * 17 }} style={{ width: '70%', display: 'block', background: v ? 'var(--sky)' : 'var(--ink)', border: '2px solid var(--ink)', borderRadius: '6px 6px 0 0' }} />
                <b className="mono" style={{ fontSize: '1.15rem', background: j === q ? 'var(--sun)' : 'none', borderRadius: 6, padding: '0 9px' }}>{v}</b>
              </button>
            ))}
          </div>
        </div>
      )}
    </Beat>
  )
}

function Race() {
  const { data } = usePy<Exact>('exact', { text: EXAMPLES.worst[0], pattern: EXAMPLES.worst[1] })
  const w = worstCase
  const per = 100_000
  const extra = [Math.min(...naiveExtra), Math.max(...naiveExtra)]
  return (
    <Beat title="Does the guarantee matter?"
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
                <div style={{ display: 'flex', justifyContent: 'space-between' }}><span className="row-label">{who === 'naive' ? 'Naive' : 'KMP'}</span><span className="num">{data[who].comparisons} comparisons</span></div>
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
    <Beat title="Now break one letter"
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
  () => <Search key="n" who="naive" start="dna" />, PrefixTable, () => <Search key="k" who="kmp" start="worst" />, Race, BreakIt]
