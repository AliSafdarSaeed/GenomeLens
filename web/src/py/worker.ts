/// <reference lib="webworker" />
// Runs the project's own Python package inside the browser. The .py files are
// imported straight from src/genomelens, so there is only one copy of each algorithm.
import phix from '../../../data/raw/phix174.fasta?raw'
import sarsUrl from '../../../data/raw/sarscov2.fasta?url'

const sources = import.meta.glob<string>(
  ['../../../src/genomelens/**/*.py', '!**/plots.py'], { query: '?raw', import: 'default', eager: true })

type Py = { runPython(code: string): any; FS: any; globals: any }
let call: (name: string, args: string) => string

const ready = (async () => {
  const base = new URL('pyodide/', (self as any).name || self.location.href).href
  const { loadPyodide } = await import(/* @vite-ignore */ `${base}pyodide.mjs`)
  const py: Py = await loadPyodide({ indexURL: base })
  for (const [path, code] of Object.entries(sources)) {
    const target = '/lib/' + path.slice(path.indexOf('genomelens/'))
    py.FS.mkdirTree(target.slice(0, target.lastIndexOf('/')))
    py.FS.writeFile(target, code)
  }
  py.runPython('import sys; sys.path.insert(0, "/lib")\nfrom genomelens.webapi import call_json')
  call = py.globals.get('call_json')
  call('set_genome', JSON.stringify({ name: 'phix174', fasta: phix }))
})()

let sars: Promise<void> | null = null
const needSars = () => (sars ??= fetch(new URL(sarsUrl, (self as any).name || self.location.href))
  .then((r) => r.text())
  .then((fasta) => { call('set_genome', JSON.stringify({ name: 'sarscov2', fasta })) }))

ready.then(() => postMessage({ ready: true }), (e) => postMessage({ ready: false, error: String(e) }))

self.onmessage = async (e: MessageEvent) => {
  const { id, name, args } = e.data
  try {
    await ready
    if (args.genome === 'sarscov2') await needSars()
    postMessage({ id, result: call(name, JSON.stringify(args)) })
  } catch (err) {
    postMessage({ id, error: String(err) })
  }
}
