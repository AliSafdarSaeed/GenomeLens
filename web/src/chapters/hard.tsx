import { motion } from 'motion/react'
import { useState } from 'react'
import { minCount, scsGrowth, scsRatio, scsRuntime } from '../data/results'
import { usePy } from '../py/client'
import { Beat } from '../ui/Beat'
import { Btn, css, Flag, fmt, Icon, pct, Predict, range, Seg, Slider, Stat, Swatch, Term, Waiting } from '../ui/kit'
import { PIECE_COLORS } from './greedy'

type Both = { reads: string[]; exact: string; greedy: string; states: number; exact_at: number[]; greedy_at: number[]; exact_seconds: number; greedy_seconds: number }
const words = (x: number) => x < 1e6 ? fmt(x) : x < 1e9 ? `${fmt(x / 1e6, 1)} million` : x < 1e12 ? `${fmt(x / 1e9, 1)} billion` : x < 1e15 ? `${fmt(x / 1e12, 1)} trillion` : `about 10^${Math.floor(Math.log10(x))}`

function Placed({ sup, at, reads, n, color, max = 24 }: { sup: string; at: number[]; reads: string[]; n: number; color: string; max?: number }) {
  const order = at.map((p, i) => [p, i]).sort((a, b) => a[0] - b[0])
  return (
    <div className="strip" style={{ ...css({ '--n': n, '--max': `${max}px` }), display: 'block', marginRight: 'auto' }}>
      <div style={{ display: 'flex' }}>{sup.split('').map((c, i) => <span key={i} className="tile" style={{ background: `var(--${color})` }}>{c}</span>)}</div>
      {order.map(([p, i]) => (
        <motion.div key={i} className="piece" initial={false} animate={{ x: `calc(var(--t) * ${p})` }} transition={{ type: 'spring', stiffness: 160, damping: 21 }} style={{ display: 'flex', marginTop: 5, boxShadow: '0 3px 0 var(--ink)' }}>
          {reads[i].split('').map((c, j) => <span key={j} className="tile" style={{ height: 'calc(var(--t) * 0.95)', minHeight: 11, background: `var(--${PIECE_COLORS[i % 8]})` }}>{c}</span>)}
        </motion.div>
      ))}
    </div>
  )
}

function Orders() {
  const [r, setR] = useState(5)
  const fact = range(r).reduce((a, i) => a * (i + 1), 1), states = 2 ** (r - 1) * r
  const digits = (x: number) => Math.log10(x)
  const scale = 330 / digits(2.4e18)
  return (
    <Beat algo={['heldkarp', 'greedy']} title="Which order is best?"
      text={<>
        <p>Rebuilding a genome means finding the <Term w="Shortest Common Superstring">shortest string</Term> that contains every scrap. That is a question of <strong>order</strong>: which scrap goes first, second, third?</p>
        <p>Add scraps and watch the number of orders.</p>
      </>}
      controls={<Slider label="Scraps" min={2} max={20} value={r} onChange={setR} color="coral" />}
      takeaway="Held-Karp remembers the best result for each set of scraps, so it never redoes a set. That is a huge saving, and it still doubles with every scrap.">
      <div style={{ display: 'flex', gap: 'clamp(24px, 6cqw, 80px)', alignItems: 'flex-end' }}>
        {([['Try every order', fact, 'coral', 'R!'], ['Held-Karp', states, 'sun', 'R x 2^(R-1)'], ['Greedy pairs', r * (r - 1), 'tanger', 'R x (R - 1)']] as const).map(([name, v, c, f]) => (
          <div key={name} style={{ display: 'grid', justifyItems: 'center', gap: 10, width: 'min(190px, 25cqw)', textAlign: 'center' }}>
            <div style={{ height: 'min(380px, 66cqh)', width: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'flex-end', alignItems: 'center', gap: 10 }}>
            <b className="num" style={{ font: '700 1.35rem/1.1 var(--display)' }}>{words(v)}</b>
            <motion.div initial={false} animate={{ height: `min(${Math.max(10, digits(v) * scale)}px, ${Math.max(3, digits(v) * scale / 5.4)}cqh)` }} transition={{ type: 'spring', stiffness: 160, damping: 20 }}
              style={{ flex: 'none', width: '64%', background: `var(--${c})`, border: '2px solid var(--ink)', borderRadius: 10, boxShadow: '7px 0 0 -0.5px var(--ink)' }} />
            </div>
            <span><b>{name}</b><br /><span className="mono muted">{f}</span></span>
          </div>
        ))}
      </div>
      <p className="muted">Log scale: each equal step up means ten times more.</p>
    </Beat>
  )
}

function RaceExact() {
  const [r, setR] = useState(6)
  const [seed, setSeed] = useState(0)
  const { data, stale } = usePy<Both>('scs_race', { r, seed })
  const real = scsRatio('phix'), hard = scsRatio('repeats')
  const n = data ? Math.max(data.exact.length, data.greedy.length, 40) : 40
  const same = data && data.exact.length === data.greedy.length
  return (
    <Beat algo={['heldkarp', 'greedy']} title="Perfect against quick"
      text={<>
        <p>Short scraps of phiX174, solved twice. The exact solver checks every set of scraps. Greedy just grabs the biggest overlap.</p>
        <p>Deal new scraps a few times. Can you catch greedy being wrong?</p>
      </>}
      controls={<>
        <Slider label="Scraps" min={3} max={12} value={r} onChange={setR} color="coral" />
        <Btn color="sun" onClick={() => setSeed(seed + 1)}><Icon name="shuffle" />Deal new scraps</Btn>
      </>}
      takeaway={`In the benchmark greedy was perfect on ${real.optimal} of ${real.n} sets of real DNA. With repeats planted in, only ${hard.optimal} of ${hard.n}, and at worst ${pct(hard.worst - 1)} too long.`}
      bar={data && <div className="stats grow" style={{ alignItems: 'center' }}><Stat c="coral" value={data.exact.length} label={`letters, exact (${fmt(data.exact_seconds * 1000, 1)} ms)`} /><Stat c="tanger" value={data.greedy.length} label={`letters, greedy (${fmt(data.greedy_seconds * 1000, 1)} ms)`} /><Stat value={fmt(data.states)} label="states filled" /><div style={{ marginLeft: 'auto' }}>{same ? <Flag c="mint">A tie: greedy is perfect too</Flag> : <Flag c="coral">Greedy is {data.greedy.length - data.exact.length} {data.greedy.length - data.exact.length === 1 ? 'letter' : 'letters'} too long</Flag>}</div></div>}>
      {!data ? <Waiting /> : (
        <div style={{ display: 'grid', gap: 20, width: '100%', justifyItems: 'center', opacity: stale ? 0.5 : 1 }}>
          <div><p className="row-label" style={{ marginBottom: 6 }}><Swatch c="coral" /> Exact</p><Placed sup={data.exact} at={data.exact_at} reads={data.reads} n={n} color="card" max={r > 8 ? 12 : 17} /></div>
          <div><p className="row-label" style={{ marginBottom: 6 }}><Swatch c="tanger" /> Greedy</p><Placed sup={data.greedy} at={data.greedy_at} reads={data.reads} n={n} color="card" max={r > 8 ? 12 : 17} /></div>
        </div>
      )}
    </Beat>
  )
}

function Trap() {
  const [k, setK] = useState(3)
  const { data } = usePy<Both>('scs_trap', { k })
  return (
    <Beat algo={['greedy', 'heldkarp']} title="A trap built for greedy"
      text={<>
        <p>These three scraps are designed to fool it. The biggest overlap is between the yellow and the red one, so greedy joins them at once.</p>
        <p>That buries both ends the blue scrap needed. It has nowhere left to go but the end.</p>
      </>}
      controls={<Slider label="Size of the trap" min={1} max={10} value={k} onChange={setK} color="tanger" />}
      takeaway="One good-looking first choice, never undone. As the trap grows, greedy's answer heads towards twice the best length.">
      {!data ? <Waiting /> : <>
        <div style={{ display: 'grid', gap: 26 }}>
          <div><p className="row-label" style={{ marginBottom: 6 }}><Swatch c="coral" /> Best possible: {data.exact.length} letters</p><Placed sup={data.exact} at={data.exact_at} reads={data.reads} n={Math.max(16, 4 * k + 2)} color="card" max={34} /></div>
          <div><p className="row-label" style={{ marginBottom: 6 }}><Swatch c="tanger" /> Greedy: {data.greedy.length} letters</p><Placed sup={data.greedy} at={data.greedy_at} reads={data.reads} n={Math.max(16, 4 * k + 2)} color="card" max={34} /></div>
        </div>
        <Flag c={data.greedy.length > data.exact.length ? 'coral' : 'mint'}>{data.greedy.length > data.exact.length ? `${fmt(data.greedy.length / data.exact.length, 2)} times the best length` : 'No harm done at this size'}</Flag>
      </>}
    </Beat>
  )
}

const human = (s: number) => {
  for (const [u, n] of [['year', 31557600], ['day', 86400], ['hour', 3600], ['minute', 60]] as const) if (s >= n) { const v = Math.round(s / n); return `${v > 1e6 ? words(v) : fmt(v)} ${u}${v === 1 ? '' : 's'}` }
  return s >= 1 ? `${fmt(s, s < 10 ? 1 : 0)} seconds` : `${fmt(s * 1000)} ms`
}

function Wait() {
  const rt = scsRuntime(), last = rt[rt.length - 1]
  const [r, setR] = useState(20)
  const known = rt.find((x) => x.R === r)
  const time = known?.exact ?? last.exact * scsGrowth ** (r - last.R)
  const gain = minCount.map((m) => m.gain)
  return (
    <Beat algo={['heldkarp']} title="How long would you wait?"
      text={<>
        <p>We timed the exact solver up to {last.R} scraps. Each extra one multiplied the time by about <strong>{fmt(scsGrowth, 1)}</strong>.</p>
        <p>phiX174, a tiny virus, needs 1,616 reads at 30x coverage.</p>
      </>}
      takeaway={`That is the shape of the whole project: exact is out of reach, so use a fast rule and know where it breaks. Better filtering alone made pieces ${fmt(Math.min(...gain))} to ${fmt(Math.max(...gain))} times longer.`}>
      <Predict question={`20 scraps took ${fmt(last.exact)} seconds. How long for 50?`} options={['About an hour', 'About a month', 'Over a century']} answer={2}>
        {(g) => (
          <div style={{ display: 'grid', gap: 30, justifyItems: 'center', width: 'min(680px, 100%)' }}>
            <p className="muted">{g === 2 ? 'Yes. Drag to see it climb.' : 'Far longer. Drag to see it climb.'}</p>
            <div style={{ textAlign: 'center' }} aria-live="polite">
              <div style={{ font: '700 clamp(2.4rem, 8cqw, 5rem)/1 var(--display)', letterSpacing: '-0.04em' }}>{human(time)}</div>
              <p style={{ marginTop: 10 }}>for {r} scraps, {known ? 'measured' : r > last.R ? 'estimated from the trend' : 'interpolated'}</p>
            </div>
            <div style={{ width: '100%' }}><Slider label="Scraps" min={10} max={60} value={r} onChange={setR} color="coral" /></div>
            <Seg label="Jump to" value={r} onChange={setR} options={[[10, '10'], [20, '20'], [30, '30'], [40, '40'], [50, '50']]} />
          </div>
        )}
      </Predict>
    </Beat>
  )
}

export const hardBeats = [Orders, RaceExact, Trap, Wait]
