// Every benchmark number on the site is computed here from results/benchmarks/*.csv. None is typed in.
import assemblyCsv from '../../../results/benchmarks/assembly.csv?raw'
import ecoliCsv from '../../../results/benchmarks/ecoli_ambiguous_check.csv?raw'
import mappingCsv from '../../../results/benchmarks/mapping.csv?raw'
import worstCsv from '../../../results/benchmarks/mapping_worst_case.csv?raw'
import scsCsv from '../../../results/benchmarks/scs_exact.csv?raw'

export type Row = Record<string, string | number | null>
export function parseCsv(text: string): Row[] {
  const [head, ...lines] = text.trim().split(/\r?\n/).map((l) => l.split(','))
  return lines.map((cells) => Object.fromEntries(head.map((h, i) => {
    const v = cells[i]
    return [h, v === 'NA' || v === '' ? null : v !== undefined && !Number.isNaN(+v) ? +v : v]
  })))
}
const n = (r: Row, k: string) => r[k] as number
export const median = (xs: number[]) => {
  const s = [...xs].sort((a, b) => a - b), m = s.length >> 1
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2
}

export const CSV_FILES: [string, string][] = [
  ['mapping.csv', mappingCsv], ['mapping_worst_case.csv', worstCsv], ['ecoli_ambiguous_check.csv', ecoliCsv],
  ['assembly.csv', assemblyCsv], ['scs_exact.csv', scsCsv]]

export const mapping = parseCsv(mappingCsv).filter((r) => r.method !== 'index_build')
export const worst = parseCsv(worstCsv)
export const assembly = parseCsv(assemblyCsv)
export const scs = parseCsv(scsCsv)
const ecoli = parseCsv(ecoliCsv)

export const GENOMES = ['phix174', 'sarscov2', 'lambda', 'ecoli'] as const
export const GENOME_NAME: Record<string, string> = { phix174: 'phiX174', sarscov2: 'SARS-CoV-2', lambda: 'Lambda phage', ecoli: 'E. coli' }
export const GENOME_LENGTH: Record<string, number> = { phix174: 5386, sarscov2: 29903, lambda: 48502, ecoli: 4641652 }

const clean = mapping.filter((r) => r.indel_rate === 0)
export const correctAt = (method: string, error: number): Record<string, number> =>
  Object.fromEntries(clean.filter((r) => r.method === method && r.error_rate === error).map((r) => [r.genome, n(r, 'correct')]))

export const worstCase = (() => {
  const size = Math.max(...worst.map((r) => n(r, 'genome_length')))
  const get = (m: string) => n(worst.find((r) => r.genome_length === size && r.read_length === 100 && r.method === m)!, 'comparisons')
  const naive = get('naive'), kmp = get('kmp')
  return { size, naive, kmp, ratio: naive / kmp }
})()

/** How much more work naive does than KMP on real, error-free reads, per genome (0.07 = 7% more). */
export const naiveExtra = (() => {
  const ops = (m: string) => Object.fromEntries(clean.filter((r) => r.method === m && r.error_rate === 0).map((r) => [r.genome, n(r, 'total_ops')]))
  const a = ops('naive'), b = ops('kmp')
  return Object.keys(a).map((g) => a[g] / b[g] - 1)
})()

export const banded = (() => {
  const key = (r: Row) => [r.genome, r.error_rate, r.indel_rate].join()
  const band = new Map(mapping.filter((r) => r.method === 'seed_extend_banded').map((r) => [key(r), r]))
  const pairs = mapping.filter((r) => r.method === 'seed_extend').map((f) => [f, band.get(key(f))!] as const)
  const per = (r: Row) => n(r, 'total_ops') / n(r, 'n_reads')
  const speed = pairs.map(([f, b]) => n(f, 'seconds') / n(b, 'seconds'))
  const full = median(pairs.map(([f]) => per(f))), narrow = median(pairs.map(([, b]) => per(b)))
  return { full, narrow, ratio: full / narrow, speedMin: Math.min(...speed), speedMax: Math.max(...speed),
    same: pairs.every(([f, b]) => f.correct === b.correct), conditions: pairs.length }
})()

export const repeats = {
  sample: n(clean.find((r) => r.genome === 'ecoli' && r.method === 'seed_extend' && r.error_rate === 0)!, 'n_reads'),
  ambiguous: ecoli.filter((r) => r.outcome === 'ambiguous').length,
  matchCopies: ecoli.filter((r) => r.tied_positions === r.exact_copies).length,
}

export const minCount = ['phix174', 'sarscov2', 'lambda'].map((g) => {
  const at = (mc: number) => assembly.find((r) => r.genome === g && r.method === 'debruijn' && r.k === 31 && r.coverage === 30
    && r.error_rate === 0.01 && r.min_count === mc)!
  return { genome: g, two: n(at(2), 'n50'), three: n(at(3), 'n50'), gain: n(at(3), 'n50') / n(at(2), 'n50'),
    pieces2: n(at(2), 'n_contigs'), pieces3: n(at(3), 'n_contigs') }
})

export const scsRuntime = (kind = 'phix') => {
  const rows = scs.filter((r) => r.kind === kind)
  return [...new Set(rows.map((r) => n(r, 'R')))].sort((a, b) => a - b).map((R) => {
    const at = rows.filter((r) => r.R === R)
    return { R, exact: median(at.map((r) => n(r, 'exact_seconds'))), greedy: median(at.map((r) => n(r, 'greedy_seconds'))) }
  })
}
export const scsGrowth = (() => {
  const rt = scsRuntime(), at = (R: number) => rt.find((r) => r.R === R)!.exact
  return (at(20) / at(10)) ** (1 / 10)
})()
export const scsRatio = (kind: string) => {
  const r = scs.filter((x) => x.kind === kind).map((x) => n(x, 'ratio'))
  return { n: r.length, optimal: r.filter((x) => x === 1).length, mean: r.reduce((a, b) => a + b, 0) / r.length, worst: Math.max(...r) }
}
export const trapRows = scs.filter((r) => r.kind === 'adversarial').map((r) => ({ k: n(r, 'k'), ratio: n(r, 'ratio') })).sort((a, b) => a.k - b.k)
