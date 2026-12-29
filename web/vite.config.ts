import { cpSync, mkdirSync } from 'node:fs'
import { defineConfig, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'

// The Python runtime is served from our own site, so the demo works without internet.
function pyodideFiles(): Plugin {
  const files = ['pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json']
  return {
    name: 'pyodide-files',
    config() {
      mkdirSync('public/pyodide', { recursive: true })
      for (const f of files) cpSync(`node_modules/pyodide/${f}`, `public/pyodide/${f}`)
    },
  }
}

export default defineConfig({
  base: './', // works at any address, including a GitHub Pages subfolder
  plugins: [pyodideFiles(), react()],
  server: { fs: { allow: ['..'] } }, // the Python source, genomes and CSVs live in the repo root
  worker: { format: 'es' },
  build: { chunkSizeWarningLimit: 900 },
})
