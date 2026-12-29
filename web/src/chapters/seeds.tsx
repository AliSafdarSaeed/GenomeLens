import { motion } from 'motion/react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { banded, correctAt, repeats } from '../data/results'
import { py, usePy } from '../py/client'
import { Beat } from '../ui/Beat'
import { Btn, cleanDna, css, Flag, fmt, Icon, Legend, More, pct, range, Seg, Slider, Stat, Swatch, Term, Transport, useSteps, Waiting } from '../ui/kit'
import { Landscape } from '../ui/Landscape'
import { flip } from './exact'
import { PHIX, type SimRead } from './problem'

type SeedRun = {
  frames: { offset: number; seed: string; hits: number[]; voted: number[] }[]
  votes: [number, number][]
  final: { candidate: number | null; best_votes: number; start: number | null; positions: number[]; score: number }
}
type Table = { rows: (number | null)[][]; path: [number, number][]; score: number; cells: number; aligned_a: string; aligned_b: string
  fill?: { i: number; j: number; s: number; diag: number; up: number; left: number; value: number }[] }

function withTypos(home: string, n: number, seed: number) {
  let s = seed * 7919 + 13, out = home
  const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647
  for (const _ of range(4)) rnd()
  const spots = new Set<number>()
  while (spots.size < n) spots.add(Math.floor(rnd() * home.length))
  for (const i of spots) out = flip(out, i, home)
  return out
}

function CutSeeds() {
  const { data } = usePy<SimRead[]>('reads', { genome: 'phix174', n: 1, seed: 7 })
  const home = data?.[0].seq ?? '', start = data?.[0].start ?? 0
  const [edit, setEdit] = useState<string | null>(null)
  const [round, setRound] = useState(1)
  const read = edit ?? (home && withTypos(home, 1, 3))
  const { data: run } = usePy<SeedRun>('seeds', read ? { genome: 'phix174', read } : null)
  const good = (f: SeedRun['frames'][0]) => f.hits.includes(start + f.offset)
  const alive = run?.frames.filter(good).length ?? 0
  const typos = range(home.length).filter((i) => read[i] !== home[i]).length
  return (
    <Beat algo={['seed']} title="A typo ruins the read, not every part of it"
      text={<>
        <p>Cut the read into short pieces called <Term w="seed">seeds</Term>, 12 letters each. A typo spoils only the seed it lands in. The rest still match the genome exactly.</p>
        <p><strong>Press letters</strong> to add typos. How many does it take to spoil them all?</p>
      </>}
      controls={<div style={{ display: 'flex', gap: 10, flexWrap: 'wrap' }}>
        <Btn color="coral" onClick={() => { setRound(round + 1); setEdit(withTypos(home, 5, round)) }}><Icon name="shuffle" />5 random typos</Btn>
        <Btn onClick={() => setEdit(home)} disabled={!typos}><Icon name="redo" />Clear</Btn>
      </div>}
      takeaway={alive ? `${alive} of ${run?.frames.length ?? 8} seeds survive. One would be enough to find the read.` : 'Every seed is spoiled, so this read would be lost. It takes at least 8 badly placed typos.'}
      bar={<Legend items={[['mint', 'Seed found in the genome'], ['stone', 'Spoiled seed'], ['coral', 'Typo'], ['card', 'Left over (4 letters)']]} />}>
      {!run || !home ? <Waiting /> : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(270px, 1fr))', gap: '26px 22px', width: 'min(820px, 100%)' }}>
          {range(9).map((s) => {
            const f = run.frames[s], ok = f && good(f), len = f ? 12 : 4
            return (
              <motion.div key={s} animate={{ y: ok || !f ? 0 : 5 }} style={{ containerType: 'inline-size' }}>
                <div className={`strip ${f ? 'piece' : ''}`} style={{ ...css({ '--n': 12, '--t': 'calc(100cqw / 12)' }), width: 'max-content', boxShadow: ok ? '0 6px 0 var(--ink)' : 'none' }}>
                  {read.slice(s * 12, s * 12 + len).split('').map((c, k) => {
                    const i = s * 12 + k
                    return <button type="button" key={i} aria-label={`Letter ${i + 1}: ${c}`} className="tile" onClick={() => setEdit(flip(read, i, home))}
                      style={{ background: read[i] !== home[i] ? 'var(--coral)' : !f ? undefined : ok ? 'var(--mint)' : 'var(--stone)' }}>{c}</button>
                  })}
                </div>
              </motion.div>
            )
          })}
        </div>
      )}
    </Beat>
  )
}

function Votes() {
  const [k, setK] = useState(12)
  const { data: reads } = usePy<SimRead[]>('reads', { genome: 'phix174', n: 1, seed: 7 })
  const home = reads?.[0].seq
  const read = useMemo(() => home && withTypos(home, 3, 5), [home])
  const { data: run, stale } = usePy<SeedRun>('seeds', read ? { genome: 'phix174', read, k } : null)
  const s = useSteps(run?.frames.length ?? 1, `votes${k}`, 520)
  const f = run?.frames[s.t]
  const towers = useMemo(() => {
    const m = new Map<number, number>()
    run?.frames.slice(0, s.t + 1).forEach((x) => x.voted.forEach((v) => m.set(v, (m.get(v) ?? 0) + 1)))
    return [...m].sort((a, b) => a[0] - b[0])
  }, [run, s.t])
  const truth = reads?.[0].start ?? 0
  const W = 1000, H = 330, x = (p: number) => 20 + (Math.max(0, p) / PHIX.length) * (W - 40)
  const bh = Math.min(24, 250 / Math.max(8, run?.final.best_votes ?? 8))
  return (
    <Beat algo={['index', 'seed']} title="Let the seeds vote on a place"
      text={<>
        <p>A <Term w="hash index">hash index</Term> lists where every {k}-letter piece of the genome occurs, so each lookup is instant, however long the genome is.</p>
        <p>A hit says "then the read starts <em>here</em>". Each hit drops one block. True hits agree, so they stack.</p>
      </>}
      controls={<Slider label="Seed length" min={4} max={14} value={k} show={`${k} letters`} onChange={setK} color="mint" />}
      takeaway={k < 8 ? 'Short seeds match by luck all over the genome, so votes scatter and the work grows.' : k > 12 ? 'Longer seeds rarely match by luck, but there are fewer of them and each typo costs more.' : 'Twelve letters is a good balance: almost no lucky hits, and enough seeds to survive typos.'}
      say={f && <span>Seed <b className="mono">{f.seed}</b> {f.hits.length === 0 ? 'is not in the genome: it holds a typo. No vote.' : f.hits.length === 1 ? <>found at {fmt(f.hits[0])}. It sits {f.offset} letters into the read, so it votes for <b>{fmt(f.voted[0])}</b>.</> : <>found in <b>{f.hits.length} places</b>, so it casts {f.hits.length} votes.</>}</span>}
      bar={run && <Transport s={s} color="mint" noun="Seed" />}>
      {!run || !read ? <Waiting /> : <>
        <div className="strip" style={{ ...css({ '--n': read.length }), '--t': 'min(9.5px, calc((100cqw - 52px) / 100))', height: 24 } as React.CSSProperties}>
          {run.frames.map((fr, i) => (
            <span key={i} style={{ position: 'absolute', left: `calc(var(--t) * ${fr.offset})`, width: `calc(var(--t) * ${k})`, height: 24, border: '2px solid var(--ink)', borderRadius: 6, background: i > s.t ? 'var(--card)' : fr.hits.length ? 'var(--mint)' : 'var(--stone)', outline: i === s.t ? '3px solid var(--sun)' : 0, transition: 'background .2s' }} />
          ))}
        </div>
        <svg viewBox={`0 0 ${W} ${H}`} width="100%" style={{ maxWidth: 1000, opacity: stale ? 0.5 : 1 }} role="img" aria-label="Votes along the genome">
          {towers.map(([pos, v]) => range(v).map((b) => (
            <motion.g key={`${pos}-${b}`} initial={{ y: -120, opacity: 0 }} animate={{ y: 0, opacity: 1 }} transition={{ type: 'spring', stiffness: 260, damping: 20 }}>
              <rect x={x(pos) - (v > 1 ? 15 : 4)} y={282 - (b + 1) * bh} width={v > 1 ? 30 : 8} height={bh} rx={v > 1 ? 5 : 2} fill={v > 1 && pos === run.final.candidate ? 'var(--mint)' : 'var(--stone)'} stroke="#0b0c10" strokeWidth={v > 1 ? 2.2 : 1.2} />
            </motion.g>
          )))}
          <rect x="20" y="284" width={W - 40} height="14" rx="6" fill="var(--card)" stroke="#0b0c10" strokeWidth="2" />
          <rect x={x(truth) - 5} y="280" width="10" height="22" rx="4" fill="var(--sun)" stroke="#0b0c10" strokeWidth="2" />
          <text x="20" y="322" className="axis" style={{ fontSize: 15 }}>0</text><text x={W - 20} y="322" textAnchor="end" className="axis" style={{ fontSize: 15 }}>{fmt(PHIX.length)}</text>
          <text x={x(truth)} y="322" textAnchor="middle" className="vlabel" style={{ fontSize: 15 }}>true start {fmt(truth)}</text>
        </svg>
        {s.t === run.frames.length - 1 && (run.final.candidate === truth
          ? <Flag c="mint">{run.final.best_votes} votes for {fmt(run.final.candidate)}: correct, despite 3 typos</Flag>
          : <Flag c="coral">Votes picked {run.final.candidate === null ? 'nothing' : fmt(run.final.candidate)}, not the true start</Flag>)}
      </>}
    </Beat>
  )
}

function FillTable() {
  const [a, setA] = useState('GATCACA')
  const [b, setB] = useState('GATTACA')
  const run = usePy<Table>('align', a && b ? { a, b, steps: true } : null)
  const data = run.stale ? null : run.data
  const cells = data?.cells ?? 0
  const s = useSteps(cells + (data?.path.length ?? 0) || 1, a + b, 260)
  const f = data?.fill?.[s.t]
  const back = data ? [...data.path].reverse().slice(0, Math.max(0, s.t - cells + 1)) : []
  const onBack = new Set(back.map(([i, j]) => `${i},${j}`))
  const done = s.t >= cells
  const pick = f && (f.value === 0 ? 'zero' : f.value === f.diag ? 'diag' : f.value === f.up ? 'up' : 'left')
  const sz = `max(20px, min(50px, calc((100cqw - 260px) / ${b.length + 2}), calc((100cqh - 56px) / ${a.length + 2})))`
  const cell = { width: sz, height: sz, display: 'grid', placeItems: 'center', fontFamily: 'var(--mono)', fontWeight: 650 } as const
  return (
    <Beat algo={['sw']} title="Then check how well it fits"
      text={<>
        <p>The votes say where to look. <Term w="Smith-Waterman">Smith-Waterman</Term> now lines the read up with that spot, allowing typos and gaps.</p>
        <p>Each cell asks: what is the best score of an alignment ending here? It needs only three neighbours that are already filled. That is <Term w="dynamic programming">dynamic programming</Term>.</p>
      </>}
      controls={<>
        <label className="field"><span>Read (down the side)</span><input className="text-in" value={a} spellCheck={false} onChange={(e) => setA(cleanDna(e.target.value, 9))} /></label>
        <label className="field"><span>Genome (along the top)</span><input className="text-in" value={b} spellCheck={false} onChange={(e) => setB(cleanDna(e.target.value, 11))} /></label>
      </>}
      takeaway="Match +2, mismatch -1, gap -1, never below 0. Start at the best cell and walk back to read off the alignment."
      say={done ? <span><b>Walk back</b> from the highest score. A diagonal step pairs two letters; a straight step leaves a gap.</span>
        : f && <span><b>{a[f.i - 1]} and {b[f.j - 1]} {f.s > 0 ? 'match' : 'differ'}.</b> Best of diagonal <b>{f.diag}</b>, from above <b>{f.up}</b>, from the left <b>{f.left}</b>, or 0. Write <b>{f.value}</b>.</span>}
      bar={data && <Transport s={s} color="mint" noun={done ? 'Walking back, step' : 'Cell'} />}>
      {!data ? (a && b ? <Waiting /> : <p>Type some letters to line up.</p>) : <div style={{ display: 'flex', flexWrap: 'wrap', gap: 26, alignItems: 'center', justifyContent: 'center' }}>
        <div role="table" aria-label="Alignment table" style={{ display: 'grid', gridTemplateColumns: `repeat(${b.length + 2}, ${sz})`, background: 'var(--card)', border: '2px solid var(--ink)', borderRadius: 12, overflow: 'hidden' }}>
          <span style={cell} /><span style={cell} />
          {b.split('').map((c, j) => <span key={j} style={{ ...cell, background: f?.j === j + 1 ? 'var(--sun)' : 'var(--paper)', borderLeft: '1px solid var(--rule)' }}>{c}</span>)}
          {range(a.length + 1).map((i) => [
            <span key={`h${i}`} style={{ ...cell, background: i && f?.i === i ? 'var(--sun)' : 'var(--paper)', borderTop: '1px solid var(--rule)' }}>{i ? a[i - 1] : ''}</span>,
            ...range(b.length + 1).map((j) => {
              const idx = (i - 1) * b.length + (j - 1)
              const v = i === 0 || j === 0 ? 0 : data.rows[i - 1][j - 1]
              const shown = i === 0 || j === 0 || idx <= s.t
              const now = !!f && f.i === i && f.j === j
              const from = f && ((pick === 'diag' && i === f.i - 1 && j === f.j - 1) || (pick === 'up' && i === f.i - 1 && j === f.j) || (pick === 'left' && i === f.i && j === f.j - 1))
              const tint = v && shown ? `color-mix(in srgb, var(--mint) ${Math.min(90, 14 + (v / data.score) * 76)}%, var(--card))` : 'var(--card)'
              return <span key={`${i}-${j}`} style={{ ...cell, borderTop: '1px solid var(--rule)', borderLeft: '1px solid var(--rule)', color: i && j ? 'var(--ink)' : 'var(--ink-3)',
                background: onBack.has(`${i},${j}`) || now ? 'var(--sun)' : from ? 'var(--lilac)' : tint, boxShadow: now || onBack.has(`${i},${j}`) ? 'inset 0 0 0 2px var(--ink)' : from ? 'inset 0 0 0 2px var(--grape)' : 'none' }}>{shown ? v : ''}</span>
            })])}
        </div>
        {s.t === s.n - 1 ? (
          <div className="panel mono" style={{ fontSize: '1.15rem', fontWeight: 650, whiteSpace: 'pre', lineHeight: 1.35 }}>
            {data.aligned_a}{'\n'}{data.aligned_a.split('').map((c, i) => (c === data.aligned_b[i] ? '|' : ' ')).join('')}{'\n'}{data.aligned_b}
          </div>
        ) : <div style={{ width: 180 }}><Legend items={[['sun', 'This cell'], ['lilac', 'Where its score came from']]} /></div>}
      </div>}
    </Beat>
  )
}

function Ridge() {
  const [narrow, setNarrow] = useState(false)
  const { data: reads } = usePy<SimRead[]>('reads', { genome: 'phix174', n: 1, seed: 7 })
  const read = useMemo(() => reads && withTypos(reads[0].seq, 5, 2), [reads])
  const full = usePy<Table>('align_window', read ? { genome: 'phix174', read, banded: false } : null).data
  const band = usePy<Table>('align_window', read ? { genome: 'phix174', read, banded: true } : null).data
  const table = narrow ? band : full
  const [reveal, setReveal] = useState(0)
  const [round, setRound] = useState(0)
  useEffect(() => {
    if (!table) return
    let id = 0
    const t0 = performance.now()
    const tick = () => { const row = Math.min(table.rows.length, Math.ceil(((performance.now() - t0) / 1600) * table.rows.length)); setReveal(row); if (row < table.rows.length) id = requestAnimationFrame(tick) }
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) setReveal(table.rows.length)
    else id = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(id)
  }, [table, round])
  return (
    <Beat algo={['sw', 'banded']} title="The answer is a ridge"
      text={<>
        <p>This is the same table for a whole 100-letter read with 5 typos, drawn as land. Height is the score.</p>
        <p>The right alignment runs along the ridge. The slopes only lead away from it, so why fill them in? Keep just a <Term w="band">band</Term> around the ridge.</p>
      </>}
      controls={<>
        <Seg label="Cells to fill" value={narrow ? 'band' : 'all'} onChange={(v) => setNarrow(v === 'band')} options={[['all', 'Whole table'], ['band', 'Only the band']]} />
        <Btn size="small" onClick={() => setRound(round + 1)}><Icon name="redo" />Fill it again</Btn>
      </>}
      takeaway={`Over ${banded.conditions} benchmark conditions the band did ${fmt(banded.ratio, 1)} times less work and ran ${fmt(banded.speedMin, 1)} to ${fmt(banded.speedMax, 1)} times faster${banded.same ? ', with the same share of reads placed correctly every time' : ''}.`}
      bar={table && <div className="stats"><Stat value={fmt(table.cells)} label="cells filled" c={narrow ? 'teal' : 'mint'} /><Stat value={table.score} label="best score" /><Stat value={`${fmt((100 * table.cells) / (full?.cells ?? 1))}%`} label="of the full table" /></div>}>
      {!table ? <Waiting /> : <>
        <Landscape table={table.rows} path={table.path} reveal={reveal} label={`Alignment scores as a landscape, best score ${table.score}`} />
        <Legend items={[['mint', 'Score (darker is higher)'], ['sun', 'The alignment'], ['paper-2', 'Never filled']]} />
      </>}
    </Beat>
  )
}

function Repeats() {
  const [copies, setCopies] = useState(2)
  const { data } = usePy<{ length: number; piece: number; copies: number[]; votes: [number, number][]; positions: number[]; score: number }>('repeat_demo', { copies })
  const W = 1000, x = (p: number) => 20 + (p / (data?.length ?? 1)) * (W - 40)
  const best = Math.max(0, ...(data?.votes.map(([, v]) => v) ?? []))
  return (
    <Beat algo={['seed']} title="Sometimes there is no right answer"
      text={<>
        <p>Genomes repeat themselves. If a read comes from a <Term w="repeat">repeated</Term> stretch, it fits every copy equally well.</p>
        <p>Guessing would look confident and often be wrong. So we report the tie and call the read <strong>ambiguous</strong>.</p>
      </>}
      controls={<Slider label="Copies of the yellow piece" min={1} max={4} value={copies} onChange={setCopies} />}
      takeaway={`In E. coli, ${repeats.ambiguous} of ${fmt(repeats.sample)} error-free reads were ambiguous. For ${repeats.matchCopies === repeats.ambiguous ? 'every one' : repeats.matchCopies} of them the tied places were exactly the genome's own copies.`}>
      {!data ? <Waiting /> : <>
        <svg viewBox={`0 0 ${W} 330`} width="100%" style={{ maxWidth: 1000 }} role="img" aria-label={`The read fits ${data.positions.length} places`}>
          {data.votes.filter(([, v]) => v === best).map(([p, v]) => (
            <g key={`${copies}-${p}`}>
              {range(v).map((b) => <motion.rect key={b} initial={{ y: 40, opacity: 0 }} animate={{ y: 236 - (b + 1) * 19, opacity: 1 }} transition={{ delay: b * 0.05, type: 'spring', stiffness: 260, damping: 22 }}
                x={x(p)} width={x(100) - x(0)} height="19" rx="5" fill={data.positions.length > 1 ? 'var(--sun)' : 'var(--mint)'} stroke="#0b0c10" strokeWidth="2.2" />)}
              <text x={x(p + 50)} y={236 - v * 19 - 14} textAnchor="middle" className="vlabel" fontSize="15" style={{ fontSize: 15 }}>{v} votes</text>
            </g>
          ))}
          <rect x="20" y="240" width={W - 40} height="30" rx="8" fill="var(--card)" stroke="#0b0c10" strokeWidth="2.5" />
          {data.copies.map((p) => <rect key={p} x={x(p)} y="240" width={x(data.piece) - x(0)} height="30" fill="var(--sun)" stroke="#0b0c10" strokeWidth="2.5" />)}
          <text x="20" y="296" className="axis" style={{ fontSize: 14 }}>A small genome with the same piece planted {data.copies.length === 1 ? 'once' : `${data.copies.length} times`}</text>
        </svg>
        {data.positions.length > 1 ? <Flag c="sun">Ambiguous: fits {data.positions.length} places equally well</Flag> : <Flag c="mint">One best place: {fmt(data.positions[0])}</Flag>}
      </>}
    </Beat>
  )
}

type Lane = { outcomes: [string, number | null][]; ops: number; seconds: number }
const LANES = [['naive', 'Naive', 'stone'], ['kmp', 'KMP', 'sky'], ['seed', 'Seed and extend', 'mint'], ['banded', 'Seed and extend, banded', 'teal']] as const
const OUTCOME_COLOR: Record<string, string> = { correct: 'mint', ambiguous: 'sun', wrong: 'coral', unmapped: 'stone' }

function MappingLab() {
  const [genome, setGenome] = useState('phix174')
  const [n, setN] = useState(100)
  const [sub, setSub] = useState(2)
  const [indel, setIndel] = useState(0)
  const [lanes, setLanes] = useState<Record<string, Lane>>({})
  const [busy, setBusy] = useState(false)
  const [length, setLength] = useState(PHIX.length)
  const token = useRef(0)
  const at5 = correctAt('seed_extend', 0.05)
  useEffect(() => {
    const mine = ++token.current
    const id = setTimeout(async () => {
      setBusy(true)
      const reads = await py<SimRead[]>('reads', { genome, n, sub: sub / 100, indel: indel / 100 })
      if (token.current !== mine) return
      setLength(genome === 'phix174' ? 5386 : 29903)
      setLanes({})
      const got: Record<string, Lane> = Object.fromEntries(LANES.map(([m]) => [m, { outcomes: [], ops: 0, seconds: 0 }]))
      for (let i = 0; i < n; i += 10) {
        for (const [m] of LANES) {
          const r = await py<{ results: [string, number | null][]; ops: number; seconds: number }>('map_reads', { genome, batch: reads.slice(i, i + 10), method: m })
          if (token.current !== mine) return
          const old = got[m]
          got[m] = { outcomes: [...old.outcomes, ...r.results], ops: old.ops + r.ops, seconds: old.seconds + r.seconds }
        }
        setLanes({ ...got })
      }
      setBusy(false)
    }, 250)
    return () => { clearTimeout(id); token.current++ }
  }, [genome, n, sub, indel])
  return (
    <Beat algo={['naive', 'kmp', 'seed', 'banded']} title="All methods, same reads"
      text={<p>Run live on a real genome. Coloured marks are placed reads; grey blocks are reads the method could not find.</p>}
      controls={<>
        <Seg label="Genome" value={genome} onChange={setGenome} options={[['phix174', 'phiX174'], ['sarscov2', 'SARS-CoV-2']]} />

        <Slider label="Typos" min={0} max={5} step={0.5} value={sub} show={`${sub}%`} onChange={setSub} color="coral" />
        <More>
          <Slider label="Reads" min={20} max={200} step={20} value={n} onChange={setN} />
          <Slider label="Extra or missing letters" min={0} max={2} step={0.5} value={indel} show={`${indel}%`} onChange={setIndel} color="coral" />
        </More>
      </>}
      takeaway={`At 5% typos, seed and extend placed at least ${pct(Math.min(...Object.values(at5)), 1)} of reads correctly on every genome, E. coli included.`}
      bar={<><Legend items={[['mint', 'Correct'], ['sun', 'Ambiguous'], ['coral', 'Wrong'], ['stone', 'Not found']]} /><span className="muted" style={{ marginLeft: 'auto' }} role="status">{busy ? 'Mapping...' : 'Done'}</span></>}>
      {!Object.keys(lanes).length ? <Waiting /> : (
        <div style={{ display: 'grid', gap: 'min(30px, 3.6cqh)', width: '100%', maxWidth: 1040 }}>
          {LANES.map(([m, name, c]) => {
            const l = lanes[m], done = l.outcomes.length || 1
            const ok = l.outcomes.filter(([o]) => o === 'correct').length, lost = l.outcomes.filter(([o]) => o === 'unmapped').length
            return (
              <div key={m} style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) 116px', gap: '6px 18px', alignItems: 'end' }}>
                <div style={{ display: 'flex', alignItems: 'baseline', gap: 14, flexWrap: 'wrap' }}>
                  <span className="row-label" style={{ display: 'inline-flex', gap: 8, alignItems: 'center', fontSize: '1.05rem' }}><Swatch c={c} />{name}</span>
                  <b style={{ font: '700 1.45rem/1 var(--display)' }} className="num">{pct(ok / done)}</b><span className="muted" style={{ marginLeft: -6 }}>correct</span>
                  <span className="num muted" style={{ marginLeft: 'auto' }}>{fmt(l.ops / done)} operations per read, {fmt(l.seconds * 1000)} ms</span>
                </div>
                <span className="muted num" style={{ whiteSpace: 'nowrap' }}>{lost ? `${lost} not found` : ''}</span>
                <svg viewBox="0 0 1000 46" preserveAspectRatio="none" style={{ width: '100%', height: 'clamp(34px, 7.4cqh, 50px)', overflow: 'visible' }} role="img" aria-label={`${name}: ${ok} of ${l.outcomes.length} correct`}>
                  <rect x="1" y="33" width="998" height="11" rx="3" fill="var(--card)" stroke="#0b0c10" strokeWidth="2" vectorEffect="non-scaling-stroke" />
                  {l.outcomes.map(([o, p], i) => p !== null && (
                    <motion.rect key={i} initial={{ y: -40, opacity: 0 }} animate={{ y: 6, opacity: 1 }} transition={{ duration: 0.35, delay: (i % 10) * 0.02 }}
                      x={(p / length) * 990 + 2} width="6" height="28" fill={`var(--${OUTCOME_COLOR[o]})`} stroke="#0b0c10" strokeWidth="1.2" className="mark" vectorEffect="non-scaling-stroke" />))}
                </svg>
                <div style={{ display: 'flex', flexWrap: 'wrap-reverse', gap: 1, alignContent: 'flex-start', height: 'clamp(34px, 7.4cqh, 50px)' }} aria-hidden="true">
                  {range(Math.ceil(lost / (n > 100 ? 2 : 1))).map((i) => <i key={i} style={{ width: 5.8, height: 5.8, background: 'var(--stone)', border: '1px solid var(--ink)', borderRadius: 2 }} />)}
                </div>
              </div>
            )
          })}
        </div>
      )}
    </Beat>
  )
}

export const seedsBeats = [CutSeeds, Votes, FillTable, Ridge, Repeats, MappingLab]
