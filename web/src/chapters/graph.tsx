import { motion } from 'motion/react'
import { useMemo, useState } from 'react'
import { minCount } from '../data/results'
import { toyReads } from '../data/toys'
import { usePy } from '../py/client'
import { Beat } from '../ui/Beat'
import { css, Flag, fmt, Legend, More, range, Seg, Slider, Stat, Swatch, Term, Transport, useSteps, Waiting } from '../ui/kit'
import { PHIX } from './problem'

type Graph = {
  frames: { read: number; offset: number; kmer: string; count: number; new: boolean }[]
  counts: Record<string, number>; kept: string[]; dropped: string[]; start: string | null; path: string[]; spelled: string | null
  walk: { action: string; u: string; v: string | null; used: number; stack: string[]; path: string[] }[]; contigs: string[]
}
const K = 4
const PLAIN = 'ATGGCGTGCAATTCCGATCAG'
const REPEAT = 'CTTGACGATTACGATCCGTA'
const TANDEM = 'GTCCATGAGCTAGCTAGCATTGCA'
const VW = 1000, VH = 440

/** Genome nodes sit on a loop in genome order, so a clean genome reads clockwise. Typo nodes sit outside it. */
function layout(genome: string, kmers: string[]) {
  const at = new Map<string, [number, number]>()
  const order = [...new Set(range(genome.length - K + 2).map((i) => genome.slice(i, i + K - 1)))]
  // equal steps along the curve, not equal angles, so nodes on the short sides don't crowd
  const curve = range(721).map((i): [number, number] => {
    const a = Math.PI * 0.6 + (i / 720) * Math.PI * 1.8, sq = (v: number) => Math.sign(v) * Math.abs(v) ** 0.72
    return [sq(Math.cos(a)) * 445, sq(Math.sin(a)) * 190]
  })
  const run = [0]
  for (let i = 1; i < curve.length; i++) run.push(run[i - 1] + Math.hypot(curve[i][0] - curve[i - 1][0], curve[i][1] - curve[i - 1][1]))
  const spot = (t: number, r: number): [number, number] => {
    const goal = Math.min(1, Math.max(0, t)) * run[720], [x, y] = curve[run.findIndex((d) => d >= goal - 1e-6)]
    return [VW / 2 + x * r, VH / 2 + y * r]
  }
  order.forEach((n, i) => at.set(n, spot(i / (order.length - 1), 1)))
  const strange: string[] = []
  for (const km of kmers) for (const n of [km.slice(0, -1), km.slice(1)]) if (!at.has(n) && !strange.includes(n)) strange.push(n)
  // put typo nodes inside the loop, next to where the detour leaves
  const door = kmers.find((km) => at.has(km.slice(0, -1)) && strange.includes(km.slice(1)))
  const from = door ? order.indexOf(door.slice(0, -1)) : 0
  strange.forEach((n, i) => at.set(n, spot((from + 0.6 + i * 2.1) / (order.length - 1), 0.56)))
  return at
}

function GraphView({ genome, edges, all, now, faint, walked, token, counts }: {
  genome: string; edges: string[]; all: string[]; now?: string; faint?: Set<string>; walked?: Map<string, number>; token?: string; counts?: Record<string, number>
}) {
  const at = useMemo(() => layout(genome, all), [genome, all])
  const nodes = [...new Set(edges.flatMap((e) => [e.slice(0, -1), e.slice(1)]))]
  const both = new Set(edges)
  const tok = token ? at.get(token) : null
  return (
    <svg viewBox={`0 0 ${VW} ${VH}`} width="100%" style={{ maxWidth: 1060, maxHeight: '100%', flex: '0 1 auto', minHeight: 0, overflow: 'visible' }} role="img" aria-label={`Graph with ${nodes.length} nodes and ${edges.length} arrows`}>
      <defs>
        {[['a', '#0b0c10'], ['b', '#a678f7'], ['c', '#ff6b5b']].map(([id, c]) => (
          <marker key={id} id={`tip-${id}`} viewBox="0 0 10 10" refX="8" refY="5" markerUnits="userSpaceOnUse" markerWidth="17" markerHeight="17" orient="auto-start-reverse"><path d="M0 0 10 5 0 10z" fill={c} /></marker>))}
      </defs>
      {edges.map((e) => {
        const u = e.slice(0, -1), v = e.slice(1), [x1, y1] = at.get(u)!, [x2, y2] = at.get(v)!
        const isNow = e === now, isFaint = faint?.has(e), done = walked?.has(e)
        const color = isFaint ? '#ff6b5b' : done || isNow ? '#a678f7' : '#0b0c10', tip = isFaint ? 'c' : done || isNow ? 'b' : 'a'
        if (u === v) return <path key={e} d={`M${x1 - 14} ${y1 - 18}c-24-46 52-46 28 0`} fill="none" stroke={color} strokeWidth="4" markerEnd={`url(#tip-${tip})`} />
        const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy), ux = dx / len, uy = dy / len
        const bend = both.has(v + u.slice(-1)) && v.slice(1) === u.slice(0, -1) ? 34 : len > 190 ? 30 : 0
        const pad = (a: number, b: number) => Math.min(31 / Math.max(0.01, Math.abs(a)), 22 / Math.max(0.01, Math.abs(b)))
        const g = Math.min(pad(ux, uy), len / 2 - 4)
        const mx = (x1 + x2) / 2 - uy * bend, my = (y1 + y2) / 2 + ux * bend
        return (
          <motion.path key={e} initial={{ pathLength: 0, opacity: 0 }} animate={{ pathLength: 1, opacity: 1 }} transition={{ duration: 0.25 }}
            d={`M${x1 + ux * g} ${y1 + uy * g}Q${mx} ${my} ${x2 - ux * (g + 4)} ${y2 - uy * (g + 4)}`} fill="none" stroke={color}
            strokeWidth={isNow ? 7 : counts ? Math.min(9, 1 + (counts[e] ?? 1) * 1.5) : done ? 6 : 3.5} strokeDasharray={isFaint ? '7 7' : undefined} markerEnd={`url(#tip-${tip})`} />
        )
      })}
      {nodes.map((n) => {
        const [x, y] = at.get(n)!
        const lit = now && (now.slice(0, -1) === n || now.slice(1) === n)
        const odd = faint && [...faint].some((e) => e.slice(1) === n || e.slice(0, -1) === n) && !genome.includes(n)
        return (
          <motion.g key={n} initial={{ opacity: 0, scale: 0.4 }} animate={{ opacity: 1, scale: 1 }} style={{ transformOrigin: `${x}px ${y}px` }}>
            <rect x={x - 29} y={y - 17} width="58" height="34" rx="10" fill={odd ? '#ff6b5b' : lit || token === n ? '#ffd52e' : '#fffdf8'} stroke="#0b0c10" strokeWidth="2.5" />
            <text x={x} y={y + 6} textAnchor="middle" fontFamily="var(--mono)" fontWeight="700" fontSize="17">{n}</text>
          </motion.g>
        )
      })}
      {tok && (
        <motion.g initial={false} animate={{ x: tok[0], y: tok[1] - 32 }} transition={{ type: 'spring', stiffness: 210, damping: 22 }}>
          <circle cy="5" r="12" fill="#0b0c10" /><circle r="12" fill="#a678f7" stroke="#0b0c10" strokeWidth="2.5" />
        </motion.g>
      )}
    </svg>
  )
}

function useGraph(genome: string, typo?: [number, number], min = 1) {
  const { reads, bad } = useMemo(() => toyReads(genome, 8, typo), [genome, typo?.[0], typo?.[1]])
  const q = usePy<Graph>('debruijn', { reads, k: K, min_count: min })
  const g = q.stale ? null : q.data
  const all = useMemo(() => (g ? Object.keys(g.counts) : []), [g])
  return { g, all, reads, bad }
}

function BuildGraph() {
  const { g, all, reads } = useGraph(PLAIN)
  const s = useSteps(g?.frames.length ?? 1, 'build', 300)
  const f = g?.frames[s.t]
  const edges = useMemo(() => [...new Set(g?.frames.slice(0, s.t + 1).map((x) => x.kmer))], [g, s.t])
  const rest = f ? all.length - edges.length : 0
  return (
    <Beat algo={['debruijn']} title="Another idea: turn scraps into arrows"
      text={<>
        <p>Comparing every pair of scraps is slow. Instead, chop each scrap into 4-letter words (<Term w="k-mer">k-mers</Term>).</p>
        <p>Each word is an arrow from its first three letters to its last three. Overlapping scraps share words, so <strong>they join up by themselves</strong>.</p>
      </>}
      takeaway={rest ? 'A word seen before adds nothing new. The graph stops growing long before the scraps run out.' : <>Nobody compared two scraps, yet the genome is drawn as one path. This is a <Term w="de Bruijn graph">de Bruijn graph</Term>.</>}
      say={f && <span>Word <b className="mono">{f.kmer}</b>: arrow from <b className="mono">{f.kmer.slice(0, -1)}</b> to <b className="mono">{f.kmer.slice(1)}</b>. {f.new ? 'New arrow.' : `Already there, now seen ${f.count} times.`}</span>}
      bar={g && <Transport s={s} color="grape" noun="Word" />}>
      {!g || !f ? <Waiting /> : <>
        <div className="strip piece" style={{ ...css({ '--n': 8, '--max': '32px' }), flex: 'none' }}>
          {reads[f.read].split('').map((c, i) => <span key={i} className={`tile ${i >= f.offset && i < f.offset + K ? 'now' : ''}`}>{c}</span>)}
        </div>
        <GraphView genome={PLAIN} all={all} edges={edges} now={f.kmer} />
      </>}
    </Beat>
  )
}

function WalkGraph() {
  const [which, setWhich] = useState('plain')
  const genome = which === 'plain' ? PLAIN : which === 'repeat' ? REPEAT : TANDEM
  const { g, all } = useGraph(genome)
  const walkable = !!g?.walk.length
  const s = useSteps(g ? g.walk.length + 1 : 1, which, 380)
  const f = g?.walk[s.t - 1]
  const token = !g || !walkable ? undefined : !f ? g.start! : f.v ?? f.u
  const walked = useMemo(() => {
    const m = new Map<string, number>()
    g?.walk.slice(0, s.t).forEach((x) => x.v && m.set(x.u + x.v.slice(-1), 1))
    return m
  }, [g, s.t])
  const trail = f ? f.stack : token ? [token] : []
  const spelled = f && f.action === 'back' ? g!.spelled!.slice(-(f.path.length)) : trail.length ? trail[0] + trail.slice(1).map((n) => n.slice(-1)).join('') : ''
  const last = walkable && s.t === g!.walk.length
  return (
    <Beat algo={['debruijn', 'hierholzer']} title="Walk every arrow once"
      text={<>
        <p>Follow the arrows, using each exactly once, and write down one new letter per step. The letters spell the genome.</p>
        <p>That walk is an <Term w="Eulerian path">Eulerian path</Term>, and <Term w="Hierholzer's algorithm">Hierholzer's algorithm</Term> finds it in linear time: walk until stuck, then back up.</p>
      </>}
      controls={<Seg label="Genome" value={which} onChange={setWhich} options={[['plain', 'No repeats'], ['repeat', 'ACGAT twice'], ['loop', 'GCTA loop']]} />}
      takeaway={which === 'plain' ? 'Finding a shortest superstring is NP-hard. Finding this walk is easy. Same goal, kinder question.'
        : which === 'repeat' ? 'Where the repeat ends the path forks, and three-letter nodes cannot say which way to go first. So we report each unbranched stretch on its own.'
          : 'The walk is valid but too short. Each word is one arrow no matter how often it occurred, so the graph forgot how many times to go round.'}
      say={!g ? 'Getting ready.' : !walkable ? <span><b>No such walk exists.</b> Some nodes have two ways out. The answer is {g.contigs.length} separate pieces.</span>
        : !f ? <span>Start at <b className="mono">{g.start}</b>, the node with one more arrow out than in.</span>
          : f.action === 'walk' ? <span>Take the arrow to <b className="mono">{f.v}</b>. Write down <b>{f.v!.slice(-1)}</b>. {f.used} of {g.kept.length} arrows used.</span>
            : <span>No unused arrow leaves <b className="mono">{f.u}</b>. Back up and add it to the finished path.</span>}
      bar={g && (walkable ? <Transport s={s} color="grape" /> : <div className="stats"><Stat value={g.contigs.length} label="pieces" /><Stat value={Math.max(...g.contigs.map((c) => c.length))} label="letters in the longest" /></div>)}>
      {!g ? <Waiting /> : <>
        <GraphView genome={genome} all={all} edges={g.kept} walked={walked} token={token} now={f?.v ? f.u + f.v.slice(-1) : undefined} />
        {walkable ? (
          <div className="strip" style={{ ...css({ '--n': 24, '--max': '30px' }), flex: 'none', minHeight: 36 }}>
            {(last ? g.spelled! : spelled).split('').map((c, i) => <span key={i} className={`tile ${last ? (g.spelled === genome ? 'ok' : 'bad') : 'hot'}`}>{c}</span>)}
          </div>
        ) : (
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, justifyContent: 'center' }}>
            {g.contigs.map((c, i) => <span key={i} className="piece mono" style={{ padding: '4px 10px', border: '2px solid var(--ink)', background: 'var(--card)', fontWeight: 650 }}>{c}</span>)}
          </div>
        )}
        {last && (g.spelled === genome ? <Flag c="mint">Rebuilt exactly: {genome.length} letters</Flag> : <Flag c="coral">{g.spelled!.length} letters, but the genome has {genome.length}</Flag>)}
      </>}
    </Beat>
  )
}

const TYPO: [number, number] = [6, 4]
function Bubble() {
  const [min, setMin] = useState(1)
  const { g, all, reads, bad } = useGraph(PLAIN, TYPO, min)
  const dropped = useMemo(() => new Set(g?.dropped), [g])
  const odd = useMemo(() => new Set(all.filter((k) => !PLAIN.includes(k))), [all])
  const shown = min === 1 ? all : g?.kept ?? []
  return (
    <Beat algo={['debruijn']} title="A typo makes a detour"
      text={<>
        <p>One scrap below has one wrong letter. Every word that covers it is wrong too, so the graph grows a false side road.</p>
        <p>But a typo is rare. Its words appear <strong>once</strong>, while true words appear in many scraps. So drop words seen too few times.</p>
      </>}
      controls={<Seg label="Keep words seen at least" value={min} onChange={setMin} options={[[1, 'Once'], [2, 'Twice'], [3, '3 times']]} />}
      takeaway={min === 1 ? 'Thickness shows how often each word was seen. The false road is thin.' : min === 2 ? 'The detour is gone. The price: the genome\'s two ends, also seen only once, are trimmed.' : 'Stricter filtering trims more of the true ends. The right limit depends on coverage.'}
      bar={g && <div className="stats"><Stat value={g.contigs.length} label={g.contigs.length === 1 ? 'piece' : 'pieces'} c={g.contigs.length === 1 ? 'mint' : 'coral'} /><Stat value={dropped.size} label="words dropped" /><Stat value={Math.max(...g.contigs.map((c) => c.length))} label={`letters in the longest (genome: ${PLAIN.length})`} /></div>}>
      {!g ? <Waiting /> : <>
        <div className="strip piece" style={{ ...css({ '--n': 8, '--max': '32px' }), flex: 'none' }}>
          {reads[bad].split('').map((c, i) => <span key={i} className={`tile ${i === TYPO[1] ? 'bad' : ''}`}>{c}</span>)}
        </div>
        <GraphView key={min} genome={PLAIN} all={all} edges={shown} faint={min === 1 ? odd : undefined} counts={g.counts} />
      </>}
    </Beat>
  )
}

type Built = { n_reads: number; seconds: number; eulerian: boolean | null; n_contigs: number; n50: number; longest: number; fraction: number; pieces: [number | null, number][] }

function Lanes({ run, length, color }: { run: Built; length: number; color: string }) {
  const lanes: number[] = []
  const pad = length * 0.002
  const bars = run.pieces.slice(0, 260).filter(([p]) => p !== null).map(([p, len]) => {
    let lane = lanes.findIndex((end) => end + pad < p!)
    if (lane < 0) lane = lanes.push(0) - 1
    lanes[lane] = p! + len
    return { p: p!, len, lane }
  }).filter((b) => b.lane < 9)
  const H = 118, h = Math.min(24, (H - 4) / Math.max(1, Math.min(9, lanes.length)))
  return (
    <svg viewBox={`0 0 1000 ${H}`} preserveAspectRatio="none" style={{ width: '100%', height: 'clamp(80px, 17cqh, 124px)', overflow: 'visible' }} role="img" aria-label={`${run.n_contigs} pieces along the genome`}>
      {bars.map((b, i) => (
        <motion.rect key={i} initial={{ opacity: 0, y: -30 }} animate={{ opacity: 1, y: 2 + b.lane * h }} transition={{ delay: Math.min(0.6, i * 0.006) }}
          x={(b.p / length) * 998 + 1} width={Math.max(1.5, (b.len / length) * 998)} height={Math.max(3, h - 4)} rx="2" fill={`var(--${color})`} stroke="#0b0c10" strokeWidth={h > 14 ? 2 : 1} vectorEffect="non-scaling-stroke" />))}
    </svg>
  )
}

function AssemblyLab() {
  const [genome, setGenome] = useState('phix174')
  const [coverage, setCoverage] = useState(30)
  const [sub, setSub] = useState(1)
  const [min, setMin] = useState(2)
  const [k, setK] = useState(31)
  const base = { genome, coverage, sub: sub / 100 }
  const greedy = usePy<Built>('assemble', { ...base, method: 'greedy' })
  const graph = usePy<Built>('assemble', { ...base, method: 'debruijn', k, min_count: min })
  const length = genome === 'phix174' ? PHIX.length : 29903
  const gain = minCount.map((m) => m.gain)
  return (
    <Beat algo={['greedy', 'debruijn']} title="Now a real genome"
      text={<p>Both assemblers, real virus, 100-letter reads. One long bar would be perfect.</p>}
      controls={<>
        <Seg label="Genome" value={genome} onChange={setGenome} options={[['phix174', 'phiX174'], ['sarscov2', 'SARS-CoV-2']]} />

        <Slider label="Typos" min={0} max={2} step={0.5} value={sub} show={`${sub}%`} onChange={setSub} color="coral" />
        <Seg label="Graph: keep words seen at least" value={min} onChange={setMin} options={[[2, 'Twice'], [3, '3 times']]} />
        <More>
          <Seg label="Coverage (reads per letter)" value={coverage} onChange={setCoverage} options={[[10, '10x'], [20, '20x'], [30, '30x']]} />
          <Seg label="Graph: word length" value={k} onChange={setK} options={[[21, '21'], [31, '31'], [41, '41']]} />
        </More>
      </>}
      takeaway={`At 30x and 1% typos, switch from twice to 3 times. In our benchmark, pieces got ${fmt(Math.min(...gain))} to ${fmt(Math.max(...gain))} times longer.`}
      bar={<p>Half of all rebuilt letters sit in pieces at least as long as the <Term w="N50">N50</Term>. Higher is better.</p>}>
      {!greedy.data || !graph.data ? <Waiting /> : (
        <div style={{ display: 'grid', gap: 30, width: '100%', maxWidth: 1040 }}>
          {([['Greedy', greedy, 'tanger'], ['de Bruijn graph', graph, 'grape']] as const).map(([name, q, c]) => (
            <div key={name} style={{ display: 'grid', gap: 12, opacity: q.stale ? 0.45 : 1 }}>
              <div style={{ display: 'flex', alignItems: 'flex-end', gap: '8px 26px', flexWrap: 'wrap' }}>
                <span className="row-label" style={{ fontSize: '1.2rem', display: 'inline-flex', alignItems: 'center', gap: 8, marginRight: 'auto' }}><Swatch c={c} />{name}</span>
                <Stat value={fmt(q.data!.n_contigs)} label={q.data!.n_contigs === 1 ? 'piece' : 'pieces'} /><Stat value={fmt(q.data!.n50)} label="N50, letters" /><Stat value={`${fmt(q.data!.fraction, 1)}%`} label="of genome covered" /><Stat value={fmt(q.data!.seconds * 1000)} label="ms" />
              </div>
              <Lanes key={`${genome}${coverage}${sub}${c === 'grape' ? `${min}${k}` : ''}`} run={q.data!} length={length} color={c} />
              <div style={{ height: 10, border: '2px solid var(--ink)', borderRadius: 5, background: 'var(--card)' }} title="The true genome" />
            </div>
          ))}
          <Legend items={[['card', `The true genome, ${fmt(length)} letters`]]} />
        </div>
      )}
    </Beat>
  )
}

export const graphBeats = [BuildGraph, WalkGraph, Bubble, AssemblyLab]
