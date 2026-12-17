import { useState } from 'react'
import './AdvancedPanel.css'

type Node = {id:string; label:string; kind:string; tag:string; slots:number; priority:number; depends_on:string[]; serves:string[]}
type Action = {id:string; label:string; provider:string; extra_slots:number; cost:number; lead_days:number}
type Plan = {name:string; nodes:Node[]; actions:Action[]}
type Signal = {time:string; visibility_m:number|null; temperature_c:number|null; us_aqi:number|null}
type Failure = {resource:string; start:number; end:number; availability:number}
type Input = {plan:Plan; signals:Signal[]; failures:Failure[]; budget:number; prep_days:number}
type Choice = {cost:number; ids:string[]; coverage:number; stress_coverage:number}
type Run = {coverage:number; covered:number; demand:number; alerts:{hour:number;time:string;coverage:number}[]; timeline:{hour:number;availability:Record<string,number>;covered:number;demand:number}[]}
type Result = {baseline:Run; improved:Run; baseline_stress:number; selected:Choice; frontier:Choice[]; shared:{resource:string;providers:string[]}[]; counterfactuals:{action:string;coverage_loss_pp:number}[]; limitation:string}
type Candidate = {nodes:{id:string;label:string}[];edges:{id:string;source:string;target:string;evidence:{page:number;quote:string}[]}[]}
const currency=(v:number)=>'₹'+v.toLocaleString('en-IN')
const steps=['Winter disruption','Shared-Fate X-Ray','Capacity loss','Red Team challenge','Blue Team recommendations','Outcome comparison','Export assessment']

export default function AdvancedPanel({api}:{api:string}){
  const [input,setInput]=useState<Input|null>(null)
  const [draft,setDraft]=useState('')
  const [result,setResult]=useState<Result|null>(null)
  const [busy,setBusy]=useState(false)
  const [error,setError]=useState('')
  const [step,setStep]=useState(0)
  const [hour,setHour]=useState(8)
  const [city,setCity]=useState('lucknow')
  const [source,setSource]=useState('Illustrative fog scenario')
  const [candidate,setCandidate]=useState<Candidate|null>(null)
  const [approved,setApproved]=useState<string[]>([])
  const [file,setFile]=useState<File|null>(null)
  const [agent,setAgent]=useState<Record<string,unknown>|null>(null)
  const [agentBusy,setAgentBusy]=useState(false)
  const [agentError,setAgentError]=useState('')
  const request=async(url:string,init?:RequestInit)=>{
    const response=await fetch(api+url,init)
    if(!response.ok) throw new Error('Request failed (HTTP '+response.status+'). Check the plan and service availability.')
    return response.json()
  }
  async function run(value:Input){
    const next={...value,plan:JSON.parse(draft||JSON.stringify(value.plan)) as Plan}
    setInput(next)
    setResult(await request('/api/advanced/assess',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(next)}))
  }
  async function start(){
    setBusy(true);setError('');setResult(null);setAgent(null);setStep(0);setSource('Illustrative fog scenario');setCandidate(null);setApproved([])
    try{
      const value:Input=await request('/api/advanced/demo')
      setInput(value);setDraft(JSON.stringify(value.plan,null,2))
      setResult(await request('/api/advanced/assess',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(value)}))
    }catch(e){setError(String(e))}finally{setBusy(false)}
  }
  async function update(forecast=false,historical=false){
    if(!input)return
    setBusy(true);setError('');setResult(null);setAgent(null)
    try{
      let value=input
      if(forecast||historical){
        const data=await request(historical?'/api/advanced/historical-fog':'/api/advanced/forecast?city='+city)
        value={...input,signals:data.signals,failures:[]}
        setSource(data.source+' · '+(historical?'Lucknow historical replay':city)+' · uncalibrated rules')
      }
      await run(value)
    }catch(e){setError(String(e))}finally{setBusy(false)}
  }
  async function upload(){
    if(!file)return
    setBusy(true);setError('');setCandidate(null);setApproved([])
    try{
      const body=new FormData();body.append('file',file)
      setCandidate(await request('/api/plan-ingestion',{method:'POST',body}))
    }catch(e){setError(String(e))}finally{setBusy(false)}
  }
  function apply(){
    if(!candidate||!input)return
    try{
      const plan:Plan=JSON.parse(draft)
      const next=structuredClone(plan)
      const labels=new Map(next.nodes.map(n=>[n.label.toLowerCase(),n.id]))
      const mapping:Record<string,string>={}
      for(const n of candidate.nodes){
        if(!candidate.edges.some(e=>approved.includes(e.id)&&(e.source===n.id||e.target===n.id)))continue
        let id=labels.get(n.label.toLowerCase())
        if(!id){
          id='pdf_'+crypto.randomUUID().replaceAll('-','').slice(0,16)
          next.nodes.push({id,label:n.label,kind:'resource',tag:'other',slots:0,priority:1,depends_on:[],serves:[]})
          labels.set(n.label.toLowerCase(),id)
        }
        mapping[n.id]=id
      }
      for(const e of candidate.edges.filter(e=>approved.includes(e.id))){
        const from=next.nodes.find(n=>n.id===mapping[e.source])
        const to=next.nodes.find(n=>n.id===mapping[e.target])
        if(!from||!to||from.id===to.id)continue
        if(!from.depends_on.includes(to.id))from.depends_on.push(to.id)
      }
      setDraft(JSON.stringify(next,null,2));setResult(null)
      setError('Approved relationships added to draft. Confirm node types, provider capacities, service links and costs before running.')
    }catch(e){setError(String(e))}
  }
  async function liveAgent(){
    if(!input)return
    setAgentBusy(true);setAgent(null);setAgentError('')
    try{
      const response=await request('/api/advanced/agent',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(input)})
      setAgent(response)
    }catch(e){setAgentError(String(e))}finally{setAgentBusy(false)}
  }
  function exportResult(){
    if(!result||!input)return
    const url=URL.createObjectURL(new Blob([JSON.stringify({plan:input.plan,source,signals:input.signals,failures:input.failures,result},null,2)],{type:'application/json'}))
    const a=document.createElement('a');a.href=url;a.download='backupproof-advanced-assessment.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
  }
  async function exportPdf(){
    if(!result||!input)return
    setBusy(true);setError('')
    try{
      const response=await fetch(api+'/api/advanced/report',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(input)})
      if(!response.ok)throw new Error('PDF generation failed')
      const url=URL.createObjectURL(await response.blob())
      const a=document.createElement('a');a.href=url;a.download='backupproof-advanced-brief.pdf';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
    }catch(e){setError(String(e))}finally{setBusy(false)}
  }
  return <section className="advanced-panel" id="winter-demo">
    <div className="adv-kicker">BACKUPPROOF / GUIDED WINTER EXERCISE</div>
    <h2>When both backup plans fail together.</h2>
    <p>Inspect a fictional hospital's dependencies, trigger a shared failure, and compare affordable responses.</p>
    <button className="adv-primary" disabled={busy||agentBusy} onClick={()=>void start()}>Start Winter Crisis Demonstration</button>
    {error&&<p role="alert" className="adv-message">{error}</p>}
    {busy&&<p role="status">Computing the planning model…</p>}
    {input&&<>
      <div className="adv-steps">{steps.map((s,i)=><button key={s} aria-current={step===i?'step':undefined} onClick={()=>setStep(i)}>{i+1}. {s}</button>)}</div>
      <h3>{steps[step]}</h3>
      <div className="adv-controls">
        <label>Budget {currency(input.budget)}<input type="range" min={0} max={500000} step={10000} value={input.budget} onChange={e=>{setInput({...input,budget:Number(e.target.value)});setResult(null);setAgent(null)}} disabled={busy||agentBusy}/></label>
        <label>Preparation days<input type="number" min={0} max={90} value={input.prep_days} onChange={e=>{setInput({...input,prep_days:Number(e.target.value)});setResult(null);setAgent(null)}} disabled={busy||agentBusy}/></label>
        <button disabled={busy||agentBusy} onClick={()=>void update()}>Recalculate</button>
      </div>
      <p className="adv-source">Signal source: {source}. Hospital inputs are fictional unless independently verified.</p>
      {step===0&&<><p>A shared transport corridor can become unavailable while independent resources remain accessible.</p><label>Forecast city <select value={city} onChange={e=>setCity(e.target.value)}>{['lucknow','delhi','shimla','mumbai'].map(c=><option key={c}>{c}</option>)}</select></label> <button disabled={busy||agentBusy} onClick={()=>void update(true)}>Use 72-hour forecast</button> <button disabled={busy||agentBusy} onClick={()=>void update(false,true)}>Replay documented 2024 fog</button><p>Forecast mode removes the scripted road outage and applies transparent, unvalidated weather rules.</p></>}
      {step===1&&result&&<><label>Hour {hour}<input type="range" min={0} max={71} value={hour} onChange={e=>setHour(Number(e.target.value))}/></label>
      <div className="adv-nodes">{input.plan.nodes.map(n=><article key={n.id}><small>{n.kind}</small><strong>{n.label}</strong><span>{Math.round((result.baseline.timeline[hour]?.availability[n.id]??0)*100)}% available</span><small>{n.depends_on.length?'Depends on '+n.depends_on.join(', '):'No recorded dependency'}</small></article>)}</div>
      {result.shared.map(s=><p key={s.resource}>Shared resource <b>{s.resource}</b> affects {s.providers.join(', ')}.</p>)}</>}
      {step===2&&result&&<><div className="adv-kpis"><article><small>Demand</small><strong>{result.baseline.demand}</strong></article><article><small>Covered slots</small><strong>{result.baseline.covered}</strong></article><article><small>Coverage</small><strong>{result.baseline.coverage}%</strong></article></div><p>{result.baseline.alerts.length} modeled operating hours below 70% coverage. This is a planning threshold, not an official alert.</p></>}
      {step===3&&result&&<><p>Deterministic red-team stress case: additional demand +20% and susceptible resource availability −20%.</p><strong>Compound stress baseline: {result.baseline_stress}% coverage.</strong><p>Run the optional genuine Strands agent to audit this exact model. Without it, the results remain deterministic calculations.</p><button disabled={agentBusy||busy} onClick={()=>void liveAgent()}>{agentBusy?'Executing live agents…':'Run genuine Strands review'}</button>{agentError&&<p role="alert">{agentError}</p>}{agent&&<pre>{JSON.stringify(agent,null,2)}</pre>}</>}
      {step===4&&result&&<><p>CP-SAT selected robust actions: {currency(result.selected.cost)} of {currency(input.budget)}.</p>{input.plan.actions.filter(a=>result.selected.ids.includes(a.id)).map(a=><p key={a.id}><b>{a.label}</b> · {currency(a.cost)} · {a.lead_days} days · removal changes coverage by {result.counterfactuals.find(c=>c.action===a.id)?.coverage_loss_pp} percentage points.</p>)}</>}
      {step===5&&result&&<><div className="adv-kpis"><article><small>Original</small><strong>{result.baseline.coverage}%</strong></article><article><small>Optimized</small><strong>{result.improved.coverage}%</strong></article><article><small>Stressed optimized</small><strong>{result.selected.stress_coverage}%</strong></article></div>
      <h4>Budget / resilience frontier</h4><div className="adv-frontier">{result.frontier.map((c,i)=><div key={i}><span>{currency(c.cost)}</span><meter min={0} max={100} value={c.stress_coverage}/><span>{c.stress_coverage}% stressed · {c.coverage}% nominal</span></div>)}</div></>}
      {step===6&&result&&<><p>Export the actual modeled comparison and assumptions from this run.</p><button disabled={busy} onClick={exportResult}>Download assessment JSON</button> <button disabled={busy} onClick={()=>void exportPdf()}>Download executive PDF</button></>}
      <div className="adv-navigation"><button disabled={step===0} onClick={()=>setStep(s=>s-1)}>Previous</button><button disabled={step===6} onClick={()=>setStep(s=>s+1)}>Next step</button></div>
      <details><summary>Customize hospital model or import a reviewed PDF</summary>
        <p>Use a text-based PDF with explicit dependency statements. Approve edges, then confirm roles and capacity values in the editable plan. Never upload identifiable patient records.</p>
        <input type="file" accept="application/pdf" onChange={e=>setFile(e.target.files?.[0]??null)}/><button disabled={!file||busy} onClick={()=>void upload()}>Extract candidate relationships</button>
        {candidate&&<><div className="adv-review">{candidate.edges.map(e=><label key={e.id}><input type="checkbox" checked={approved.includes(e.id)} onChange={ev=>setApproved(a=>ev.target.checked?[...a,e.id]:a.filter(x=>x!==e.id))}/>{e.evidence.map(x=>'p. '+x.page+': '+x.quote).join(' / ')}</label>)}</div><button disabled={!approved.length||busy} onClick={apply}>Apply reviewed edges to draft</button></>}
        <label>Editable plan JSON<textarea rows={20} value={draft} onChange={e=>{setDraft(e.target.value);setResult(null);setAgent(null)}} spellCheck={false} disabled={busy||agentBusy}/></label>
        <button disabled={busy||agentBusy} onClick={()=>void update()}>Validate and simulate this plan</button>
      </details>
      {result&&<p className="adv-source">{result.limitation}</p>}
    </>}
  </section>
}
