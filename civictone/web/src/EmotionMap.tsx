import {useState} from 'react'
import {scoreDomain,scoreTicks} from './ScorePlot'

export type MapPoint = {
  id: string
  label: string
  category: 'person' | 'event'
  valence: number
  arousal: number
  valenceCi: [number, number] | null
  arousalCi: [number, number] | null
  replies: number
}

const BLUE = '#6f8bff'
const CORAL = '#ff9e83'
const LEFT = 88
const RIGHT = 932
const TOP = 46
const BOTTOM = 438

type PlacedLabel = {id: string; x: number; y: number; anchor: 'start' | 'end'}

function placeLabels(points: MapPoint[], x: (value: number) => number, y: (value: number) => number): PlacedLabel[] {
  const placed: {left: number; right: number; top: number; bottom: number}[] = []
  const markers = points.map(point => ({id: point.id, x: x(point.valence), y: y(point.arousal)}))
  const labels: PlacedLabel[] = []
  for (const point of [...points].sort((a, b) => y(b.arousal) - y(a.arousal))) {
    const px = x(point.valence), py = y(point.arousal)
    const width = point.label.length * 7.3 + 6
    const sides: ('start' | 'end')[] = px < (LEFT + RIGHT) / 2 ? ['start', 'end'] : ['end', 'start']
    let choice: PlacedLabel | null = null
    for (const offset of [-16, 22, -34, 40, -52, 58, -70, 76, 4]) {
      for (const anchor of sides) {
        const lx = px + (anchor === 'start' ? 15 : -15)
        const ly = py + offset
        const box = {left: anchor === 'start' ? lx : lx - width, right: anchor === 'start' ? lx + width : lx,
          top: ly - 12, bottom: ly + 4}
        if (box.left < LEFT + 4 || box.right > RIGHT - 4 || box.top < TOP + 4 || box.bottom > BOTTOM - 4) continue
        if (placed.some(other => box.left < other.right + 5 && box.right + 5 > other.left && box.top < other.bottom + 5 && box.bottom + 5 > other.top)) continue
        if (markers.some(marker => marker.id !== point.id && marker.x > box.left - 8 && marker.x < box.right + 8 && marker.y > box.top - 8 && marker.y < box.bottom + 8)) continue
        choice = {id: point.id, x: lx, y: ly, anchor}
        placed.push(box)
        break
      }
      if (choice) break
    }
    if (!choice) {
      const anchor = sides[0]
      choice = {id: point.id, x: px + (anchor === 'start' ? 15 : -15), y: Math.max(TOP + 16, Math.min(BOTTOM - 4, py - 16)), anchor}
    }
    labels.push(choice)
  }
  return labels
}

export default function EmotionMap({points, globalMean}: {
  points: MapPoint[]
  globalMean: {valence: number | null; arousal: number | null}
}) {
  const [selectedId, setSelectedId] = useState<string | null>(null)
  if (!points.length) return <p>No subject matches this filter.</p>

  const xDomain = scoreDomain(points.flatMap(p => [p.valence, ...(p.valenceCi ?? [])]), .02, .12)
  const yDomain = scoreDomain(points.flatMap(p => [p.arousal, ...(p.arousalCi ?? [])]), .02, .12)
  const xTicks = scoreTicks(xDomain, .02)
  const yTicks = scoreTicks(yDomain, .02)
  const x = (value: number) => LEFT + (value - xDomain[0]) / (xDomain[1] - xDomain[0]) * (RIGHT - LEFT)
  const y = (value: number) => BOTTOM - (value - yDomain[0]) / (yDomain[1] - yDomain[0]) * (BOTTOM - TOP)
  const labels = placeLabels(points, x, y)
  const selected = points.find(p => p.id === selectedId) ?? points[0]
  const meanVisible = globalMean.valence !== null && globalMean.arousal !== null &&
    globalMean.valence >= xDomain[0] && globalMean.valence <= xDomain[1] &&
    globalMean.arousal >= yDomain[0] && globalMean.arousal <= yDomain[1]

  return <div className="emotion-map">
    <div className="emotion-map-scroll">
      <svg viewBox="0 0 960 550" aria-label="Political emotion map with numeric valence and arousal axes">
        <title>Mean lexical valence and arousal by political subject</title>
        <desc>Each marker is a subject mean. Blue circles represent people and coral diamonds represent events. Thin lines show separate 95 percent bootstrap intervals.</desc>
        {xTicks.map(tick => <g key={`x-${tick}`}><line x1={x(tick)} x2={x(tick)} y1={TOP} y2={BOTTOM} className="emotion-map-grid"/><text x={x(tick)} y={BOTTOM+29} textAnchor="middle" className="emotion-map-tick">{tick.toFixed(2)}</text></g>)}
        {yTicks.map(tick => <g key={`y-${tick}`}><line x1={LEFT} x2={RIGHT} y1={y(tick)} y2={y(tick)} className="emotion-map-grid"/><text x={LEFT-14} y={y(tick)+4} textAnchor="end" className="emotion-map-tick">{tick.toFixed(2)}</text></g>)}
        <line x1={LEFT} x2={RIGHT} y1={BOTTOM} y2={BOTTOM} className="emotion-map-axis-line"/>
        <line x1={LEFT} x2={LEFT} y1={TOP} y2={BOTTOM} className="emotion-map-axis-line"/>
        {meanVisible && <><line x1={x(globalMean.valence!)} x2={x(globalMean.valence!)} y1={TOP} y2={BOTTOM} className="emotion-map-mean"/><line x1={LEFT} x2={RIGHT} y1={y(globalMean.arousal!)} y2={y(globalMean.arousal!)} className="emotion-map-mean"/></>}
        {labels.map(label => {
          const point = points.find(item => item.id === label.id)!
          return <line key={`leader-${label.id}`} x1={x(point.valence)} y1={y(point.arousal)} x2={label.x} y2={label.y-5} className="emotion-map-leader"/>
        })}
        {points.map(point => {
          const px=x(point.valence), py=y(point.arousal), active=point.id===selected.id
          const color=point.category==='person'?BLUE:CORAL
          return <g key={point.id} className={`emotion-map-point${active?' is-active':''}`} role="button" tabIndex={0}
            aria-label={`${point.label}: valence ${point.valence.toFixed(3)}, arousal ${point.arousal.toFixed(3)}`}
            onClick={()=>setSelectedId(point.id)} onKeyDown={event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();setSelectedId(point.id)}}}>
            <title>{`${point.label}: valence ${point.valence.toFixed(3)}, arousal ${point.arousal.toFixed(3)}`}</title>
            {point.valenceCi && <><line x1={x(point.valenceCi[0])} x2={x(point.valenceCi[1])} y1={py} y2={py} stroke={color} className="emotion-map-ci"/><line x1={x(point.valenceCi[0])} x2={x(point.valenceCi[0])} y1={py-5} y2={py+5} stroke={color} className="emotion-map-ci"/><line x1={x(point.valenceCi[1])} x2={x(point.valenceCi[1])} y1={py-5} y2={py+5} stroke={color} className="emotion-map-ci"/></>}
            {point.arousalCi && <><line x1={px} x2={px} y1={y(point.arousalCi[0])} y2={y(point.arousalCi[1])} stroke={color} className="emotion-map-ci"/><line x1={px-5} x2={px+5} y1={y(point.arousalCi[0])} y2={y(point.arousalCi[0])} stroke={color} className="emotion-map-ci"/><line x1={px-5} x2={px+5} y1={y(point.arousalCi[1])} y2={y(point.arousalCi[1])} stroke={color} className="emotion-map-ci"/></>}
            <circle cx={px} cy={py} r={active?17:14} fill="transparent" className="emotion-map-hit"/>
            {point.category==='person'?<circle cx={px} cy={py} r={active?8:6} fill={color} stroke="#14233c" strokeWidth="2"/>:<path d={`M ${px} ${py-8} L ${px+8} ${py} L ${px} ${py+8} L ${px-8} ${py} Z`} fill={color} stroke="#14233c" strokeWidth="2"/>}
            {active&&<circle cx={px} cy={py} r="12" fill="none" stroke="#f2f5ff" strokeWidth="1.5"/>}
          </g>
        })}
        {labels.map(label => {
          const point = points.find(item => item.id === label.id)!
          const active = point.id === selected.id
          return <g key={`label-${label.id}`} className="emotion-map-label" onClick={() => setSelectedId(point.id)}>
            <text x={label.x} y={label.y} textAnchor={label.anchor} className={active?'is-active':''} data-map-label={point.id}>{point.label}</text>
          </g>
        })}
        <text x={(LEFT+RIGHT)/2} y="514" textAnchor="middle" className="emotion-map-title">Mean valence · 0 = negative, 1 = positive</text>
        <text x="24" y={(TOP+BOTTOM)/2} textAnchor="middle" transform={`rotate(-90 24 ${(TOP+BOTTOM)/2})`} className="emotion-map-title">Mean arousal · 0 = calm, 1 = intense</text>
      </svg>
    </div>
    <div className="emotion-map-detail"><strong>{selected.label}</strong><span>{selected.replies} replies · valence {selected.valence.toFixed(3)}{selected.valenceCi?` (95% CI ${selected.valenceCi[0].toFixed(3)}–${selected.valenceCi[1].toFixed(3)})`:''} · arousal {selected.arousal.toFixed(3)}{selected.arousalCi?` (95% CI ${selected.arousalCi[0].toFixed(3)}–${selected.arousalCi[1].toFixed(3)})`:''}</span></div>
    <div className="emotion-map-list" aria-label="Select a subject on the map">{points.map(point=><button type="button" key={point.id} aria-pressed={selected.id===point.id} onClick={()=>setSelectedId(point.id)}><i className={point.category} aria-hidden="true"/>{point.label}</button>)}</div>
    <p className="scoreplot-caption">Axes zoom to the filtered data. Grid values are NRC lexicon scores, not percentages. Dashed lines show the all-subject mean when it falls within the view.</p>
  </div>
}
