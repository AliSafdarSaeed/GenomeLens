import { py } from './py/client'
const t0 = performance.now()
const log = (s: string) => { document.body.append(Object.assign(document.createElement('pre'), { textContent: s })) }
;(async () => {
  const a = await py<any>('align', { a: 'ACGT', b: 'AGT' }); log(`first answer ${Math.round(performance.now() - t0)} ms ` + JSON.stringify(a))
  for (const genome of ['phix174', 'sarscov2']) {
    const batch = await py<any>('reads', { genome, n: 100, sub: 0.02 })
    for (const method of ['naive', 'kmp', 'seed', 'banded']) {
      const r = await py<any>('map_reads', { genome, batch, method }); log(`${genome} ${method} 100 reads: ${r.seconds.toFixed(2)} s`)
    }
    for (const method of ['greedy', 'debruijn']) {
      const t = performance.now(); const r = await py<any>('assemble', { genome, coverage: 30, sub: 0.01, method })
      log(`${genome} ${method} 30x: ${r.seconds.toFixed(2)} s, total ${Math.round(performance.now() - t)} ms, ${r.n_contigs} contigs`)
    }
  }
  const t = performance.now(); await py('scs_race', { r: 12 }); log(`scs 12: ${Math.round(performance.now() - t)} ms`)
  log('done')
})()
