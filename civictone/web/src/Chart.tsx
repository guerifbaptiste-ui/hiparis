import { useEffect, useRef, useState } from 'react'
import type { Data, Layout } from 'plotly.js'

export default function Chart({ traces, layout, label }: {
  traces: Data[]; layout: Partial<Layout>; label: string
}) {
  const root = useRef<HTMLDivElement>(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    const element = root.current
    if (!element) return
    let active = true
    let purge: (() => void) | undefined
    void import('plotly.js-basic-dist-min').then(({ default: plotly }) => {
      if (!active) return
      purge = () => { plotly.purge(element) }
      return plotly.react(element, traces, layout, {
        responsive: true, displaylogo: false, displayModeBar: false,
      })
    }).catch(() => { if (active) setFailed(true) })
    return () => { active = false; purge?.() }
  }, [traces, layout])
  return failed ? <p>Chart unavailable.</p>
    : <div ref={root} aria-label={label} role="img" className="plot" />
}
