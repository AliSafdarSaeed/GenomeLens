import { css } from './kit'

/** Every algorithm the site shows, with its fixed colour, course topic and cost. */
export const ALGOS = {
  naive: { name: 'Naive search', color: 'stone', topic: 'String matching', cost: 'O(n·m)' },
  kmp: { name: 'KMP', color: 'sky', topic: 'String matching', cost: 'O(n + m)' },
  index: { name: 'k-mer index', color: 'mint', topic: 'Hashing', cost: 'O(1) per lookup' },
  seed: { name: 'Seed-and-extend', color: 'mint', topic: 'Hashing + dynamic programming', cost: 'about O(m) per read' },
  sw: { name: 'Smith-Waterman', color: 'mint', topic: 'Dynamic programming', cost: 'O(m·n)' },
  banded: { name: 'Banded Smith-Waterman', color: 'teal', topic: 'Dynamic programming', cost: 'O(m·w)' },
  greedy: { name: 'Greedy assembly', color: 'tanger', topic: 'Greedy algorithms', cost: 'O(R²·L)' },
  debruijn: { name: 'de Bruijn graph', color: 'grape', topic: 'Graphs', cost: 'O(R·L) to build' },
  hierholzer: { name: "Hierholzer's walk", color: 'grape', topic: 'Graphs: Eulerian path', cost: 'O(V + E)' },
  heldkarp: { name: 'Exact solver (Held-Karp)', color: 'coral', topic: 'DP over subsets, NP-hard', cost: 'O(2^R·R²)' },
} as const
export type Algo = keyof typeof ALGOS

/** A name badge: the algorithm's name in its colour, then what it is and what it costs. */
export function AlgoTag({ a, plain }: { a: Algo; plain?: boolean }) {
  const x = ALGOS[a]
  return (
    <span className="algo" style={css({ '--c': `var(--${x.color})` })}>
      <b>{x.name}</b>
      {!plain && <span>{x.topic} · {x.cost}</span>}
    </span>
  )
}
