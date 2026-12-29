import { motion } from 'motion/react'
import { useEffect, useState } from 'react'
import { CHAPTERS } from './chapters'
import { css, Icon } from './ui/kit'
import { CAPS, Keycap } from './ui/Keycap'

// letter, left %, top %, size, angle, how far it follows the pointer, optional on small screens
const KEYS: [string, number, number, number, number, number, boolean][] = [
  ['G', 3, 8, 132, 16, 1.2, false], ['A', 13.5, 21, 118, -14, 0.7, true], ['T', 2.5, 44, 112, 10, 0.9, true], ['C', 11, 66, 142, -18, 1.4, false],
  ['A', 86, 6, 138, -15, 1.3, false], ['C', 78.5, 20, 104, 17, 0.6, true], ['T', 88, 40, 116, 14, 0.9, true], ['G', 79.5, 62, 146, 18, 1.5, true], ['A', 90, 74, 110, -12, 0.8, false],
]

function Art({ id }: { id: string }) {
  const box = (x: number, y: number, w: number, c: string, h = 20) => (
    <g key={`${x}-${y}`}><rect x={x} y={y + 6} width={w} height={h} rx="5" fill="#0b0c10" /><rect x={x} y={y} width={w} height={h} rx="5" fill={c} /></g>)
  const flat = (x: number, y: number, w: number, c = '#fffdf8') => <rect key={`${x}-${y}-f`} x={x} y={y} width={w} height="20" rx="5" fill={c} />
  const art: Record<string, React.ReactNode> = {
    problem: <>{flat(30, 28, 240)}<g transform="rotate(-9 74 82)">{box(38, 74, 72, '#ff6b5b')}</g><g transform="rotate(6 160 78)">{box(122, 70, 72, '#36a3ff')}</g><g transform="rotate(-4 232 92)">{box(200, 82, 72, '#12b870')}</g></>,
    exact: <>{Array.from({ length: 10 }, (_, i) => flat(30 + i * 24, 36, 24))}{box(126, 78, 96, '#ffd52e')}<path d="M44 90h64m-9-8 9 8-9 8" fill="none" strokeLinecap="round" strokeLinejoin="round" /></>,
    seeds: <>{flat(30, 110, 240)}{[0, 1, 2, 3].map((i) => <rect key={i} x="150" y={90 - i * 20} width="42" height="20" rx="5" fill="#ffd52e" />)}<rect x="62" y="90" width="42" height="20" rx="5" fill="#fffdf8" /><rect x="222" y="90" width="30" height="20" rx="5" fill="#fffdf8" /></>,
    greedy: <>{box(34, 24, 104, '#ffd52e')}{box(92, 58, 104, '#fffdf8')}{box(160, 92, 104, '#ff6b5b')}</>,
    graph: <><path d="M62 78C92 24 128 26 146 60M154 60C180 20 220 30 238 74M232 92C200 128 100 128 68 94" fill="none" />{[[56, 84], [150, 66], [242, 84]].map(([x, y], i) => <g key={x}><circle cx={x} cy={y + 5} r="17" fill="#0b0c10" /><circle cx={x} cy={y} r="17" fill={['#ffd52e', '#fffdf8', '#12b870'][i]} /></g>)}</>,
    hard: <>{[6, 11, 20, 36, 64, 108].map((h, i) => <rect key={h} x={44 + i * 37} y={132 - h} width="29" height={h} rx="5" fill={i === 5 ? '#ffd52e' : '#fffdf8'} />)}</>,
  }
  return <svg viewBox="0 0 300 150" width="100%" height="100%" aria-hidden="true"><g stroke="#0b0c10" strokeWidth="2.5">{art[id]}</g></svg>
}

export function Home() {
  const [p, setP] = useState({ x: 0, y: 0 })
  useEffect(() => {
    if (!matchMedia('(pointer: fine)').matches) return
    const move = (e: PointerEvent) => setP({ x: e.clientX / innerWidth - 0.5, y: e.clientY / innerHeight - 0.5 })
    addEventListener('pointermove', move)
    return () => removeEventListener('pointermove', move)
  }, [])
  return (
    <main>
      <section className="hero">
        {KEYS.map(([l, x, y, size, angle, pull, opt], i) => (
          <motion.div key={i} className={`cap ${opt ? 'opt' : ''}`} style={{ left: `${x}%`, top: `${y}%` }}
            initial={{ y: -500, rotate: (i % 2 ? 1 : -1) * 40, opacity: 0 }} animate={{ x: p.x * -34 * pull, y: p.y * -34 * pull, rotate: 0, opacity: 1 }}
            transition={{ type: 'spring', stiffness: 70, damping: 13, delay: 0.05 * i, x: { type: 'spring', stiffness: 60, damping: 18 } }}
            whileHover={{ scale: 1.06 }}>
            <Keycap letter={l} {...CAPS[l]} size={size} angle={angle} />
          </motion.div>
        ))}
        <div className="hero-copy">
          <h1>Rebuild a genome from its scraps</h1>
          <p>DNA machines can't read a genome whole. They return thousands of short, slightly wrong pieces. See how nine classic algorithms find where they belong, one step at a time.</p>
          <div className="cta">
            <a className="btn big" style={css({ '--bg': 'var(--sun)' })} href="#/problem/1">Start from the beginning<Icon name="next" /></a>
            <a className="btn big" href="#/results">See the results</a>
          </div>
        </div>
      </section>
      <section className="map">
        <h2>Six short chapters, each answers one question</h2>
        <div className="map-grid">
          {CHAPTERS.map((c, i) => (
            <a key={c.id} className="chap" href={`#/${c.id}/1`} style={css({ '--c': `var(--${c.color})` })}>
              <div className="art"><Art id={c.id} /></div>
              <div className="txt"><h3>{i + 1}. {c.title}</h3><p>{c.ask}</p></div>
            </a>
          ))}
        </div>
      </section>
    </main>
  )
}
