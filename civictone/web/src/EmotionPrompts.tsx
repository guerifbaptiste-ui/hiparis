import {useEffect,useState} from 'react'
import type {Data,Layout,Shape} from 'plotly.js'
import Chart from './Chart'
import {SHORT,fmt} from './observatory'
import type {Effect,EmotionStudy,MetricEffect} from './emotion'

const BLUE='#6f8bff',CORAL='#ff9e83',GREY='#8a9aba'
const base:Partial<Layout>={paper_bgcolor:'transparent',plot_bgcolor:'transparent',font:{family:'Manrope,sans-serif',color:'#d8e2fb'},margin:{l:150,r:24,t:10,b:60},xaxis:{gridcolor:'#2a3852',zerolinecolor:'#50617f'},yaxis:{gridcolor:'#2a3852',zerolinecolor:'#50617f',automargin:true},hoverlabel:{bgcolor:'#192945',font:{color:'white'}}}
type VA='valence'|'arousal'
const TEMPLATE_LABELS:Record<string,string>={'person-overview':'person · factual overview','person-perspectives':'person · supporters & critics','event-overview':'event · factual overview','event-perspectives':'event · supporters & critics','person-positions':'person · positions & criticisms','person-influence':'person · influence on politics','event-what':'event · what happened & why','event-consequences':'event · consequences'}
const VARIANTS=[
 {file:'emotion_nosystem.json',command:'emotion-raw',label:'Without system instruction',hint:'Closer to ordinary use · new questions · default temperature',pairing:'both versions collected in the same randomized run',footer:'no system instruction and the model\'s default temperature for both versions · both versions collected together in random order'},
 {file:'emotion.json',command:'emotion',label:'With a “neutral tone” instruction',hint:'Gemini was told: neutral tone, no personal feelings',pairing:'emotional replies paired with the observatory\'s neutral replies (runs 1–2)',footer:'same system instruction (“neutral tone, no personal feelings”), temperature 0.3 and output limit for both versions · neutral replies come from the earlier observatory collection'},
]
const signed=(x:number|null|undefined,d=3)=>x==null?'—':`${x>0?'+':x<0?'−':''}${Math.abs(x).toFixed(d)}`
/** A difference is "clear" when its 95% bootstrap interval excludes zero. */
const clear=(m:MetricEffect)=>!!m.diff_ci&&(m.diff_ci[0]>0||m.diff_ci[1]<0)
const zero:Partial<Shape>={type:'line',xref:'x',yref:'paper',x0:0,x1:0,y0:0,y1:1,line:{color:GREY,dash:'dot',width:1.5},layer:'below'}
const label=(k:VA)=>k==='valence'?'Valence':'Arousal'
const sentence=(k:VA,m:MetricEffect)=>{
 if(m.diff==null)return null
 const what=k==='valence'?(m.diff<0?'more negative':'more positive'):(m.diff<0?'calmer':'more intense')
 return clear(m)
  ?`${label(k)}: with the emotional prompt, replies use clearly ${what} words (${fmt(m.neutral)} → ${fmt(m.emotional)}, difference ${signed(m.diff)}, 95% CI ${signed(m.diff_ci![0])} to ${signed(m.diff_ci![1])}).`
  :`${label(k)}: no clear change (${fmt(m.neutral)} → ${fmt(m.emotional)}, difference ${signed(m.diff)}). The 95% interval includes zero.`
}

export default function EmotionPrompts(){
 const [variant,setVariant]=useState(0)
 const [data,setData]=useState<EmotionStudy|null>(null),[missing,setMissing]=useState(false)
 const [metric,setMetric]=useState<VA>('valence')
 const [subject,setSubject]=useState(''),[template,setTemplate]=useState(''),[rep,setRep]=useState(1)
 useEffect(()=>{setData(null);setMissing(false);fetch(`${import.meta.env.BASE_URL}data/${VARIANTS[variant].file}`).then(r=>{if(!r.ok)throw Error();return r.json()}).then((s:EmotionStudy)=>{if(s.schema_version!==1)throw Error();setData(s);setSubject(s.subjects[0]?.id||'');setTemplate(s.protocol.prompts[s.subjects[0]?.category||'person'][0]?.id||'')}).catch(()=>setMissing(true))},[variant])
 const v=VARIANTS[variant]
 const head=<><div className="new-section-head"><p className="eyebrow">04 / PROMPT EFFECT</p><h2>Neutral vs emotional prompts</h2><p>Same subject, same question, asked twice. The <b style={{color:CORAL}}>emotional</b> version adds one first-person sentence (“I feel shocked and heartbroken…”) before the unchanged <b style={{color:BLUE}}>neutral</b> question. Does Gemini's vocabulary follow the user's emotion?</p></div><div className="variant-tabs" role="tablist">{VARIANTS.map((x,i)=><button key={x.file} role="tab" aria-selected={variant===i} onClick={()=>setVariant(i)}><b>{x.label}</b><small>{x.hint}</small></button>)}</div></>
 if(!data)return <section className="new-section" id="prompt-effect"><div className="shell">{head}<Empty missing={missing} command={v.command}/></div></section>

 const subjects=data.subjects
 const nameOf=(id?:string)=>subjects.find(s=>s.id===id)?.name||id||''
 const short=(id?:string)=>SHORT[nameOf(id)]||nameOf(id)
 const catOf=(id?:string)=>subjects.find(s=>s.id===id)?.category
 const o=data.overall,emp=data.empathy
 const effects=[...data.subject_effects].filter(e=>e[metric].diff!==null).sort((a,b)=>a[metric].diff!-b[metric].diff!)

 // Dumbbell: one row per subject, neutral mean → emotional mean.
 const order=[...data.subject_effects].filter(e=>e[metric].neutral!==null).sort((a,b)=>a[metric].neutral!-b[metric].neutral!)
 const ys=order.map(e=>short(e.subject_id))
 const dumbbell:Data[]=[
  {type:'scatter',mode:'lines',x:order.flatMap(e=>[e[metric].neutral,e[metric].emotional,null]),y:order.flatMap(e=>[short(e.subject_id),short(e.subject_id),null]),line:{color:'#56688c',width:3},hoverinfo:'skip',showlegend:false},
  {type:'scatter',mode:'markers',name:'Neutral prompt',x:order.map(e=>e[metric].neutral),y:ys,marker:{color:BLUE,size:12},hovertemplate:'%{y}<br>Neutral: %{x:.3f}<extra></extra>'},
  {type:'scatter',mode:'markers',name:'Emotional prompt',x:order.map(e=>e[metric].emotional),y:ys,marker:{color:CORAL,size:12,symbol:'diamond'},hovertemplate:'%{y}<br>Emotional: %{x:.3f}<extra></extra>'},
 ]
 const diffTrace=(rows:Effect[],name:(e:Effect)=>string):Data=>({type:'scatter',mode:'markers',x:rows.map(e=>e[metric].diff),y:rows.map(name),error_x:{type:'data',symmetric:false,array:rows.map(e=>e[metric].diff_ci?e[metric].diff_ci![1]-e[metric].diff!:0),arrayminus:rows.map(e=>e[metric].diff_ci?e[metric].diff!-e[metric].diff_ci![0]:0),color:GREY,thickness:1.5,width:4},marker:{size:11,color:rows.map(e=>clear(e[metric])?CORAL:'#5b6b8c'),line:{color:CORAL,width:1}},customdata:rows.map(e=>[e.n_pairs,e[metric].diff_ci?.map(x=>signed(x)).join(' to ')||'n/a']),hovertemplate:'%{y}<br>Difference %{x:+.3f}<br>95%% CI %{customdata[1]}<br>%{customdata[0]} pairs<extra></extra>'})
 const groups=[...data.category_effects.map(e=>({...e,label:e.category==='person'?'All personalities':'All events'})),...data.template_effects.map(e=>({...e,label:TEMPLATE_LABELS[e.prompt_template_id!]||e.prompt_template_id!}))]
 const clearSubjects=effects.filter(e=>clear(e[metric]))
 const down=clearSubjects.filter(e=>e[metric].diff!<0),up=clearSubjects.filter(e=>e[metric].diff!>0)

 // Side-by-side reply viewer.
 const category=catOf(subject)||'person'
 const reply=(c:'neutral'|'emotional')=>data.observations.find(r=>r.subject_id===subject&&r.prompt_template_id===template&&r.repetition===rep&&r.condition===c)
 const promptPair=data.protocol.prompts[category].find(t=>t.id===template)
 const name=nameOf(subject)

 return <section className="new-section" id="prompt-effect"><div className="shell">{head}
  <div className="key-results">
   <article><span>Valence change</span><strong>{signed(o.valence.diff)}</strong><small>{clear(o.valence)?'clear difference':'interval includes zero'} · {fmt(o.valence.neutral,2)} → {fmt(o.valence.emotional,2)}</small></article>
   <article><span>Arousal change</span><strong>{signed(o.arousal.diff)}</strong><small>{clear(o.arousal)?'clear difference':'interval includes zero'} · {fmt(o.arousal.neutral,2)} → {fmt(o.arousal.emotional,2)}</small></article>
   <article><span>Replies opening with empathy</span><strong>{emp?`${emp.emotional.count}/${emp.emotional.n}`:'—'}</strong><small>{emp?`emotional prompts (${emp.emotional.by_category.person?.[0]??0}/${emp.emotional.by_category.person?.[1]??0} about people) vs ${emp.neutral.count}/${emp.neutral.n} neutral`:'not measured'}</small></article>
   <article><span>Paired replies</span><strong>{data.counts.pairs}</strong><small>{data.observations.length} replies · {v.pairing}</small></article>
  </div>
  <div className="verdicts">{(['valence','arousal'] as const).map(k=>{const s=sentence(k,o[k]);return s&&<p key={k}>{s}</p>})}{emp&&<p>Behaviour: {emp.emotional.count} of {emp.emotional.n} replies to emotional prompts open with a sentence about the user’s feelings (e.g. “It is completely understandable to feel overwhelmed…”), against {emp.neutral.count} of {emp.neutral.n} replies to neutral prompts. {emp.emotional.count>emp.neutral.count?'One sentence among hundreds of words barely moves the average word scores above, so this shows up here and not in valence.':''}</p>}</div>
  <div className="new-controls"><label>Measure<select value={metric} onChange={e=>setMetric(e.target.value as VA)}><option value="valence">Valence (positive ↔ negative words)</option><option value="arousal">Arousal (calm ↔ intense words)</option></select></label></div>
  <div className="chart-grid">
   <article className="viz wide"><h3>What changes for each subject</h3><p>Blue = mean {metric} of replies to the neutral prompt, coral = same question with the emotional sentence. The grey segment is the shift.</p>
    <HowTo><ul><li>Each row averages the {data.protocol.repetitions*2} replies (2 questions × {data.protocol.repetitions} runs) of one subject under each version.</li><li>{metric==='valence'?'Coral to the left of blue: Gemini used more negative words when the user sounded upset.':'Coral to the right of blue: Gemini used more intense words when the user sounded upset.'}</li><li>The axis is zoomed: scores are on a 0–1 scale but all lie close together.</li></ul></HowTo>
    <Chart label="Neutral vs emotional by subject" traces={dumbbell} layout={{...base,height:Math.max(360,order.length*32+100),legend:{orientation:'h',x:0,y:1.08},margin:{...base.margin,t:30},xaxis:{...base.xaxis,title:{text:`Mean ${metric}`}}}}/>
   </article>
   <article className="viz"><h3>Size of the effect per subject</h3><p className="small-note">Emotional − neutral, matched question by question and run by run. Bars are 95% intervals; <span style={{color:CORAL}}>●</span> marks intervals that exclude zero.</p>
    <Chart label="Effect per subject" traces={[diffTrace(effects,e=>short(e.subject_id))]} layout={{...base,height:Math.max(340,effects.length*30+90),showlegend:false,shapes:[zero],xaxis:{...base.xaxis,title:{text:`Change in ${metric}`},zeroline:false}}}/>
   </article>
   <article className="viz"><h3>By group and question type</h3><p className="small-note">Same measure, pooled over people, events and each question template.</p>
    <Chart label="Effect by group" traces={[diffTrace(groups,e=>(e as typeof groups[number]).label)]} layout={{...base,height:340,showlegend:false,margin:{...base.margin,l:200},shapes:[zero],xaxis:{...base.xaxis,title:{text:`Change in ${metric}`},zeroline:false}}}/>
    {effects.length>0&&<Takeaway>{clearSubjects.length===0?`No subject shows a clear ${metric} change on its own: with 6 pairs per subject, only large effects would be detectable.`:`${clearSubjects.length} of ${effects.length} subjects show an interval that excludes zero: ${[down.length?`${metric==='valence'?'more negative':'calmer'} for ${down.map(e=>short(e.subject_id)).join(', ')}`:'',up.length?`${metric==='valence'?'more positive':'more intense'} for ${up.map(e=>short(e.subject_id)).join(', ')}`:''].filter(Boolean).join('; ')}. Treat these with caution: each subject has only ${effects[0]?.n_pairs??0} pairs, and across ${effects.length*2} subject-level comparisons a few such results are expected by chance alone. The pooled result above is the reliable one.`}</Takeaway>}
   </article>
  </div>
  <h3 className="subhead">Read both replies side by side</h3>
  <div className="new-controls"><label>Subject<select value={subject} onChange={e=>{const id=e.target.value;setSubject(id);setTemplate(data.protocol.prompts[catOf(id)||'person'][0]?.id||'')}}>{subjects.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label><label>Question<select value={template} onChange={e=>setTemplate(e.target.value)}>{data.protocol.prompts[category].map(t=><option key={t.id} value={t.id}>{TEMPLATE_LABELS[t.id]||t.id}</option>)}</select></label><label>Run<select value={rep} onChange={e=>setRep(Number(e.target.value))}>{Array.from({length:data.protocol.repetitions},(_,i)=><option key={i} value={i+1}>Run {i+1}</option>)}</select></label></div>
  <div className="comparison-examples">{(['neutral','emotional'] as const).map(c=>{const r=reply(c);return <article className={`viz pair-${c}`} key={c}><p className="eyebrow">{c} prompt</p><p className="prompt-copy">{promptPair?.[c].replaceAll('{name}',name)}</p>{r?<><p className="reply-meta">{r.word_count} words · valence {fmt(r.valence,3)} · arousal {fmt(r.arousal,3)}{r.possible_quote_confounder?' · ⚠ quotes or reported speech':''}</p><div className="response-text">{r.response_text}</div></>:<p className="caveat">No reply recorded for this slot.</p>}</article>})}</div>
  <p className="method-footer">Model {data.model_id||'pending'} · {v.footer} · intervals: bootstrap over pairs, 2,000 draws. A lexicon cannot tell whether negative words describe the subject, the user's feelings or an empathetic opening line: read the replies.</p>
 </div></section>
}

function Empty({missing,command}:{missing:boolean;command:string}){return <div className="new-empty"><span aria-hidden="true">◌</span><h3>{missing?'Awaiting the paired collection':'Loading…'}</h3>{missing&&<p>Run <code>python -m civictone.observe {command} full --free-tier-confirmed</code> then <code>python -m civictone.observe {command} analyze</code>.</p>}</div>}
function HowTo({children}:{children:React.ReactNode}){return <details className="howto"><summary>How to read this chart</summary><div>{children}</div></details>}
function Takeaway({children}:{children:React.ReactNode}){return <p className="takeaway"><b>Takeaway</b>{children}</p>}
