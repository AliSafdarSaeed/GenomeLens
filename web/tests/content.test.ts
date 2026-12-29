import { execFileSync } from 'node:child_process'
import { existsSync, readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { overlap, toyReads } from '../src/data/toys'
import glossary from '../src/content/glossary.json'
import { banded, correctAt, minCount, naiveExtra, parseCsv, repeats, scsGrowth, scsRatio, trapRows, worstCase } from '../src/data/results'

describe('numbers shown on the site', () => {
  it('match the report', () => {
    expect([worstCase.size, worstCase.naive, worstCase.kmp]).toEqual([50000, 4990100, 100098])
    expect(banded.conditions).toBe(22)
    expect(banded.same).toBe(true)
    expect(banded.ratio).toBeCloseTo(5.7, 1)
    expect([banded.speedMin, banded.speedMax].map((x) => +x.toFixed(1))).toEqual([2.7, 4.2])
    expect(repeats).toEqual({ sample: 2000, ambiguous: 36, matchCopies: 36 })
    expect(minCount.map((m) => [m.two, m.three])).toEqual([[168, 2949], [193, 5299], [165, 7831]])
    expect(scsRatio('phix')).toMatchObject({ n: 290, optimal: 290 })
    expect(scsRatio('repeats')).toMatchObject({ n: 340, optimal: 234 })
    expect(scsGrowth).toBeGreaterThan(2)
    expect(Math.max(...trapRows.map((t) => t.ratio))).toBe(1.75)
    expect(Math.min(...naiveExtra)).toBeGreaterThan(0.05)
    expect(Math.max(...naiveExtra)).toBeLessThan(0.09)
    expect(correctAt('seed_extend', 0.05).ecoli).toBeCloseTo(0.9775, 4)
  })
  it('reads NA as missing', () => expect(parseCsv('a,b\n1,NA\n')).toEqual([{ a: 1, b: null }]))
})

describe('toy genomes behave as the text says', () => {
  const py = ['../.venv/Scripts/python.exe', '../.venv/bin/python'].find(existsSync) ?? 'python'
  const call = (name: string, args: object) => JSON.parse(execFileSync(py, ['-c', 'import sys; from genomelens.webapi import call_json; print(call_json(sys.argv[1], sys.argv[2]))', name, JSON.stringify(args)], { encoding: 'utf8', env: { ...process.env, PYTHONPATH: '../src' } }))
  const easy = 'ATGGCGTGCAATTCCGATCAG', short = 'CTTGACGATTACGATCCGTA', long = 'GTCCATGAGCTAGCTAGCTAGCATTGCA', loop = 'GTCCATGAGCTAGCTAGCATTGCA'
  const greedy = (g: string) => call('greedy', { reads: toyReads(g, 8, undefined, 2).reads, min_overlap: 4 }).contigs
  const graph = (g: string, min_count = 1, typo?: [number, number]) => call('debruijn', { reads: toyReads(g, 8, typo).reads, k: 4, min_count })
  it('greedy rebuilds the first two and fails on the long repeat', () => {
    expect(greedy(easy)).toEqual([easy])
    expect(greedy(short)).toEqual([short])
    expect(greedy(long)).not.toEqual([long])
  })
  it('the graph: plain is exact, a repeat forks, a loop comes out short', () => {
    expect(graph(easy).spelled).toBe(easy)
    expect(graph(short).start).toBeNull()
    expect(graph(loop).spelled.length).toBeLessThan(loop.length)
  })
  it('a typo breaks the graph and seeing words twice repairs it, minus the ends', () => {
    expect(graph(easy, 1, [6, 4]).contigs.length).toBeGreaterThan(1)
    expect(graph(easy, 2, [6, 4]).contigs).toEqual([easy.slice(1, -1)])
  })
})

it('the hand puzzle can be solved by taking the longest overlaps', () => {
  const g = 'ATGGCGTGCAATTCCGATCAG'
  let parts = [9, 0, 13, 4, 6].map((s) => g.slice(s, s + 8))
  while (parts.length > 1) {
    const [n, a, b] = parts.flatMap((x) => parts.filter((y) => y !== x).map((y): [number, string, string] => [overlap(x, y), x, y])).sort((p, q) => q[0] - p[0])[0]
    expect(n).toBeGreaterThanOrEqual(3)
    parts = [...parts.filter((p) => p !== a && p !== b), a + b.slice(n)]
  }
  expect(parts).toEqual([g])
})

it('"See the Python" finds every function it names', () => {
  const index = readFileSync('src/chapters/index.ts', 'utf8')
  const refs = [...index.matchAll(/file: '([^']+)', fn: '([^']+)'/g)]
  expect(refs.length).toBeGreaterThan(12)
  for (const [, file, fn] of refs) expect(readFileSync(`../src/genomelens/${file}`, 'utf8'), `${file} ${fn}`).toMatch(new RegExp(`^def ${fn}\\(`, 'm'))
})

it('site text has no long dashes and every glossary word has a meaning', () => {
  for (const d of Object.values(glossary)) { expect(d.length).toBeGreaterThan(20); expect(d).not.toMatch(/[\u2013\u2014]/) }
})
