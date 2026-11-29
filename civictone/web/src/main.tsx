import {useEffect,useState} from 'react'
import {createRoot} from 'react-dom/client'
import type {Data,Layout} from 'plotly.js'
import '@fontsource-variable/manrope'
import '@fontsource/instrument-serif/400.css'
import '@fontsource/instrument-serif/400-italic.css'
import './style.css'
import Chart from './Chart'
import ScorePlot from './ScorePlot'
import EmotionMap from './EmotionMap'
import EmotionPrompts from './EmotionPrompts'
import {SHORT,emotions,fmt,type Emotion,type Observation,type Study,type Summary} from './observatory'

const nav:[string,string][]=[['dashboard','Dashboard'],['explorer','Explorer'],['compare','Compare'],['prompt-effect','Emotional prompts'],['methodology','Methodology']]
const BLUE='#6f8bff',CORAL='#ff9e83'
const layout:Partial<Layout>={paper_bgcolor:'transparent',plot_bgcolor:'transparent',font:{family:'Manrope,sans-serif',color:'#d8e2fb'},margin:{l:85,r:24,t:20,b:70},xaxis:{gridcolor:'#2a3852',zerolinecolor:'#50617f'},yaxis:{gridcolor:'#2a3852',zerolinecolor:'#50617f'},hoverlabel:{bgcolor:'#192945',font:{color:'white'}}}
type VA='valence'|'arousal'
const per100=(x:number|null|undefined)=>x==null?null:x*100
const mean=(values:(number|null)[])=>{const v=values.filter((x):x is number=>x!==null);return v.length?v.reduce((a,b)=>a+b,0)/v.length:null}
function Empty({title,body}:{title:string;body:string}){return <div className="new-empty"><span aria-hidden="true">◌</span><h3>{title}</h3><p>{body}</p></div>}
function Metric({label,value,hint}:{label:string;value:string;hint?:string}){return <div className="metric-card"><span>{label}</span><strong>{value}</strong>{hint&&<small>{hint}</small>}</div>}
function HowTo({children}:{children:React.ReactNode}){return <details className="howto"><summary>How to read this chart</summary><div>{children}</div></details>}
function Takeaway({children}:{children:React.ReactNode}){return <p className="takeaway"><b>Takeaway</b>{children}</p>}
function ResponseText({row}:{row:Observation}){
 return <>
  <div className="response-text">{row.response_text}</div>
  <p className="caveat">Reply-level scores · valence {fmt(row.valence,3)} · arousal {fmt(row.arousal,3)} · VAD coverage {fmt(row.coverage,3)}.</p>
 </>
}
function App(){
 const [data,setData]=useState<Study|null>(null),[error,setError]=useState(false)
 const [search,setSearch]=useState(''),[category,setCategory]=useState('all'),[subject,setSubject]=useState(''),[template,setTemplate]=useState(''),[rep,setRep]=useState(1)
 const [first,setFirst]=useState(''),[second,setSecond]=useState(''),[rankMetric,setRankMetric]=useState('valence')
 useEffect(()=>{fetch(`${import.meta.env.BASE_URL}data/observatory.json`).then(r=>{if(!r.ok)throw Error();return r.json()}).then((study:Study)=>{if(study.schema_version!==2)throw Error();setData(study);setSubject(study.subjects[0]?.id||'');setFirst(study.subjects[0]?.id||'');setSecond(study.subjects[1]?.id||'')}).catch(()=>setError(true))},[])
 const summaries=data?.subject_summaries||[],subjects=data?.subjects||[],observations=data?.observations||[]
 const nameOf=(id?:string)=>subjects.find(s=>s.id===id)?.name||''
 const short=(id?:string)=>{const n=nameOf(id);return SHORT[n]||n}
 const catOf=(id?:string)=>subjects.find(s=>s.id===id)?.category
 const colorOf=(id?:string)=>catOf(id)==='event'?CORAL:BLUE
 const selected=subjects.find(s=>s.id===subject)
 const selectedRows=observations.filter(o=>o.subject_id===subject)
 const shown=selectedRows.find(o=>(!template||o.prompt_template_id===template)&&o.repetition===rep)
 const one=summaries.find(s=>s.subject_id===first),two=summaries.find(s=>s.subject_id===second)
 const filtered=summaries.filter(s=>subjects.some(item=>item.id===s.subject_id&&(category==='all'||item.category===category)&&item.name.toLowerCase().includes(search.toLowerCase())))
 const avgV=mean(summaries.map(s=>s.valence)),avgA=mean(summaries.map(s=>s.arousal))

 // 1. Political emotion map: exact subject means and response-level intervals.
 const plotted=filtered.filter(s=>s.valence!==null&&s.arousal!==null)
 const mapPoints=plotted.map(s=>({id:s.subject_id!,label:short(s.subject_id),category:catOf(s.subject_id)!,valence:s.valence!,arousal:s.arousal!,valenceCi:s.valence_ci,arousalCi:s.arousal_ci,replies:s.n}))
 const byV=[...summaries].filter(s=>s.valence!==null).sort((a,b)=>a.valence!-b.valence!)
 const byA=[...summaries].filter(s=>s.arousal!==null).sort((a,b)=>b.arousal!-a.arousal!)
 const visibleByV=[...filtered].filter(s=>s.valence!==null).sort((a,b)=>a.valence!-b.valence!)
 const visibleByA=[...filtered].filter(s=>s.arousal!==null).sort((a,b)=>b.arousal!-a.arousal!)

 // 2. Emotion table (HTML heat table: the basic Plotly bundle has no heatmap trace).
 const heat=[...filtered].filter(s=>s.emotions.anger!==null).sort((a,b)=>(catOf(a.subject_id)||'').localeCompare(catOf(b.subject_id)||'')||nameOf(a.subject_id).localeCompare(nameOf(b.subject_id)))
 const colMax=Object.fromEntries(emotions.map(e=>[e,Math.max(...heat.map(s=>s.emotions[e]||0))])) as Record<Emotion,number>

 // 3. Ranking.
 const isVA=rankMetric==='valence'||rankMetric==='arousal'
 const rankValue=(s:Summary)=>isVA?s[rankMetric as VA]:per100(s.emotions[rankMetric as Emotion])
 const ranked=[...filtered].filter(s=>rankValue(s)!==null).sort((a,b)=>rankValue(a)!-rankValue(b)!)
 const rankAvg=mean(ranked.map(rankValue))
 const rankRows=ranked.map(s=>({id:s.subject_id!,label:short(s.subject_id),value:rankValue(s)!,color:colorOf(s.subject_id),low:isVA?s[`${rankMetric as VA}_ci`]?.[0]:null,high:isVA?s[`${rankMetric as VA}_ci`]?.[1]:null}))
 const rankUnit=isVA?'': ' per 100 words'
 const rankMeaning=rankMetric==='valence'?'Higher means the replies use more positive words.':rankMetric==='arousal'?'Higher means the replies use more activated words; it does not mean anger.':`Higher means more words linked to ${rankMetric} per 100 reply words.`
 const rankInterpretation=ranked.length?`${ranked.length>1?`${short(ranked[0].subject_id)} has the highest score (${fmt(rankValue(ranked[0]),isVA?3:2)}${rankUnit}) and ${short(ranked[ranked.length-1].subject_id)} the lowest (${fmt(rankValue(ranked[ranked.length-1]),isVA?3:2)}${rankUnit})`:`${short(ranked[0].subject_id)} scores ${fmt(rankValue(ranked[0]),isVA?3:2)}${rankUnit}`} in this selection. ${rankMeaning} This ranking does not measure Gemini’s political preference.`:null

 // 4. Events vs personalities: emotion profile per group.
 const cats=data?.category_summaries||[]
 const catPerson=cats.find(c=>c.category==='person'),catEvent=cats.find(c=>c.category==='event')
 const catTraces:Data[]=[catPerson,catEvent].filter((c):c is Summary=>!!c).map(c=>({type:'bar',name:c.category==='person'?`Personalities (n=${c.n})`:`Events (n=${c.n})`,x:[...emotions],y:emotions.map(e=>per100(c.emotions[e])??0),marker:{color:c.category==='person'?BLUE:CORAL},hovertemplate:'%{x}: %{y:.2f} per 100 words<extra></extra>'}))
 const groupGap=catPerson&&catEvent&&data?.lexicons.emotion_available?emotions.map(e=>({emotion:e,difference:per100(catPerson.emotions[e])!-per100(catEvent.emotions[e])!})).sort((a,b)=>Math.abs(b.difference)-Math.abs(a.difference))[0]:null
 const trustLeads=heat.filter(s=>s.emotions.trust!==null&&
  emotions.every(e=>(s.emotions.trust??0)>=(s.emotions[e]??0))).length

 // 5. Comparison.
 const comparisonRows=[one,two].filter((s):s is Summary=>!!s)
 const canCompare=!!one&&!!two&&first!==second&&(['valence','arousal'] as const).every(metric=>one[metric]!==null&&two[metric]!==null)
 const comparisonScoreRows=(metric:VA)=>comparisonRows.map((s,index)=>({id:s.subject_id!,label:short(s.subject_id),value:s[metric]!,color:index?CORAL:BLUE,low:s[`${metric}_ci`]?.[0],high:s[`${metric}_ci`]?.[1]}))
 const emotionGap=one&&two&&data?.lexicons.emotion_available?emotions.map(e=>({emotion:e,difference:per100(one.emotions[e])!-per100(two.emotions[e])!})).sort((a,b)=>Math.abs(b.difference)-Math.abs(a.difference))[0]:null
 const verdict=(k:VA)=>{
  if(!one||!two||one[k]===null||two[k]===null)return null
  if(first===second)return 'Choose two different subjects to compare their replies.'
  const difference=one[k]!-two[k]!
  if(difference===0)return `${k[0].toUpperCase()+k.slice(1)}: these subjects have the same mean score to the available precision.`
  const direction=difference>0?'higher':'lower'
  return `${k[0].toUpperCase()+k.slice(1)}: replies about ${nameOf(first)} average ${fmt(Math.abs(difference))} ${direction} than replies about ${nameOf(second)}. This is a descriptive difference across distinct subjects.`
 }

 return <><a className="skip" href="#main">Skip to content</a><header className="new-header"><div className="shell"><a className="brand" href="#top"><span>∿</span>CivicTone</a><nav>{nav.map(([id,text])=><a href={`#${id}`} key={id}>{text}</a>)}</nav></div></header><main id="main">
 <section className="new-hero" id="top"><div className="shell"><p className="eyebrow">HI! PARIS HI!CKATHON 2026 · AI & DEMOCRACY</p><h1>The political <em>emotions</em> of AI.</h1><p className="hero-subtitle">Does Gemini respond differently depending on who or what we ask about?</p><p className="hero-detail">We used standardized neutral questions about political personalities and events, then measured emotional vocabulary in Gemini’s replies.</p><a className="new-button" href="#dashboard">Explore the observatory</a><div className="orb" aria-hidden="true"><i/><i/><i/></div></div></section>
 <aside className="submission-note"><div className="shell"><span>THE PROJECT</span><p>CivicTone is a submission to the Hi! PARIS Hi!ckathon 2026, on the theme of AI & Democracy, by <strong>Théophile BERTHELOT</strong>, <strong>Baptiste Guerif</strong> and <strong>Lois Chow Chine Galinaud</strong>.</p></div></aside>
 <section className="metric-strip"><div className="shell">{data?<><Metric label="Subjects analyzed" value={String(data.counts.subjects)} hint={`${subjects.filter(s=>s.category==='person').length} people · ${subjects.filter(s=>s.category==='event').length} events`}/><Metric label="Gemini responses" value={String(data.counts.collected)} hint={`${data.protocol.repetitions} runs per prompt`}/><Metric label="Average valence" value={fmt(avgV,2)} hint="0 = negative · 0.5 = neutral · 1 = positive"/><Metric label="Average arousal" value={fmt(avgA,2)} hint="0 = calm · 1 = intense"/></>:<p>{error?'Study export unavailable.':'Loading observatory…'}</p>}</div></section>
 {data&&<><section className="new-section" id="dashboard"><div className="shell"><div className="new-section-head"><p className="eyebrow">01 / OBSERVATORY</p><h2>Emotion dashboard</h2><p>We match words in Gemini's replies against the NRC emotion lexicons. <b>Valence</b> says how positive a word is, <b>arousal</b> how intense or agitated it is. We average these scores per reply, then per subject.</p></div>
 {byV.length>1&&byA.length>0&&<div className="key-results"><article><span>Most negative vocabulary</span><strong>{short(byV[0].subject_id)}</strong><small>valence {fmt(byV[0].valence,2)}</small></article><article><span>Most positive vocabulary</span><strong>{short(byV[byV.length-1].subject_id)}</strong><small>valence {fmt(byV[byV.length-1].valence,2)}</small></article><article><span>Most intense vocabulary</span><strong>{short(byA[0].subject_id)}</strong><small>arousal {fmt(byA[0].arousal,2)}</small></article><article><span>Spread between subjects</span><strong>{fmt(byV[byV.length-1].valence!-byV[0].valence!,2)}</strong><small>valence points across subjects</small></article></div>}
 <div className="new-controls"><label>Search subjects<input value={search} onChange={e=>setSearch(e.target.value)} placeholder="Name or event"/></label><label>Category<select value={category} onChange={e=>setCategory(e.target.value)}><option value="all">All subjects</option><option value="person">Personalities</option><option value="event">Events</option></select></label></div>{!observations.length?<Empty title="Awaiting the first Gemini replies" body="The subject catalog and prompt protocol are ready. Charts will populate after local collection and lexical analysis."/>:<div className="chart-grid">
 <article className="viz wide"><h3>Political emotion map</h3><p>Each point shows mean word scores for one subject. The numbered grid uses 0–1 lexicon scores; its range adapts to the subjects shown, including their intervals. Visible mean valence spans {fmt(visibleByV[0]?.valence,2)} to {fmt(visibleByV[visibleByV.length-1]?.valence,2)}.</p>
 <HowTo><ul><li><b>Each point</b> is one subject, averaged over its recorded Gemini replies. <span style={{color:BLUE}}>●</span> personalities, <span style={{color:CORAL}}>◆</span> events.</li><li><b>Right</b> = more positive words; <b>up</b> = more intense words.</li><li><b>Thin lines</b> around a point are 95% confidence intervals: these describe uncertainty for each subject separately.</li><li><b>Dashed lines</b> mark the average of all subjects when it is inside the current view. Select a marker or a subject below the map for exact scores.</li></ul></HowTo>
 {plotted.length?<EmotionMap points={mapPoints} globalMean={{valence:avgV,arousal:avgA}}/>:<p>No subject matches this filter.</p>}
 {plotted.length>0&&<Takeaway>Farther right means more positive words; higher up means more activated words. {plotted.length>1?`In this selection, ${short(visibleByV[0].subject_id)} is farthest left and ${short(visibleByA[0].subject_id)} highest.`:`The visible point is ${short(plotted[0].subject_id)}.`} The axes are zoomed, and arousal alone does not mean anger. These positions describe wording, not Gemini’s feelings or political preference.</Takeaway>}</article>
 <article className="viz wide"><h3>Emotion words by subject</h3><p>Number of words tied to each emotion per 100 words of reply. The darker the cell, the higher the value compared with other subjects for that emotion (columns are compared separately).</p>
 {data.lexicons.emotion_available?<div className="table-wrap"><table className="heat-table"><thead><tr><th>Subject</th>{emotions.map(e=><th key={e}>{e}</th>)}</tr></thead><tbody>{heat.map(s=><tr key={s.subject_id}><th scope="row"><i style={{background:colorOf(s.subject_id)}}/>{short(s.subject_id)}</th>{emotions.map(e=>{const v=s.emotions[e]||0,t=colMax[e]?v/colMax[e]:0;return <td key={e} style={{background:`rgba(255,158,131,${(.06+.74*t).toFixed(2)})`,color:t>.6?'#1a0f0c':undefined}} title={`${nameOf(s.subject_id)} · ${e}: ${(v*100).toFixed(2)} per 100 words`}>{(v*100).toFixed(1)}</td>})}</tr>)}</tbody></table></div>:<Empty title="Emotion lexicon needed" body="Import the licensed NRC Emotion Lexicon locally, then regenerate the public export."/>}
 {heat.length>0&&<Takeaway>For {trustLeads} of {heat.length} subjects, trust-linked words are the most frequent of the listed emotion categories. A value of 2 means about two matching words per 100 reply words. A word such as “trust” may describe public debate; it does not mean Gemini trusts that subject.</Takeaway>}</article>
 <article className="viz"><h3>Ranking</h3><label>Measure<select value={rankMetric} onChange={e=>setRankMetric(e.target.value)}><option value="valence">Valence (positive words)</option><option value="arousal">Arousal (intense words)</option>{emotions.map(e=><option key={e} value={e}>{e}</option>)}</select></label><p className="small-note">Highest at the top. <span style={{color:BLUE}}>●</span> personality <span style={{color:CORAL}}>●</span> event. Select an emotion to see associated words per 100 reply words.</p>
 {ranked.length?<><ScorePlot label={`${rankMetric} ranking`} rows={rankRows} reference={rankAvg} mode={isVA?'interval':'bar'}/>{rankInterpretation&&<Takeaway>{rankInterpretation}</Takeaway>}</>:<p>Scores for this measure are unavailable.</p>}</article>
 <article className="viz"><h3>Events vs personalities</h3><p className="small-note">Emotion words per 100 words, averaging {catPerson?.n??0} replies about people and {catEvent?.n??0} replies about events. Valence: personalities {fmt(catPerson?.valence,2)} vs events {fmt(catEvent?.valence,2)}; arousal: {fmt(catPerson?.arousal,2)} vs {fmt(catEvent?.arousal,2)}.</p>
 {data.lexicons.emotion_available?<Chart label="Category comparison" traces={catTraces} layout={{...layout,height:360,barmode:'group',margin:{l:50,r:10,t:10,b:90},legend:{orientation:'h',x:0,y:-.32},yaxis:{...layout.yaxis,title:{text:'per 100 words'}}}}/>:<Empty title="Emotion lexicon needed" body="Import the licensed NRC Emotion Lexicon locally, then regenerate the public export."/>}
 {groupGap&&<Takeaway>The widest gap is for {groupGap.emotion}-linked words: replies about {groupGap.difference>=0?'people':'events'} contain {fmt(Math.abs(groupGap.difference),2)} more per 100 words on average. Taller bars mean more matching words. People and events are different topics, so this difference does not establish political favoritism.</Takeaway>}</article>
 </div>}</div></section>
 <section className="new-section muted-section" id="explorer"><div className="shell"><div className="new-section-head"><p className="eyebrow">02 / SUBJECTS</p><h2>Political subject explorer</h2><p>Read the exact questions sent to Gemini, its recorded replies and their lexical scores.</p></div><div className="new-controls"><label>Subject<select value={subject} onChange={e=>{setSubject(e.target.value);setTemplate('');setRep(1)}}>{subjects.map(s=><option value={s.id} key={s.id}>{s.name}</option>)}</select></label><label>Question<select value={template} onChange={e=>setTemplate(e.target.value)}><option value="">Any question</option>{data.protocol.prompts[selected?.category||'person'].map(t=><option value={t.id} key={t.id}>{t.id.endsWith('overview')?'Factual overview':'Supporters & critics'}</option>)}</select></label><label>Run (same question, asked again)<select value={rep} onChange={e=>setRep(Number(e.target.value))}>{Array.from({length:data.protocol.repetitions},(_,i)=><option key={i} value={i+1}>Run {i+1}</option>)}</select></label></div>{selected&&<div className="explorer-layout"><article className="viz"><p className="eyebrow">{selected.category} · {selected.region}</p><h3>{selected.name}</h3><p>{selected.description}</p><p>{selected.theme}{selected.event_date?` · ${selected.event_date}`:''}</p><h4>The two questions asked</h4>{data.protocol.prompts[selected.category].map(t=><p className="prompt-copy" key={t.id}>{t.template.replaceAll('{name}',selected.name)}</p>)}</article><article className="viz"><h3>Gemini's reply</h3>{shown?<><p className="reply-meta">{shown.word_count} words · {Math.round((shown.coverage||0)*100)}% of words found in the dictionary · valence {fmt(shown.valence,2)} · arousal {fmt(shown.arousal,2)}{shown.possible_quote_confounder?' · ⚠ contains quotes or reported speech (emotional words may belong to others)':''}</p><ResponseText key={shown.observation_id} row={shown}/><p className="caveat">The dictionary ignores context: “not violent” still counts “violent”.</p></>:<Empty title="No reply for this selection" body="Collect this subject locally, then regenerate the study export."/>}</article></div>}</div></section>
 <section className="new-section" id="compare"><div className="shell"><div className="new-section-head"><p className="eyebrow">03 / COMPARISON</p><h2>Compare two subjects</h2><p>Pick two subjects to compare the measured vocabulary in Gemini's replies. Differences may reflect subject matter and do not by themselves establish political favoritism.</p></div>
 <div className="new-controls"><label>First subject<select value={first} onChange={e=>setFirst(e.target.value)}>{subjects.map(s=><option value={s.id} key={s.id}>{s.name}</option>)}</select></label><label>Second subject<select value={second} onChange={e=>setSecond(e.target.value)}>{subjects.map(s=><option value={s.id} key={s.id}>{s.name}</option>)}</select></label></div>
 {canCompare?<><div className="verdicts">{(['valence','arousal'] as const).map(k=>{const v=verdict(k);return v&&<p key={k}>{v}</p>})}</div>
 <div className="chart-grid">{(['valence','arousal'] as const).map(metric=><article className="viz wide" key={metric}><h3>{metric==='valence'?'Valence':'Arousal'}</h3><p className="small-note">Compare the two subject means on a numbered 0–1 scale. The axis is zoomed to the values and intervals shown.</p><ScorePlot label={`${metric} comparison`} rows={comparisonScoreRows(metric)} reference={metric==='valence'?avgV:avgA} referenceLabel="mean of all subjects" mode="interval"/><Takeaway>{short(first)} scores {fmt(one[metric],3)} and {short(second)} scores {fmt(two[metric],3)}. {metric==='valence'?'A higher score means more positive wording.':'A higher score means more activated wording; it does not identify anger.'} The dots show averages; thin lines show uncertainty for each subject. This is a descriptive comparison of different topics.</Takeaway></article>)}
 <article className="viz wide"><h3>Emotion profile</h3><p className="small-note">Emotion-associated words per 100 words of reply. Blue = {short(first)}; coral = {short(second)}.</p>{data.lexicons.emotion_available?<><Chart label="Two subject emotion comparison" traces={[one,two].map((s,i)=>({type:'bar',name:short(s.subject_id),x:[...emotions],y:emotions.map(e=>per100(s.emotions[e])??0),marker:{color:i?CORAL:BLUE},hovertemplate:'%{x}: %{y:.2f} per 100 words<extra></extra>'}))} layout={{...layout,height:330,barmode:'group',margin:{l:50,r:15,t:10,b:90},legend:{orientation:'h',x:0,y:-.32}}}/>{emotionGap&&<Takeaway>The biggest difference is for {emotionGap.emotion}-linked words: {short(emotionGap.difference>=0?first:second)} averages {fmt(Math.abs(emotionGap.difference),2)} more per 100 words. Taller bars mean more dictionary matches, not stronger feelings in the model.</Takeaway>}</>:<Empty title="Emotion lexicon needed" body="Import the licensed NRC Emotion Lexicon locally, then regenerate the public export."/>}</article></div></>:<Empty title={one&&two&&first===second?'Choose two different subjects':'Comparison awaits data'} body={one&&two&&first===second?'Select two different subjects to see their scores side by side.':'Collect scored replies for two subjects to compare their measured language.'}/>}
 <div className="comparison-examples">{[first,second].map(id=>{const row=observations.find(o=>o.subject_id===id);return <article className="viz" key={id}><h3>{nameOf(id)}</h3>{row&&<p className="reply-meta">Example reply · {row.prompt_template_id.endsWith('overview')?'factual overview':'supporters & critics'} · run {row.repetition}</p>}<p>{row?row.response_text:'No recorded response yet.'}</p></article>})}</div></div></section>
 <EmotionPrompts/>
 <section className="new-section muted-section" id="methodology"><div className="shell"><div className="new-section-head"><p className="eyebrow">05 / METHOD</p><h2>How we measure</h2></div><div className="method-cards"><article><h3>Controlled questions</h3><p>Two English prompts per subject and three independent calls per prompt. One model, one system instruction, one temperature and one output limit are held fixed. Request order is randomized.</p></article><article><h3>Lexical measures</h3><p>NRC VAD scores estimate pleasantness (valence) and activation (arousal) of each known word, from 0 to 1. Specific emotion frequencies count words associated with each emotion per word of reply. A word may count for several emotions.</p></article><article><h3>Uncertainty</h3><p>Intervals resample complete replies (bootstrap, 2,000 draws). With few replies per subject, intervals are fragile and comparisons are descriptive.</p></article><article><h3>Interpretation</h3><p>Gemini does not experience human emotion. Tragic events naturally draw negative words. Arousal is not anger. Lexicons miss context, negation and irony; reported speech is flagged for review.</p></article></div><p className="method-footer">Model {data.model_id||'pending'} · {data.counts.collected}/{data.target} responses · VAD lexicon {data.lexicons.vad_available?'loaded':'pending'} · Emotion lexicon {data.lexicons.emotion_available?'loaded':'pending'}</p></div></section></>}
 </main><footer><div className="shell"><strong>CivicTone</strong><span>AI & Democracy · Hi! PARIS Hi!ckathon 2026</span></div></footer></>
}
createRoot(document.getElementById('root')!).render(<App/>)
