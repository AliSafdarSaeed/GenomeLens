import { MotionConfig } from 'motion/react'
import { lazy, Suspense, useEffect, useState, useSyncExternalStore, type ReactNode } from 'react'
import { CHAPTERS, type CodeRef } from './chapters'
import glossary from './content/glossary.json'
import { Home } from './Home'
import { usePyStatus } from './py/client'
import { Btn, css, Icon, Waiting } from './ui/kit'

const Results = lazy(() => import('./Results'))
const Code = lazy(() => import('./ui/Code'))

const subscribe = (f: () => void) => { addEventListener('hashchange', f); return () => removeEventListener('hashchange', f) }
const useHash = () => useSyncExternalStore(subscribe, () => location.hash)
const go = (to: string) => { location.hash = to }

function Drawer({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  useEffect(() => {
    const before = document.activeElement as HTMLElement | null
    const esc = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    addEventListener('keydown', esc)
    return () => { removeEventListener('keydown', esc); before?.focus() }
  }, [onClose])
  return (
    <>
      <div className="drawer-back" onClick={onClose} />
      <aside className="drawer" role="dialog" aria-modal="true" aria-label={title}>
        <header><h2>{title}</h2><button type="button" className="icon-btn" onClick={onClose} aria-label="Close" autoFocus><Icon name="close" /></button></header>
        <div className="body">{children}</div>
      </aside>
    </>
  )
}

function Glossary() {
  const [q, setQ] = useState('')
  const hits = Object.entries(glossary).filter(([w, d]) => (w + d).toLowerCase().includes(q.toLowerCase())).sort((a, b) => a[0].localeCompare(b[0], 'en', { sensitivity: 'base' }))
  return (
    <>
      <input className="text-in" style={{ textTransform: 'none', fontFamily: 'var(--body)' }} placeholder="Search the words" aria-label="Search the words" value={q} onChange={(e) => setQ(e.target.value)} />
      {hits.map(([w, d]) => <div key={w}><h3 style={{ fontSize: '1.1rem' }}>{w}</h3><p style={{ color: 'var(--ink-2)' }}>{d}</p></div>)}
      {!hits.length && <p>No word matches "{q}".</p>}
    </>
  )
}

export function App() {
  const [, id = '', beatText = '1'] = useHash().split('/')
  const chapterAt = CHAPTERS.findIndex((c) => c.id === id)
  const chapter = CHAPTERS[chapterAt]
  const beat = chapter ? Math.min(chapter.beats.length, Math.max(1, +beatText || 1)) : 0
  const status = usePyStatus()
  const [open, setOpen] = useState<'words' | 'code' | null>(null)
  const [present, setPresent] = useState(false)

  const prev = !chapter ? '#/' : beat > 1 ? `#/${id}/${beat - 1}` : chapterAt > 0 ? `#/${CHAPTERS[chapterAt - 1].id}/${CHAPTERS[chapterAt - 1].beats.length}` : '#/'
  const next = !chapter ? '' : beat < chapter.beats.length ? `#/${id}/${beat + 1}` : chapterAt < CHAPTERS.length - 1 ? `#/${CHAPTERS[chapterAt + 1].id}/1` : '#/results'

  useEffect(() => { scrollTo(0, 0); setOpen(null) }, [id, beat])
  useEffect(() => { document.documentElement.classList.toggle('present', present) }, [present])
  // Esc leaves full screen, so it should leave presenter mode too
  useEffect(() => {
    const left = () => { if (!document.fullscreenElement) setPresent(false) }
    document.addEventListener('fullscreenchange', left)
    return () => document.removeEventListener('fullscreenchange', left)
  }, [])
  useEffect(() => {
    if (!chapter) return
    const key = (e: KeyboardEvent) => {
      if (open || e.altKey || e.ctrlKey || e.metaKey || (e.target as HTMLElement).tagName === 'INPUT') return
      if (e.key === 'ArrowRight' || e.key === 'PageDown') { e.preventDefault(); go(next) }
      if (e.key === 'ArrowLeft' || e.key === 'PageUp') { e.preventDefault(); go(prev) }
    }
    addEventListener('keydown', key)
    return () => removeEventListener('keydown', key)
  }, [chapter, next, prev, open])

  const togglePresent = () => {
    setPresent(!present)
    if (!present) document.documentElement.requestFullscreen?.().catch(() => {})
    else if (document.fullscreenElement) document.exitFullscreen()
  }
  const View = chapter?.beats[beat - 1]
  return (
    <MotionConfig reducedMotion="user">
      <header className="top">
        <a className="brand" href="#/" aria-label="GenomeLens, start"><img src="./icon.svg" alt="" /><span>GenomeLens</span></a>
        <nav className="tabs" aria-label="Chapters">
          {CHAPTERS.map((c, i) => (
            <a key={c.id} href={`#/${c.id}/1`} title={c.tab} aria-label={c.tab} aria-current={c === chapter ? 'page' : undefined} style={css({ '--c': `var(--${c.color})` })}
              className={`tab ${c === chapter ? 'on' : ''} ${i < chapterAt || id === 'results' ? 'seen' : ''}`}><i>{i + 1}</i><span>{c.tab}</span></a>
          ))}
          <a href="#/results" title="Results" aria-label="Results" aria-current={id === 'results' ? 'page' : undefined} style={css({ '--c': 'var(--lilac)' })} className={`tab ${id === 'results' ? 'on' : ''}`}><i>=</i><span>Results</span></a>
        </nav>
        <div className="top-tools">
          <button type="button" className="icon-btn" onClick={() => setOpen('words')} aria-label="Glossary" title="Glossary"><Icon name="book" /></button>
          <button type="button" className="icon-btn hide-s" aria-pressed={present} onClick={togglePresent} aria-label="Presenter mode" title="Presenter mode: larger text, full screen"><Icon name="screen" /></button>
        </div>
      </header>

      {status === 'failed' && <div className="say" role="alert" style={{ background: 'var(--coral)' }}>Python could not start in this browser, so the live demos will not run. Try the latest Chrome, Edge or Firefox. The results page still works.</div>}

      {chapter && View ? (
        <div style={css({ '--c': `var(--${chapter.color})` })}>
          <main className="beat" key={`${id}/${beat}`}><View /></main>
          <footer className="foot">
            <Btn onClick={() => go(prev)}><Icon name="back" /><span className="hide-s">Back</span></Btn>
            <button type="button" className="icon-btn" onClick={() => setOpen('code')}><Icon name="code" /><span className="hide-s">See the Python</span></button>
            <nav className="dots" aria-label={`Steps in ${chapter.title}`}>
              {chapter.beats.map((_, i) => <button type="button" key={i} aria-label={`Step ${i + 1} of ${chapter.beats.length}`} aria-current={i + 1 === beat ? 'step' : undefined} className={`dot ${i + 1 === beat ? 'on' : i + 1 < beat ? 'past' : ''}`} onClick={() => go(`#/${id}/${i + 1}`)}><i /></button>)}
            </nav>
            <Btn color={chapter.color} onClick={() => go(next)}>{beat < chapter.beats.length ? 'Next' : <><span className="hide-s">{CHAPTERS[chapterAt + 1]?.title ?? 'See the results'}</span><span className="only-s">Next</span></>}<Icon name="next" /></Btn>
          </footer>
        </div>
      ) : id === 'results' ? <Suspense fallback={<div className="page"><Waiting what="Loading results" /></div>}><Results /></Suspense> : <Home />}

      {open === 'words' && <Drawer title="Every word, in plain language" onClose={() => setOpen(null)}><Glossary /></Drawer>}
      {open === 'code' && chapter && <Drawer title="The code that is running" onClose={() => setOpen(null)}><Suspense fallback={<Waiting what="Loading the source" />}><Code refs={chapter.code as CodeRef[]} /></Suspense></Drawer>}
    </MotionConfig>
  )
}
