import { useEffect, useRef, useState, useSyncExternalStore } from 'react'

// The page address is passed as the worker's name, so it can find ./pyodide/ wherever the site is hosted.
const worker = new Worker(new URL('./worker.ts', import.meta.url), {
  type: 'module', name: document.baseURI.split('#')[0],
})

type Status = 'loading' | 'ready' | 'failed'
let status: Status = 'loading'
const listeners = new Set<() => void>()
const waiting = new Map<number, { resolve: (v: any) => void; reject: (e: Error) => void }>()
const cache = new Map<string, Promise<any>>()
let nextId = 0

worker.onmessage = (e) => {
  const d = e.data
  if ('ready' in d) {
    status = d.ready ? 'ready' : 'failed'
    if (!d.ready) console.error('Python failed to start:', d.error)
    listeners.forEach((l) => l())
    return
  }
  const w = waiting.get(d.id)
  waiting.delete(d.id)
  if (d.error) w?.reject(new Error(d.error))
  else w?.resolve(JSON.parse(d.result))
}

/** Call a function of src/genomelens/webapi.py. */
export function py<T>(name: string, args: Record<string, unknown> = {}): Promise<T> {
  return new Promise((resolve, reject) => {
    const id = nextId++
    waiting.set(id, { resolve, reject })
    worker.postMessage({ id, name, args })
  })
}

/** Same, remembering the answer. Every webapi function is repeatable, so this is safe. */
export function pyCached<T>(name: string, args: Record<string, unknown> = {}): Promise<T> {
  const key = name + JSON.stringify(args)
  if (!cache.has(key)) {
    const p = py<T>(name, args)
    p.catch(() => cache.delete(key))
    cache.set(key, p)
  }
  return cache.get(key)!
}

export const usePyStatus = () =>
  useSyncExternalStore((l) => (listeners.add(l), () => listeners.delete(l)), () => status)

/** Python result for the given arguments. Keeps the previous answer on screen while a new one is computed. */
export function usePy<T>(name: string, args: Record<string, unknown> | null) {
  const key = args && name + JSON.stringify(args)
  const [state, setState] = useState<{ key: string | null; data: T | null; error: string | null }>(
    { key: null, data: null, error: null })
  const latest = useRef(key)
  latest.current = key
  useEffect(() => {
    if (!args) return
    pyCached<T>(name, args).then(
      (data) => latest.current === key && setState({ key, data, error: null }),
      (e) => latest.current === key && setState({ key, data: null, error: String(e) }))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key])
  return { data: state.data, error: state.error, stale: state.key !== key }
}
