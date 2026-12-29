// A letter key with real sides: the top face is turned, and the walls it exposes are drawn under it.
type P = [number, number]
const ARC = 8

function roundedSquare(s: number, r: number): P[] {
  const h = s / 2 - r
  const corners: P[] = [[h, -h], [h, h], [-h, h], [-h, -h]]
  return corners.flatMap(([cx, cy], c) => Array.from({ length: ARC + 1 }, (_, i): P => {
    const a = -Math.PI / 2 + c * (Math.PI / 2) + (i / ARC) * (Math.PI / 2)
    return [cx + r * Math.cos(a), cy + r * Math.sin(a)]
  }))
}

function hull(points: P[]): P[] {
  const p = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1])
  const turn = (o: P, a: P, b: P) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
  const half = (list: P[]) => list.reduce<P[]>((h, q) => {
    while (h.length > 1 && turn(h[h.length - 2], h[h.length - 1], q) <= 0) h.pop()
    return [...h, q]
  }, []).slice(0, -1)
  return [...half(p), ...half([...p].reverse())]
}

const d = (pts: P[]) => 'M' + pts.map(([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`).join('L') + 'Z'

export function Keycap({ letter, color, side, size = 96, angle = 14 }:
  { letter: string; color: string; side: [string, string]; size?: number; angle?: number }) {
  const s = 100, depth = 34
  const rad = (angle * Math.PI) / 180
  const spin = ([x, y]: P): P => [x * Math.cos(rad) - y * Math.sin(rad), (x * Math.sin(rad) + y * Math.cos(rad)) * 0.93]
  const top = roundedSquare(s, 24).map(spin)
  const base = roundedSquare(s * 1.2, 24).map(spin).map(([x, y]): P => [x, y + depth])
  // The wall facing sideways: right edge when turned clockwise, left edge otherwise.
  const from = (angle > 0 ? 0 : 2) * (ARC + 1) + ARC / 2
  const wall = [...top.slice(from, from + ARC + 2), ...base.slice(from, from + ARC + 2).reverse()]
  const id = `k${letter}${angle}${side[0].slice(1)}`
  return (
    <svg width={size} height={size * 1.12} viewBox="-86 -78 172 192" aria-hidden="true">
      <defs><linearGradient id={id} x1="0" y1="0" x2="0" y2="1"><stop offset="0.1" stopColor={side[0]} /><stop offset="0.95" stopColor={side[1]} /></linearGradient></defs>
      <path d={d(hull([...top, ...base]))} fill="#0b0c10" stroke="#0b0c10" strokeWidth="4" strokeLinejoin="round" />
      <path d={d(wall)} fill={`url(#${id})`} stroke="#0b0c10" strokeWidth="3" strokeLinejoin="round" />
      <path d={d(top)} fill={color} stroke="#0b0c10" strokeWidth="4" strokeLinejoin="round" />
      <text transform={`rotate(${angle}) scale(1 .95)`} textAnchor="middle" y="17" fontFamily="var(--display)" fontWeight="600" fontSize="48" fill="#0b0c10">{letter}</text>
    </svg>
  )
}

export const CAPS: Record<string, { color: string; side: [string, string] }> = {
  A: { color: '#12b870', side: ['#c6e94a', '#1b8fe0'] },
  C: { color: '#36a3ff', side: ['#7be08d', '#2f63e8'] },
  G: { color: '#ffd52e', side: ['#ff9a3d', '#ff5fa2'] },
  T: { color: '#ff7a1a', side: ['#ffc52e', '#a678f7'] },
}
