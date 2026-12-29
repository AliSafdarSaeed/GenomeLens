import { useState } from 'react'
import { CHAPTERS } from './chapters'
import { assembly, banded, correctAt, CSV_FILES, GENOME_LENGTH, GENOME_NAME, GENOMES, mapping, minCount, repeats, scsGrowth, scsRatio, scsRuntime, trapRows, worst, worstCase } from './data/results'
import { Bars, LineChart, type Series } from './ui/charts'
import { css, fmt, Icon, pct, Seg } from './ui/kit'

const clean = mapping.filter((r) => r.indel_rate === 0)
const num = (v: unknown) => v as number

export default function Results() {
  const [genome, setGenome] = useState<string>('sarscov2')
  const [err, setErr] = useState(0.05)
  const seed5 = Object.values(correctAt('seed_extend', 0.05)), kmp5 = Object.values(correctAt('kmp', 0.05))
  const gain = minCount.map((m) => m.gain), rt = scsRuntime(), last = rt[rt.length - 1], real = scsRatio('phix')
  const scores: [string, string, string, string, boolean, string][] = [
    ['mint', `${pct(Math.min(...seed5), 1)} or better`, `of reads placed correctly at 5% typos by seed and extend, on all four genomes. KMP managed ${pct(Math.max(...kmp5), 1)} at best.`, '#/seeds/6', true, 'Seeds beat typos'],
    ['grape', `${fmt(Math.min(...gain))} to ${fmt(Math.max(...gain))}x longer`, 'pieces from the graph method, just by dropping k-mers seen fewer than 3 times instead of 2.', '#/graph/4', true, 'Filtering matters most'],
    ['sky', `${fmt(worstCase.ratio)}x fewer`, `comparisons for KMP than naive on the worst case, ${fmt(worstCase.size)} letters.`, '#/exact/4', false, 'KMP keeps its promise'],
    ['teal', `${fmt(banded.ratio, 1)}x less work`, `in the banded table${banded.same ? `, with the same share correct in all ${banded.conditions} conditions` : ''}.`, '#/seeds/4', false, 'Skip the flat parts'],
    ['sun', `${repeats.ambiguous} of ${fmt(repeats.sample)}`, 'error-free E. coli reads fit several places equally well. We report the tie.', '#/seeds/5', false, 'Repeats are honest ties'],
    ['coral', `${fmt(scsGrowth, 1)}x per scrap`, `growth in the exact solver's time. ${last.R} scraps took ${fmt(last.exact)} seconds.`, '#/hard/4', true, 'Exact is out of reach'],
    ['tanger', `${real.optimal} of ${real.n}`, `sets of real DNA where greedy was as good as perfect. Our trap makes it ${fmt(Math.max(...trapRows.map((t) => t.ratio)), 2)}x too long.`, '#/hard/3', true, 'Greedy is usually right'],
  ]
  const line = (method: string, name: string, color: string, dash = false): Series[] => {
    const points = clean.filter((r) => r.genome === genome && r.method === method).map((r): [number, number] => [num(r.error_rate), num(r.correct)]).sort((a, b) => a[0] - b[0])
    return points.length ? [{ name, color, points, dash }] : []
  }
  const ops = (method: string, name: string, color: string): Series => ({ name, color, points: clean.filter((r) => r.method === method && r.error_rate === 0).map((r): [number, number] => [GENOME_LENGTH[r.genome as string], num(r.total_ops) / num(r.n_reads)]).sort((a, b) => a[0] - b[0]) })
  const wc = (method: string, name: string, color: string): Series => ({ name, color, points: worst.filter((r) => r.method === method && r.read_length === 100).map((r): [number, number] => [num(r.genome_length), num(r.comparisons)]).sort((a, b) => a[0] - b[0]) })
  const indel = (m: string, g: string) => num(mapping.find((r) => r.genome === g && r.method === m && r.indel_rate === 0.01)?.correct ?? null)
  const small = ['phix174', 'sarscov2', 'lambda']
  const kRows = assembly.filter((r) => r.genome === 'sarscov2' && r.method === 'debruijn' && r.coverage === 30 && r.error_rate === 0.01 && r.min_count === 2).sort((a, b) => num(a.k) - num(b.k))
  const download = (name: string, text: string) => {
    const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(new Blob([text], { type: 'text/csv' })), download: name })
    a.click()
    setTimeout(() => URL.revokeObjectURL(a.href), 1000)
  }
  return (
    <main className="page">
      <header>
        <h1>What we found</h1>
        <p className="lead">The chapters run small examples live. These are the full benchmarks: thousands of reads, four genomes, a fixed random seed. Press a card to see the idea behind it.</p>
      </header>
      <section className="scores" aria-label="Key findings">
        {scores.map(([c, big, text, href, wide, title]) => (
          <a key={title} href={href} className={`score ${wide ? 'wide' : ''}`} style={{ ...css({ '--c': `var(--${c})` }), textDecoration: 'none' }}>
            <span style={{ fontWeight: 640 }}>{title}</span><b className="num">{big}</b><span>{text}</span>
          </a>))}
      </section>

      <section style={{ display: 'grid', gap: 20 }}>
        <h2>Finding reads</h2>
        <div style={{ display: 'flex', gap: 24, flexWrap: 'wrap' }}>
          <Seg label="Genome, first chart" value={genome} onChange={setGenome} options={GENOMES.map((g) => [g, GENOME_NAME[g]])} />
          <Seg label="Typos, second chart" value={err} onChange={setErr} options={[[0, '0%'], [0.01, '1%'], [0.02, '2%'], [0.05, '5%']]} />
        </div>
        <div className="charts">
          <LineChart title="Reads placed correctly as typos grow" note={genome === 'ecoli' ? 'Exact search was not run on E. coli: 4.6 million letters per read is too slow.' : 'Naive and KMP find the same exact matches, so they share a line.'}
            series={[...line('seed_extend', 'Seed and extend', 'mint'), ...line('kmp', 'Naive and KMP', 'sky')]}
            x={{ label: 'Typo rate', show: (v) => pct(v) }} y={{ label: 'Correct', show: (v) => pct(v), ticks: [0, 0.25, 0.5, 0.75, 1] }} />
          <Bars stack title={`What happened to each read at ${pct(err)} typos`} note="Seed and extend, every sampled read." show={(v) => pct(v, 1)}
            groups={GENOMES.map((g) => { const r = clean.find((x) => x.genome === g && x.method === 'seed_extend' && x.error_rate === err)!
              return { name: GENOME_NAME[g], bars: ([['Correct', 'mint', 'correct'], ['Ambiguous', 'sun', 'ambiguous'], ['Wrong', 'coral', 'wrong'], ['Not found', 'stone', 'unmapped']] as const).map(([name, color, k]) => ({ name, color, value: num(r[k]) })) } })} />
          <LineChart title="Work per read as the genome grows" note="Exact search scans the whole genome for every read. Seeds jump straight to the place."
            series={[ops('naive', 'Naive', 'stone'), ops('kmp', 'KMP', 'sky'), ops('seed_extend', 'Seed and extend', 'mint'), ops('seed_extend_banded', 'Banded', 'teal')]}
            x={{ label: 'Genome length, letters', log: true, ticks: [1e4, 1e5, 1e6] }} y={{ label: 'Operations', log: true, ticks: [1e3, 1e4, 1e5] }} />
          <LineChart title="The worst case for exact search" note="A genome of only A, and a 100-letter read of A ending in C."
            series={[wc('naive', 'Naive', 'stone'), wc('kmp', 'KMP', 'sky')]} x={{ label: 'Genome length, letters', ticks: [0, 1e4, 2e4, 3e4, 4e4, 5e4] }} y={{ label: 'Comparisons' }} />
          <Bars full title="Reads with extra and missing letters" note="1% typos plus 1% insertions or deletions. One shifted letter is enough to defeat exact search." show={(v) => pct(v, 1)}
            groups={small.map((g) => ({ name: GENOME_NAME[g], bars: [{ name: 'KMP', color: 'sky', value: indel('kmp', g) }, { name: 'Seed and extend', color: 'mint', value: indel('seed_extend', g) }] }))} />
        </div>
      </section>

      <section style={{ display: 'grid', gap: 20 }}>
        <h2>Rebuilding genomes</h2>
        <div className="charts">
          <Bars log title="Typical piece length (N50)" note="de Bruijn graph, 30x coverage, 1% typos. Bar length is on a log scale." show={(v) => fmt(v)}
            groups={minCount.map((m) => ({ name: GENOME_NAME[m.genome], bars: [{ name: 'k-mers seen twice', color: 'lilac', value: m.two }, { name: 'k-mers seen 3 times', color: 'grape', value: m.three }] }))} />
          <Bars title="Longer k-mers, fewer pieces" note="de Bruijn graph on SARS-CoV-2, 30x coverage, 1% typos, k-mers seen at least twice." show={(v) => fmt(v)}
            groups={kRows.map((r) => ({ name: `${r.k} letters`, bars: [{ name: 'Pieces', color: 'grape', value: num(r.n_contigs) }, { name: 'N50, letters', color: 'lilac', value: num(r.n50) }] }))} />
          <LineChart title="Time to solve, exact against greedy" note="Real DNA, median time, on a log scale."
            series={[{ name: 'Exact', color: 'coral', points: rt.map((r) => [r.R, r.exact]) }, { name: 'Greedy', color: 'tanger', points: rt.map((r) => [r.R, r.greedy]) }]}
            x={{ label: 'Scraps', show: (v) => fmt(v) }} y={{ label: 'Seconds', log: true, show: (v) => (v >= 1 ? `${fmt(v)} s` : `${+(v * 1000).toPrecision(2)} ms`) }} />
          <LineChart title="How badly the trap fools greedy" note="Greedy's length divided by the best length. It creeps towards 2."
            series={[{ name: 'Greedy', color: 'tanger', points: trapRows.map((t) => [t.k, t.ratio]) }]} x={{ label: 'Size of the trap', show: (v) => fmt(v) }} y={{ label: 'Times the best', ticks: [1, 1.25, 1.5, 1.75, 2], show: (v) => fmt(v, 2) }} />
        </div>
      </section>

      <section style={{ display: 'grid', gap: 18 }}>
        <h2>The algorithms and the course</h2>
        <p className="lead">CS-251 Design and Analysis of Algorithms, SEECS NUST, Fall 2026. All written from scratch in Python.</p>
        <div className="scroll-x"><table className="tbl"><thead><tr><th>Algorithm</th><th>Course topic</th><th>Time</th><th>File</th></tr></thead>
          <tbody>{CHAPTERS.slice(1).flatMap((c) => c.code.map((r) => <tr key={c.id + r.fn}><td><a href={`#/${c.id}/1`}><b>{r.name}</b></a></td><td>{r.topic}</td><td>{r.cost}</td><td className="mono" style={{ fontSize: '0.85rem' }}>{r.file}</td></tr>))}</tbody></table></div>
        <p className="muted">n is genome length, m and L read length, R number of reads, w band width, V and E graph nodes and edges.</p>
      </section>

      <section style={{ display: 'grid', gap: 18 }}>
        <h2>Data and team</h2>
        <p className="lead">Genomes come from NCBI: NC_001422.1, NC_045512.2, NC_001416.1 and NC_000913.3. We simulate the reads ourselves, so the true place of every read is known and every score is exact.</p>
        <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>{CSV_FILES.map(([name, text]) => <button type="button" key={name} className="btn small" onClick={() => download(name, text)}><Icon name="down" />{name}</button>)}</div>
        <p>Made by <strong>Ali Safdar Saeed</strong>, <strong>M. Hamid Sarfraz</strong> and <strong>Saqib Mehmood</strong>.</p>
      </section>
    </main>
  )
}
