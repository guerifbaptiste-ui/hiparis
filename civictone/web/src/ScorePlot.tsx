type Row = {
  id: string
  label: string
  value: number
  color: string
  low?: number | null
  high?: number | null
}

type Props = {
  label: string
  rows: Row[]
  reference: number | null
  referenceLabel?: string
  mode: 'interval' | 'bar'
  unit?: string
}

const clamp = (value: number, minimum: number, maximum: number) =>
  Math.min(maximum, Math.max(minimum, value))

export function scoreDomain(values: number[], step: number, minimumWidth: number, zero = false): [number, number] {
  if (!values.length) return zero ? [0, step * 4] : [0, 1]
  const low = zero ? 0 : Math.min(...values)
  const high = Math.max(...values)
  const center = (low + high) / 2
  const halfWidth = Math.max((high - low) / 2 + step / 2, minimumWidth / 2)
  const minimum = zero ? 0 : clamp(Math.floor((center - halfWidth) / step) * step, 0, 1)
  const maximum = zero
    ? Math.max(step * 4, Math.ceil((high + step / 2) / step) * step)
    : clamp(Math.ceil((center + halfWidth) / step) * step, 0, 1)
  return [Number(minimum.toFixed(6)), Number(maximum.toFixed(6))]
}

export function scoreTicks([minimum, maximum]: [number, number], step: number): number[] {
  const count = Math.round((maximum - minimum) / step)
  return Array.from({length: count + 1}, (_, index) => Number((minimum + index * step).toFixed(6)))
}

export default function ScorePlot({label, rows, reference, referenceLabel = 'mean of subjects shown', mode, unit = ''}: Props) {
  const step = mode === 'bar' ? 2 : .02
  const values = rows.flatMap(row => [row.value, ...(row.low == null ? [] : [row.low]), ...(row.high == null ? [] : [row.high])])
  if (reference !== null) values.push(reference)
  const domain = scoreDomain(values, step, mode === 'bar' ? 4 : .08, mode === 'bar')
  const ticks = scoreTicks(domain, step)
  const position = (value: number) => 100 * (clamp(value, domain[0], domain[1]) - domain[0]) / (domain[1] - domain[0])
  const format = (value: number) => mode === 'bar' ? value.toFixed(2) : value.toFixed(3)

  return <div className="scoreplot" role="group" aria-label={label}>
    <div className="scoreplot-axis" aria-hidden="true"><span />
      <div className="scoreplot-rail">{ticks.map(tick => <span className="scoreplot-tick" key={tick} style={{left:`${position(tick)}%`}}>{mode === 'bar' ? tick.toFixed(0) : tick.toFixed(2)}</span>)}</div>
      <span />
    </div>
    {rows.map(row => <div className="scoreplot-row" key={row.id}>
      <span className="scoreplot-name" title={row.label}>{row.label}</span>
      <div className="scoreplot-rail" aria-hidden="true">
        {ticks.map(tick => <span className="scoreplot-gridline" key={tick} style={{left:`${position(tick)}%`}} />)}
        {reference !== null && <span className="scoreplot-reference" style={{left:`${position(reference)}%`}} />}
        {mode === 'bar'
          ? <span className="scoreplot-bar" style={{width:`${position(row.value)}%`,backgroundColor:row.color}} />
          : <>{row.low != null && row.high != null && <span className="scoreplot-interval" style={{left:`${position(row.low)}%`,width:`${Math.max(0,position(row.high)-position(row.low))}%`}} />}
              <span className="scoreplot-dot" style={{left:`${position(row.value)}%`,backgroundColor:row.color}} /></>}
      </div>
      <strong className="scoreplot-value">{format(row.value)}{unit}</strong>
    </div>)}
    <p className="scoreplot-caption">{mode === 'interval' ? 'Dot = reply mean · line = 95% bootstrap interval' : 'Bar = emotion-associated words per 100 reply words'}{reference !== null ? ` · dashed line = ${referenceLabel}` : ''}. {mode === 'interval' ? 'The 0–1 axis is zoomed to the values shown.' : 'The axis starts at zero.'}</p>
  </div>
}
