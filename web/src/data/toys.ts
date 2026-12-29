const range = (n: number) => Array.from({ length: n }, (_, i) => i)

/** Longest proper suffix of a that is a prefix of b. Only for the hand puzzle; the real one is Python. */
export function overlap(a: string, b: string) {
  for (let n = Math.min(a.length, b.length) - 1; n > 0; n--) {
    let same = true
    for (let i = 0; i < n && same; i++) same = a[a.length - n + i] === b[i]
    if (same) return n
  }
  return 0
}

/** Reads of the toy genome, one every `step` letters and always the last, in a fixed shuffled order. */
export function toyReads(genome: string, len: number, typo?: [number, number], step = 1) {
  const end = genome.length - len
  const reads = range(end + 1).filter((i) => i % step === 0 || i === end).map((i) => genome.slice(i, i + len))
  if (typo) {
    const [r, p] = typo
    reads[r] = reads[r].slice(0, p) + (reads[r][p] === 'A' ? 'T' : 'A') + reads[r].slice(p + 1)
  }
  let s = 7
  const order = reads.map((_, i) => i)
  for (let i = order.length - 1; i > 0; i--) { s = (s * 16807) % 2147483647; const j = s % (i + 1);[order[i], order[j]] = [order[j], order[i]] }
  return { reads: order.map((i) => reads[i]), bad: typo ? order.indexOf(typo[0]) : -1 }
}
