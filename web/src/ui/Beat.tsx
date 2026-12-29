import type { ReactNode } from 'react'

/** One idea per screen: a few words on the left, the working thing on the right. */
export function Beat({ title, text, controls, takeaway, say, bar, children }: {
  title: string; text: ReactNode; controls?: ReactNode; takeaway?: ReactNode; say?: ReactNode; bar?: ReactNode; children: ReactNode
}) {
  return (
    <>
      <section className="words" aria-label="Explanation">
        <h1>{title}</h1>
        <div style={{ display: 'grid', gap: 10 }}>{text}</div>
        {controls && <div className="controls">{controls}</div>}
        {takeaway && <div className="takeaway">{takeaway}</div>}
      </section>
      <section className="stage" aria-label="Demonstration">
        {say && <div className="say" aria-live="polite">{say}</div>}
        <div className="stage-main">{children}</div>
        {bar && <div className="stage-bar">{bar}</div>}
      </section>
    </>
  )
}
