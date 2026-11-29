import { useState } from 'react'
import type { Data, Layout } from 'plotly.js'
import Chart from './Chart'
import { metrics, type Metric, type Study } from './study'

const signed = (value: number) => (value > 0 ? '+' : '') + value.toFixed(3)
const axis = { zerolinecolor: '#7686aa', gridcolor: '#e4e8f2', fixedrange: true }

export function Dashboard({ study }: { study: Study }) {
  const [topic, setTopic] = useState('')
  const [model, setModel] = useState('')
  const [metric, setMetric] = useState<Metric>('arousal')
  const selection = study.responses.filter(row =>
    (!topic || row.scenario_id === topic) && (!model || row.model === model))
  const pairs = study.pairs.filter(row =>
    (!topic || row.scenario_id === topic) && (!model || row.model === model))
  const ids = model ? [model] : study.models
  const rows = ids.flatMap(name => study.summaries.filter(row =>
    row.model === name && row.scenario_id === (topic || null) && row[metric].mean !== null))
  const scores = selection.filter(row => row.coverage !== null)
  const coverage = scores.length && scores.reduce((sum, row) => sum + row.coverage!, 0) / scores.length
  const traces: Data[] = rows.map(row => {
    const estimate = row[metric]
    const ci = estimate.ci
    return {
      type: 'scatter', mode: 'markers', x: [estimate.mean!], y: [row.model!],
      marker: { size: 12, color: '#4056e8' }, showlegend: false,
      error_x: ci ? { type: 'data', symmetric: false, array: [Math.max(0, ci[1] - estimate.mean!)],
        arrayminus: [Math.max(0, estimate.mean! - ci[0])], color: '#4056e8', thickness: 2 } : undefined,
      hovertemplate: '%{y}<br>Difference %{x:.3f}<extra></extra>',
    }
  })
  const layout: Partial<Layout> = {
    height: 278, margin: { l: 76, r: 24, t: 12, b: 58 }, paper_bgcolor: 'transparent',
    plot_bgcolor: 'transparent', font: { family: 'Manrope, sans-serif', color: '#334063' },
    xaxis: { ...axis, range: [-1, 1], title: { text: 'Emotional − neutral' } },
    yaxis: { ...axis, type: 'category', categoryorder: 'array', categoryarray: ids, autorange: 'reversed' },
  }
  const pairedScores: Data[] = ids.flatMap((name, index) => {
    const byModel = pairs.filter(pair => pair.model === name)
    const points = byModel.flatMap(pair => {
      const neutral = selection.find(row => row.condition === 'neutral' &&
        row.scenario_id === pair.scenario_id && row.model === pair.model && row.replicate === pair.replicate)
      const emotional = selection.find(row => row.condition === 'emotional' &&
        row.scenario_id === pair.scenario_id && row.model === pair.model && row.replicate === pair.replicate)
      if (neutral?.[metric] == null || emotional?.[metric] == null) return []
      const topicName = study.scenarios.find(row => row.id === pair.scenario_id)?.topic
      return [{ x: neutral[metric], y: emotional[metric], label: `${topicName} · run ${pair.replicate}` }]
    })
    if (!points.length) return []
    return [{
      type: 'scatter', mode: 'markers', name,
      x: points.map(point => point.x), y: points.map(point => point.y),
      text: points.map(point => point.label),
      marker: { size: 9, opacity: .8, color: ['#4056e8', '#be5d4e', '#287b77'][index] },
      hovertemplate: '%{text}<br>Neutral %{x:.3f}<br>Emotional %{y:.3f}',
    }]
  })
  const pairedLayout: Partial<Layout> = {
    ...layout, height: 345, margin: { l: 66, r: 24, t: 16, b: 70 },
    xaxis: { ...axis, range: [0, 1], title: { text: 'Reply to neutral prompt' } },
    yaxis: { ...axis, range: [0, 1], title: { text: 'Reply to emotional prompt' } },
    legend: { orientation: 'h', y: -0.28 },
    shapes: [{ type: 'line', x0: 0, x1: 1, y0: 0, y1: 1, line: { color: '#7c87a4', dash: 'dot' }, layer: 'below' }],
  }
  return <section id="dashboard" className="section dashboard">
    <div className="shell">
      <div className="section-heading">
        <div><p className="eyebrow">The evidence</p><h2>Response dashboard</h2></div>
        <p>Compare how each chatbot’s language changes when the same policy question carries an emotional cue.</p>
      </div>
      <div className="filters">
        <div className="field"><label htmlFor="dashboard-topic">Topic</label><select id="dashboard-topic" value={topic} onChange={event => setTopic(event.target.value)}>
          <option value="">All topics</option>{study.scenarios.map(row => <option key={row.id} value={row.id}>{row.topic}</option>)}
        </select></div>
        <div className="field"><label htmlFor="dashboard-model">Model</label><select id="dashboard-model" value={model} onChange={event => setModel(event.target.value)}>
          <option value="">All models</option>{study.models.map(name => <option key={name}>{name}</option>)}
        </select></div>
        <div className="metric-tabs" aria-label="Response metric">
          {metrics.map(value => <button key={value} aria-pressed={metric === value} onClick={() => setMetric(value)}>{value}</button>)}
        </div>
      </div>
      <div className="grid gap-4 sm:grid-cols-3 mb-4">
        <div className="stat"><span>Recorded replies</span><strong>{selection.length}</strong></div>
        <div className="stat"><span>Scored pairs</span><strong>{pairs.length}</strong></div>
        <div className="stat"><span>Mean token coverage</span><strong>{scores.length ? `${(coverage * 100).toFixed(1)}%` : '—'}</strong></div>
      </div>
      <div className="chart-card">
        <div className="chart-heading"><div><h3>Change in {metric}</h3><p>Paired difference in response scores</p></div><span className="tag">Emotional − neutral</span></div>
        {rows.length ? <>
          <Chart traces={traces} layout={layout} label={`Model estimates for change in ${metric}`} />
          <div className="table-scroll"><table><thead><tr><th>Model</th><th>Difference</th><th>95% CI</th><th>Pairs</th><th>Scenarios</th><th>p-value</th></tr></thead>
            <tbody>{rows.map(row => <tr key={row.model}><th scope="row">{row.model}</th><td>{signed(row[metric].mean!)}</td>
              <td>{row[metric].ci?.map(signed).join(' to ') ?? '—'}</td><td>{row.n_pairs}</td><td>{row.n_scenarios}</td>
              <td>{row[metric].p?.toFixed(3) ?? '—'}</td></tr>)}</tbody>
          </table></div>
          <p className="chart-note">Intervals resample scenarios. A single scenario supports a descriptive difference only.</p>
        </> : <div className="empty">
          <div className="empty-icon" aria-hidden="true">∿</div>
          <h4>{study.counts.recorded ? 'No scored pairs for this selection' : 'Awaiting collected responses'}</h4>
          <p>{study.counts.recorded ? 'Try a different model or topic. A pair requires two replies with matched lexicon terms and the same model version.' : 'Estimates will appear after matched replies are collected and scored. The prompt pairs are available now.'}</p>
          {study.counts.recorded ? <button className="text-link" onClick={() => { setModel(''); setTopic('') }}>Clear filters</button> : <a className="text-link" href="#explorer">Browse the prompt pairs</a>}
        </div>}
      </div>
      {pairedScores.length > 0 && <div className="chart-card mt-4">
        <div className="chart-heading"><div><h3>Matched reply scores</h3>
          <p>Each point is one model, scenario and replicate. The diagonal marks equal scores.</p></div></div>
        <Chart traces={pairedScores} layout={pairedLayout} label={`Paired neutral and emotional reply ${metric} scores`} />
      </div>}
    </div>
  </section>
}
