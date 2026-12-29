import { AnimatePresence, motion } from 'motion/react'
import { useMemo, useState } from 'react'
import { overlap, toyReads } from '../data/toys'
import { usePy } from '../py/client'
import { Beat } from '../ui/Beat'
import { Btn, css, Flag, Icon, Seg, Stat, Term, Transport, useSteps, Waiting } from '../ui/kit'

export const PIECE_COLORS = ['sun', 'sky', 'coral', 'mint', 'lilac', 'tanger', 'grape', 'teal']
export type Piece = { reads: number[]; offsets: number[]; contig: string }

const PUZZLE = 'ATGGCGTGCAATTCCGATCAG'
const PUZZLE_READS = [9, 0, 13, 4, 6].map((s) => PUZZLE.slice(s, s + 8))

function Puzzle() {
  const [parts, setParts] = useState(PUZZLE_READS.map((seq, id) => ({ id, seq })))
  const [held, setHeld] = useState<number | null>(null)
  const [note, setNote] = useState<{ text: string; ok: boolean } | null>(null)
  const done = parts.length === 1
  const press = (id: number) => {
    if (done) return
    if (held === null) { setHeld(id); setNote(null); return }
    if (held === id) { setHeld(null); return }
    const a = parts.find((p) => p.id === held)!, b = parts.find((p) => p.id === id)!
    const n = overlap(a.seq, b.seq)
    setHeld(null)
    if (n < 3) { setNote({ ok: false, text: n ? `Only ${n} ${n === 1 ? 'letter overlaps' : 'letters overlap'}. That could be luck, find a better pair.` : 'No overlap: the end of the first is not the start of the second.' }); return }
    setParts(parts.filter((p) => p.id !== id).map((p) => (p.id === held ? { id: held, seq: a.seq + b.seq.slice(n) } : p)))
    setNote({ ok: true, text: `Joined on ${n} letters: ${b.seq.slice(0, n)}.` })
  }
  const longest = Math.max(...parts.map((p) => p.seq.length))
  return (
    <Beat algo={['greedy']} title="You try it first"
      text={<>
        <p>Five scraps, one lost genome. When the <strong>end</strong> of one scrap equals the <strong>start</strong> of another, they probably sat side by side. That shared part is an <Term w="overlap">overlap</Term>.</p>
        <p>Press the scrap that goes first, then the one that follows it.</p>
      </>}
      controls={<Btn onClick={() => { setParts(PUZZLE_READS.map((seq, id) => ({ id, seq }))); setHeld(null); setNote(null) }}><Icon name="redo" />Start over</Btn>}
      takeaway={done ? 'You just ran an assembler by hand. What rule were you using to pick the next pair?' : 'Hint: scan for the longest shared end and start.'}
      say={done ? <span><b>Rebuilt.</b> {parts[0].seq.length} letters from five scraps of 8.</span> : note ? <span>{note.text}</span> : held !== null ? <span>Holding <b className="mono">{parts.find((p) => p.id === held)!.seq}</b>. Which scrap starts the way this one ends?</span> : 'Press a scrap to pick it up.'}>
      <div className="strip" style={{ ...css({ '--n': Math.max(16, longest), '--max': '46px' }), display: 'grid', gap: 26, justifyItems: 'center' }}>
        <AnimatePresence mode="popLayout">
          {parts.map((p) => (
            <motion.button type="button" layout key={p.id} onClick={() => press(p.id)} aria-pressed={held === p.id} aria-label={`Scrap ${p.seq}`} className="piece"
              animate={{ y: held === p.id ? -8 : 0, opacity: 1 }} exit={{ opacity: 0, scale: 0.7 }} transition={{ type: 'spring', stiffness: 320, damping: 26 }}
              style={{ display: 'flex', border: 0, padding: 0, background: 'none', boxShadow: held === p.id ? '0 13px 0 var(--ink)' : '0 6px 0 var(--ink)' }}>
              {p.seq.split('').map((c, i) => <span key={i} className="tile" style={{ background: done ? 'var(--mint)' : `var(--${PIECE_COLORS[p.id]})` }}>{c}</span>)}
            </motion.button>
          ))}
        </AnimatePresence>
      </div>
    </Beat>
  )
}

const TOYS: Record<string, { genome: string; len: number; min: number }> = {
  easy: { genome: 'ATGGCGTGCAATTCCGATCAG', len: 8, min: 4 },
  short: { genome: 'CTTGACGATTACGATCCGTA', len: 8, min: 4 },
  long: { genome: 'GTCCATGAGCTAGCTAGCTAGCATTGCA', len: 8, min: 4 },
}
type GreedyRun = { frames: { olen: number; a: number; b: number; decision: string; chains: Piece[] }[]; unique: string[]; contigs: string[] }
const WHY: Record<string, string> = {
  a_has_next: 'the first scrap already has a follower.', b_has_prev: 'the second scrap already follows another one.', same_chain: 'they are in the same piece already, and joining would make a loop.',
}

/** Pieces drawn as staircases: each read sits where it falls in its contig. */
export function Staircase({ chains, unique, hot, width }: { chains: Piece[]; unique: string[]; hot?: number[]; width: number }) {
  const sorted = [...chains].sort((a, b) => b.contig.length - a.contig.length)
  let top = 0
  const place = new Map<number, { x: number; y: number; solo: boolean }>()
  const row = 25
  let soloX = 0
  for (const c of sorted) {
    if (c.reads.length > 1) {
      c.reads.forEach((r, i) => place.set(r, { x: c.offsets[i], y: top + i * row, solo: false }))
      top += c.reads.length * row + 14
    } else {
      const w = unique[c.reads[0]].length
      if (soloX + w > width) { soloX = 0; top += row + 10 }
      place.set(c.reads[0], { x: soloX, y: top, solo: true })
      soloX += w + 2
    }
  }
  return (
    <div className="strip" style={{ ...css({ '--n': width, '--max': '23px' }), display: 'block', height: top + row + 8 }}>
      {unique.map((r, id) => {
        const p = place.get(id)!
        return (
          <motion.div key={id} className="piece" initial={false} animate={{ x: `calc(var(--t) * ${p.x})`, y: p.y }} transition={{ type: 'spring', stiffness: 200, damping: 24 }}
            style={{ position: 'absolute', left: 0, top: 0, display: 'flex', boxShadow: '0 3px 0 var(--ink)', zIndex: hot?.includes(id) ? 2 : 1 }}>
            {r.split('').map((c, i) => <span key={i} className="tile" style={{ height: 20, background: hot?.includes(id) ? 'var(--sun)' : p.solo ? 'var(--card)' : 'color-mix(in srgb, var(--tanger) 62%, white)' }}>{c}</span>)}
          </motion.div>
        )
      })}
    </div>
  )
}

function WatchGreedy() {
  const [toy, setToy] = useState('easy')
  const { genome, len, min } = TOYS[toy]
  const reads = useMemo(() => toyReads(genome, len, undefined, 2).reads, [genome, len])
  const { data, stale } = usePy<GreedyRun>('greedy', { reads, min_overlap: min })
  const frames = stale ? [] : data?.frames ?? []
  const s = useSteps(frames.length + 1, toy, 620)
  const f = frames[s.t - 1]
  const chains = f?.chains ?? data?.unique.map((r, i) => ({ reads: [i], offsets: [0], contig: r })) ?? []
  const last = frames.length > 0 && s.t === frames.length
  const right = last && data!.contigs.length === 1 && data!.contigs[0] === genome
  return (
    <Beat algo={['greedy']} title="Greedy: always take the biggest overlap"
      text={<>
        <p>List every overlap, longest first. Take the top one and join those two scraps. Repeat until nothing is left to join.</p>
        <p>It never changes its mind. That is what makes it <Term w="greedy">greedy</Term>, and fast.</p>
      </>}
      controls={<Seg label="Genome" value={toy} onChange={setToy} options={[['easy', 'No repeats'], ['short', 'Short repeat'], ['long', 'Long repeat']]} />}
      takeaway={toy === 'easy' ? 'With no repeats, the biggest overlap is always the true neighbour.' : toy === 'short' ? 'The repeat is shorter than a scrap, so some scrap reaches across it and settles the matter.' : 'GCTA repeats for longer than a scrap can span. Several scraps look identical, so greedy cannot tell how many copies there were.'}
      say={!f ? <span>{data ? <><b>{data.unique.length} scraps</b> of {len} letters, {frames.length} overlaps to consider. Press play.</> : 'Getting ready.'}</span>
        : f.decision === 'merge' ? <span><b>Join.</b> They share {f.olen} letters: <b className="mono">{data!.unique[f.b].slice(0, f.olen)}</b>.</span>
          : <span><b>Skip</b> this {f.olen}-letter overlap: {WHY[f.decision]}</span>}
      bar={data && <Transport s={s} color="tanger" noun="Overlap" />}>
      {!data || stale ? <Waiting /> : <>
        <Staircase chains={chains} unique={data.unique} hot={f?.decision === 'merge' && !last ? [f.a, f.b] : []} width={34} />
        {last ? (right ? <Flag c="mint">Rebuilt exactly: {genome.length} letters</Flag> : <Flag c="coral">{data.contigs.length === 1 ? `One piece, but ${data.contigs[0].length} letters. The genome has ${genome.length}.` : `${data.contigs.length} pieces. The genome could not be rebuilt.`}</Flag>)
          : <div className="stats"><Stat value={chains.length} label={chains.length === 1 ? 'piece left' : 'pieces left'} /></div>}
      </>}
    </Beat>
  )
}

export const greedyBeats = [Puzzle, WatchGreedy]
