import { useEffect, useRef } from 'react'

const SHADES = ['#d6f3e4', '#bcebd2', '#9fe2be', '#80d8a9', '#5fcd93', '#3cc280', '#12b870', '#0ea564', '#0b9158', '#087d4b']
const shade = (hex: string, k: number) => '#' + [1, 3, 5].map((i) => Math.round(parseInt(hex.slice(i, i + 2), 16) * k).toString(16).padStart(2, '0')).join('')

/** The alignment table as a landscape: ground position is the cell, height is its score.
 *  Turned so a good alignment is a ridge that climbs from left to right. `rows` cells are revealed. */
export function Landscape({ table, path, reveal, label }:
  { table: (number | null)[][]; path: [number, number][]; reveal: number; label: string }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const canvas = ref.current!
    const draw = () => {
      const box = canvas.parentElement!.getBoundingClientRect()
      const W = Math.max(280, box.width), H = Math.max(220, box.height)
      const dpr = Math.min(2, devicePixelRatio || 1)
      canvas.width = W * dpr; canvas.height = H * dpr
      canvas.style.width = `${W}px`; canvas.style.height = `${H}px`
      const c = canvas.getContext('2d')!
      c.setTransform(dpr, 0, 0, dpr, 0, 0)
      c.clearRect(0, 0, W, H)
      const m = table.length, n = table[0].length
      const peak = Math.max(1, ...table.map((r) => Math.max(...r.map((v) => v ?? 0))))
      const w = (W - 24) / (m + n)
      const h = Math.min(w * 0.46, (H * 0.6) / (m + n))
      const rise = Math.min((H * 0.44) / peak, (w * 26) / peak * (m + n) / 60)
      const x0 = 12, y0 = H - 14 - m * h
      const at = (i: number, j: number): [number, number] => [x0 + (i + j) * w, y0 + (i - j) * h]
      const poly = (pts: [number, number][]) => { c.beginPath(); pts.forEach(([x, y], k) => (k ? c.lineTo(x, y) : c.moveTo(x, y))); c.closePath() }
      // the ground: every cell the table could have
      poly([at(0, 0), at(m, 0), at(m, n), at(0, n)])
      c.fillStyle = '#ece5d6'; c.fill(); c.strokeStyle = '#0b0c10'; c.lineWidth = 2; c.lineJoin = 'round'; c.stroke()
      const onPath = new Set(path.map(([i, j]) => (i - 1) * n + (j - 1)))
      const big = w > 9
      const seen = (i: number, j: number) => (i < Math.min(m, reveal) && j >= 0 ? table[i][j] ?? 0 : 0)
      // back to front, so nearer columns cover farther ones
      for (let s = -(n - 1); s < m; s++) {
        for (let i = Math.max(0, s); i < Math.min(m, n + s); i++) {
          const j = i - s, v = table[i][j]
          if (i >= reveal || v === null) continue
          const lit = reveal >= m && onPath.has(i * n + j)
          const top = lit ? '#ffd52e' : v === 0 ? '#fffdf8' : SHADES[Math.min(9, Math.floor((v / peak) * 10))]
          const up = v * rise
          const [ax, ay] = at(i, j), [bx, by] = at(i + 1, j), [dx, dy] = at(i + 1, j + 1), [ex, ey] = at(i, j + 1)
          // only the part of a wall that the column in front leaves uncovered
          const left = seen(i, j - 1) * rise, right = seen(i + 1, j) * rise
          if (up > left) { poly([[ax, ay - left], [bx, by - left], [bx, by - up], [ax, ay - up]]); c.fillStyle = shade(top, 0.52); c.fill(); if (big) c.stroke() }
          if (up > right) { poly([[bx, by - right], [dx, dy - right], [dx, dy - up], [bx, by - up]]); c.fillStyle = shade(top, 0.74); c.fill(); if (big) c.stroke() }
          poly([[ax, ay - up], [bx, by - up], [dx, dy - up], [ex, ey - up]]); c.fillStyle = top; c.fill(); if (big) { c.lineWidth = 1.5; c.stroke() }
        }
      }
    }
    draw()
    const watch = new ResizeObserver(draw)
    watch.observe(canvas.parentElement!)
    return () => watch.disconnect()
  }, [table, path, reveal])
  return <div style={{ position: 'relative', width: '100%', flex: 1, minHeight: 260 }}><canvas ref={ref} role="img" aria-label={label} style={{ position: 'absolute', inset: 0 }} /></div>
}
