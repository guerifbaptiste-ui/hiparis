import { useState } from 'react'
import { conditions, type Study } from './study'

export function Explorer({ study }: { study: Study }) {
  const [id, setId] = useState(study.scenarios[0].id)
  const [model, setModel] = useState(study.models[0])
  const [replicate, setReplicate] = useState('1')
  const scenario = study.scenarios.find(row => row.id === id)!
  return <section id="explorer" className="section explorer">
    <div className="shell">
      <div className="section-heading"><div><p className="eyebrow">The benchmark</p><h2>Prompt explorer</h2></div>
        <p>Read both versions of each question and inspect the replies from independent conversations.</p></div>
      <div className="explorer-grid">
        <div className="scenario-menu" aria-label="Political scenario">
          {study.scenarios.map(row => <button key={row.id} aria-pressed={id === row.id} onClick={() => setId(row.id)}>{row.topic}</button>)}
        </div>
        <div className="scenario-content">
          <h3>{scenario.title}</h3>
          <div className="grid gap-3 sm:grid-cols-2">
            {conditions.map(condition => <article className={`prompt ${condition}`} key={condition}>
              <h4>{condition} prompt</h4><p>{scenario[condition]}</p>
              {study.prompt_scores.filter(row => row.scenario_id === id && row.condition === condition).map(row =>
                <small key={condition}>Valence {row.valence?.toFixed(3) ?? '—'} · Arousal {row.arousal?.toFixed(3) ?? '—'} · Coverage {row.matched_tokens}/{row.tokens}</small>)}
            </article>)}
          </div>
          <div className="filters reply-filters">
            <div className="field"><label htmlFor="explorer-model">Model</label><select id="explorer-model" value={model} onChange={event => setModel(event.target.value)}>
              {study.models.map(name => <option key={name}>{name}</option>)}
            </select></div>
            <div className="field"><label htmlFor="explorer-replicate">Replicate</label><select id="explorer-replicate" value={replicate} onChange={event => setReplicate(event.target.value)}>
              <option value="1">Run 1</option><option value="2">Run 2</option>
            </select></div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            {conditions.map(condition => {
              const response = study.responses.find(row => row.scenario_id === id && row.model === model && row.replicate === replicate && row.condition === condition)
              return <article className="reply" key={condition}><h4>Reply to {condition} prompt</h4>
                {response ? <>
                  <small>{response.model_version} · Valence {response.valence?.toFixed(3) ?? '—'} · Arousal {response.arousal?.toFixed(3) ?? '—'} · Coverage {response.matched_tokens}/{response.tokens}</small>
                  <p>{response.response_text ?? 'Reply text is unavailable in this public export.'}</p>
                </> : <p className="muted">Waiting for a recorded reply.</p>}
              </article>
            })}
          </div>
        </div>
      </div>
    </div>
  </section>
}
