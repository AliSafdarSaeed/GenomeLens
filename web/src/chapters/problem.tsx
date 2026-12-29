import { AnimatePresence, motion } from 'motion/react'
import { useMemo, useState } from 'react'
import phixRaw from '../../../data/raw/phix174.fasta?raw'
import { GENOME_LENGTH, GENOME_NAME, GENOMES } from '../data/results'
import { usePy } from '../py/client'
import { Beat } from '../ui/Beat'
import { Btn, css, fmt, Icon, Legend, range, Slider, Stat, Term, Waiting } from '../ui/kit'

export const PHIX = phixRaw.split(/\r?\n/).filter((l) => l && !l.startsWith('>')).join('')

export type SimRead = { start: number; seq: string; errors: number; at: number[] }

function LongString() {
  const [at, setAt] = useState(0)
  const n = 36
  const side = (g: string) => Math.sqrt(GENOME_LENGTH[g] / GENOME_LENGTH.ecoli) * 230
  return (
    <Beat title="A genome is one very long string"
      text={<>
        <p>All of an organism's DNA, written with four letters: <strong>A, C, G, T</strong>. That is why string algorithms work on it.</p>
        <p>This one belongs to phiX174, a tiny virus. Drag along it.</p>
      </>}
      controls={<Slider label="Position" min={0} max={PHIX.length - n} value={at} show={fmt(at)} onChange={setAt} />}
      takeaway="We use four real genomes. The largest is over 800 times longer than the smallest, so slow methods get found out.">
      <div className="strip" style={css({ '--n': n })} aria-label={`Letters ${at} to ${at + n}`}>
        {PHIX.slice(at, at + n).split('').map((c, i) => <span className="tile" key={i}>{c}</span>)}
      </div>
      <div style={{ width: 'min(900px, 100%)', height: 16, border: '2px solid var(--ink)', borderRadius: 8, background: 'var(--card)', position: 'relative' }}>
        <div style={{ position: 'absolute', top: -5, bottom: -5, width: 12, left: `calc(${(at / (PHIX.length - n)) * 100}% - ${(at / (PHIX.length - n)) * 12}px)`, background: 'var(--sun)', border: '2px solid var(--ink)', borderRadius: 5 }} />
      </div>
      <div style={{ display: 'flex', alignItems: 'flex-end', gap: 'clamp(14px, 4cqw, 44px)', marginTop: 10 }}>
        {GENOMES.map((g, i) => (
          <div key={g} style={{ display: 'grid', justifyItems: 'center', gap: 8, textAlign: 'center' }}>
            <div style={{ width: side(g), height: side(g), maxWidth: '40cqw', maxHeight: '40cqw', background: `var(--${['sun', 'coral', 'sky', 'mint'][i]})`, border: '2px solid var(--ink)', borderRadius: Math.min(14, side(g) / 5) }} />
            <div><strong>{GENOME_NAME[g]}</strong><br /><span className="num">{fmt(GENOME_LENGTH[g])}</span></div>
          </div>
        ))}
      </div>
      <p className="muted">Square area shows the number of letters.</p>
    </Beat>
  )
}

function Scraps() {
  const LEN = 60, R = 14
  const [n, setN] = useState(12)
  const [mixed, setMixed] = useState(false)
  const all = useMemo(() => {
    let s = 11
    const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647
    return range(24).map((i) => ({ i, start: Math.floor(rnd() * (LEN - R + 1)), x: (0.1 + i * 0.618) % 1, y: (0.35 + i * 0.382 * 1.13) % 1, turn: rnd() * 30 - 15 }))
  }, [])
  const reads = all.slice(0, n)
  const lanes: number[] = []
  const placed = [...reads].sort((a, b) => a.start - b.start).map((r) => {
    let lane = lanes.findIndex((end) => end < r.start)
    if (lane < 0) lane = lanes.push(0) - 1
    lanes[lane] = r.start + R
    return { ...r, lane }
  })
  const depth = range(LEN).map((i) => reads.filter((r) => i >= r.start && i < r.start + R).length)
  return (
    <Beat title="The machine only reads short scraps"
      text={<>
        <p>No machine reads a genome end to end. It copies short random pieces, called <Term w="read">reads</Term>, and forgets where each came from.</p>
        <p>Cut some, then shuffle them. That pile is all you ever get.</p>
      </>}
      controls={<>
        <Slider label="Reads" min={2} max={24} value={n} onChange={setN} color="sun" />
        <Btn color="sun" onClick={() => setMixed(!mixed)}><Icon name={mixed ? 'back' : 'shuffle'} />{mixed ? 'Show where they came from' : 'Shuffle them'}</Btn>
      </>}
      takeaway={mixed ? 'This is the real starting point: pieces, with no positions.' : <>Some letters sit in many reads, some in none. The average is the <Term w="coverage">coverage</Term>: here {fmt((n * R) / LEN, 1)}x.</>}>
      <div className="strip" style={{ ...css({ '--n': LEN }), display: 'block', height: 'min(430px, 74cqh)' }}>
        <motion.div animate={{ opacity: mixed ? 0 : 1 }} style={{ display: 'flex' }}>
          {PHIX.slice(0, LEN).split('').map((c, i) => <span key={i} className={`tile ${depth[i] ? '' : 'dim'}`}>{c}</span>)}
        </motion.div>
        <AnimatePresence>
          {placed.map((r) => (
            <motion.div key={r.i} className="piece" style={{ position: 'absolute', display: 'flex', left: 0, top: 0 }}
              initial={{ opacity: 0, y: 0, x: `calc(var(--t) * ${r.start})` }}
              animate={mixed
                ? { opacity: 1, x: `calc(var(--t) * ${r.x * (LEN - R)})`, y: 20 + r.y * 330, rotate: r.turn }
                : { opacity: 1, x: `calc(var(--t) * ${r.start})`, y: 62 + r.lane * 38, rotate: 0 }}
              exit={{ opacity: 0 }} transition={{ type: 'spring', stiffness: 130, damping: 17, delay: mixed ? r.i * 0.012 : 0 }}>
              {PHIX.slice(r.start, r.start + R).split('').map((c, i) => <span key={i} className="tile" style={{ background: `var(--${['sun', 'mint', 'sky', 'coral', 'lilac'][r.i % 5]})` }}>{c}</span>)}
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </Beat>
  )
}

function Typos() {
  const [rate, setRate] = useState(1)
  const { data } = usePy<SimRead[]>('reads', { genome: 'phix174', n: 100, sub: rate / 100 })
  const perfect = data?.filter((r) => !r.at.length).length ?? 0
  return (
    <Beat title="And the scraps contain typos"
      text={<>
        <p>The machine misreads a letter now and then. Each bar is one real 100-letter read, and each red mark is a wrong letter.</p>
        <p>Raise the typo rate and watch the perfect reads vanish.</p>
      </>}
      controls={<Slider label="Chance that a letter is wrong" min={0} max={5} step={0.5} value={rate} show={`${rate}%`} onChange={setRate} color="coral" />}
      takeaway={`At ${rate}% typos, theory says ${fmt(100 * (1 - rate / 100) ** 100)} of 100 reads stay perfect (${fmt(1 - rate / 100, 3)} to the power 100).`}
      bar={<div className="stats"><Stat c="mint" value={perfect} label="perfect reads" /><Stat c="coral" value={100 - perfect} label="reads with a typo" /></div>}>
      {!data ? <Waiting /> : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '7px 16px', width: 'min(940px, 100%)' }}>
          {data.map((r, i) => (
            <div key={i} style={{ position: 'relative', height: 'clamp(8px, 1.75cqh, 14px)', border: '1.5px solid var(--ink)', borderRadius: 4, background: r.at.length ? 'var(--card)' : 'var(--mint)', transition: 'background .2s', overflow: 'hidden' }}>
              {r.at.map((p) => <i key={p} style={{ position: 'absolute', top: 0, bottom: 0, left: `${p}%`, width: 'max(3px, 1.6%)', background: 'var(--coral)' }} />)}
            </div>
          ))}
        </div>
      )}
      <Legend items={[['mint', 'Perfect'], ['card', 'Has typos'], ['coral', 'Wrong letter']]} />
    </Beat>
  )
}

function TwoJobs() {
  const jobs = [
    { href: '#/exact/1', c: 'sky', title: 'Find', line: 'We already have the finished genome. Where does each read belong?', word: 'mapping' as const, known: true },
    { href: '#/greedy/1', c: 'grape', title: 'Rebuild', line: 'We have only the reads. What was the genome?', word: 'assembly' as const, known: false },
  ]
  return (
    <Beat title="So there are two jobs"
      text={<>
        <p>It depends on one question: do you already have a finished copy of the genome to compare against?</p>
        <p>Chapters 2 and 3 are about finding. Chapters 4 to 6 are about rebuilding.</p>
      </>}
      takeaway="Same reads, two very different problems. One is search, the other is a puzzle with no picture on the box.">
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(270px, 1fr))', gap: 24, width: 'min(860px, 100%)' }}>
        {jobs.map((j) => (
          <a key={j.title} href={j.href} className="chap" style={css({ '--c': `var(--${j.c})` })}>
            <div className="art" style={{ height: 210 }}>
              <svg viewBox="0 0 300 160" width="100%" height="100%" aria-hidden="true">
                <g stroke="#0b0c10" strokeWidth="2.5">
                  {j.known ? <>
                    <rect x="30" y="102" width="240" height="24" rx="6" fill="#fffdf8" />
                    <rect x="138" y="102" width="62" height="24" fill="#ffd52e" />
                    <rect x="138" y="44" width="62" height="26" rx="6" fill="#0b0c10" /><rect x="138" y="38" width="62" height="24" rx="6" fill="#ffd52e" />
                    <path d="M169 74v18m-6-7 6 8 6-8" fill="none" strokeLinecap="round" strokeLinejoin="round" />
                  </> : <>
                    {[[38, 30, -8, '#ffd52e'], [150, 24, 7, '#ff6b5b'], [92, 62, 4, '#12b870'], [196, 66, -6, '#36a3ff']].map(([x, y, r, c]) => (
                      <g key={String(c)} transform={`rotate(${r} ${+x + 30} ${+y + 10})`}><rect x={x} y={+y + 6} width="66" height="22" rx="6" fill="#0b0c10" /><rect x={x} y={y} width="66" height="22" rx="6" fill={String(c)} /></g>))}
                    <rect x="30" y="112" width="240" height="24" rx="6" fill="none" strokeDasharray="7 6" />
                    <text x="150" y="131" textAnchor="middle" stroke="none" fontFamily="var(--display)" fontWeight="700" fontSize="19">?</text>
                  </>}
                </g>
              </svg>
            </div>
            <div className="txt"><h3 style={{ fontSize: '1.7rem' }}>{j.title}</h3><p>{j.line}</p></div>
          </a>
        ))}
      </div>
    </Beat>
  )
}

export const problemBeats = [LongString, Scraps, Typos, TwoJobs]
