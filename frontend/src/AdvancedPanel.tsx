import { useState } from 'react'
import './AdvancedPanel.css'
import {PremiumXRay} from './PremiumXRay'
import {Pareto,Evidence} from './PremiumExperience'
import {BenchmarkPanel} from './WhatIfChat'
import type {Benchmark} from './WhatIfChat'
import SpecialistReview from './SpecialistReview'
import {InputEditor,SensitivityPanel} from './InputCalibration'
import type {InputEvidence,Sensitivity} from './InputCalibration'

type Node = {id:string; label:string; kind:string; tag:string; slots:number; priority:number; depends_on:string[]; serves:string[];latitude?:number|null;longitude?:number|null}
type Action = {id:string; label:string; provider:string; extra_slots:number; cost:number; lead_days:number}
type Plan = {name:string; nodes:Node[]; actions:Action[];input_evidence?:InputEvidence[]}
type Signal = {time:string; visibility_m:number|null; temperature_c:number|null; us_aqi:number|null}
type Failure = {resource:string; start:number; end:number; availability:number}
type Input = {plan:Plan; signals:Signal[]; failures:Failure[]; budget:number; prep_days:number}
type Choice = {cost:number; ids:string[]; coverage:number; stress_coverage:number; lead_days:number}
type Run = {coverage:number; covered:number; demand:number; alerts:{hour:number;time:string;coverage:number}[]; timeline:{hour:number;availability:Record<string,number>;covered:number;demand:number}[]}
type Result = {input_sensitivity?:Sensitivity|null;benchmark:Benchmark;baseline:Run; improved:Run; baseline_stress:number; selected:Choice; frontier:Choice[]; pareto:Choice[]; shared:{resource:string;providers:string[]}[]; counterfactuals:{action:string;coverage_loss_pp:number; stress_loss_pp:number; cost:number; stress_pp_per_1000_inr:number|null}[]; limitation:string}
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
  const [failureResource,setFailureResource]=useState('road')
  const [failureStart,setFailureStart]=useState(8)
  const [failureEnd,setFailureEnd]=useState(12)
  const [failureAvailability,setFailureAvailability]=useState(0)
  const [city,setCity]=useState('lucknow')
  const [source,setSource]=useState('Illustrative fog scenario')
  const [candidate,setCandidate]=useState<Candidate|null>(null)
  const [approved,setApproved]=useState<string[]>([])
  const PUBLIC_DEMO = import.meta.env.VITE_PUBLIC_DEMO === "true"
  const HOSTED = import.meta.env.VITE_HOSTED_DEMO === "true"
  const [file,setFile]=useState<File|null>(null)
  const [agent,setAgent]=useState<Record<string,unknown>|null>(null)
  const [agentBusy,setAgentBusy]=useState(false)
  const [agentError,setAgentError]=useState('')
  const [progress,setProgress]=useState<Record<string,string>>({})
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
  async function applyEvidence(plan:Plan){
    if(!input)return
    setBusy(true);setError('');setResult(null);setAgent(null)
    try{
      const next={...input,plan}
      const response:Result=await request('/api/advanced/assess',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(next)})
      setInput(next);setDraft(JSON.stringify(plan,null,2));setResult(response);setStep(4)
    }catch(e){setError(String(e))}finally{setBusy(false)}
  }
  async function start(live=false,iphs=false){
    setBusy(true);setError('');setResult(null);setAgent(null);setStep(0);setSource('Illustrative fog scenario');setCandidate(null);setApproved([])
    try{
      let value:Input=await request('/api/advanced/demo'+(iphs?'?profile=iphs':''))
      if(iphs)setSource('IPHS 2022 normative consultation reference; fictional staffing, demand, costs and weather')
      if(live){
        const forecast=await request('/api/advanced/forecast?city='+city)
        value={...value,signals:forecast.signals,failures:[]}
        setSource(forecast.source+' · '+city+' · retrieved '+new Date().toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})+' IST')
      }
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
        setSource(data.source+' · '+(historical?'Lucknow historical replay':city)+' · retrieved '+new Date().toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})+' IST')
      }
      await run(value)
    }catch(e){setError(String(e))}finally{setBusy(false)}
  }
  async function changeFailure(clear=false){
    if(!input)return
    if(!clear&&(failureEnd<=failureStart||failureStart<0||failureEnd>72)){setError('Enter a valid outage window inside the 72-hour exercise.');return}
    setBusy(true);setError('');setResult(null);setAgent(null)
    try{
      await run({...input,failures:clear?[]:[...input.failures.filter(f=>f.resource!==failureResource),{resource:failureResource,start:failureStart,end:failureEnd,availability:failureAvailability/100}]})
    }catch(e){setError(String(e))}finally{setBusy(false)}
  }
  async function upload(){
    if(!file&&!PUBLIC_DEMO)return
    setBusy(true);setError('');setCandidate(null);setApproved([])
    try{
      const body=new FormData();if(file)body.append('file',file)
      setCandidate(await (PUBLIC_DEMO?request('/api/public/sample-plan'):request('/api/plan-ingestion',{method:'POST',body})))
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
      setProgress({})
      const response=await fetch(api+'/api/advanced/agent/stream',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(input)})
      if(!response.ok||!response.body)throw new Error(response.status===429?'Live review is busy or cooling down. Retry after two minutes.':'Live agent stream unavailable')
      const reader=response.body.getReader()
      const decoder=new TextDecoder()
      let buffer='', finished=false
      function consume(line:string){
        if(!line.trim())return
        const e=JSON.parse(line)
        if(e.event==='progress')setProgress(p=>({...p,[e.role]:e.status}))
        if(e.event==='result'){setAgent(e.result);finished=true}
        if(e.event==='error')throw new Error(e.message)
      }
      try{
        for(;;){
          const chunk=await reader.read()
          if(chunk.done)break
          buffer+=decoder.decode(chunk.value,{stream:true})
          const lines=buffer.split('\n');buffer=lines.pop()??''
          lines.forEach(consume)
        }
        buffer+=decoder.decode()
        if(buffer.trim())consume(buffer)
        if(!finished)throw new Error('No verified live review returned')
      }finally{await reader.cancel().catch(()=>{});reader.releaseLock()}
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
    <div className="adv-controls"><label>Forecast city <select value={city} disabled={busy||agentBusy} onChange={e=>setCity(e.target.value)}>{['lucknow','delhi','shimla','mumbai'].map(c=><option key={c}>{c}</option>)}</select></label><button className="adv-primary" disabled={busy||agentBusy} onClick={()=>void start(true)}>Start live forecast assessment</button><button disabled={busy||agentBusy} onClick={()=>void start()}>Start Winter Crisis Demonstration</button><button disabled={busy||agentBusy} onClick={()=>void start(false,true)}>Load IPHS reference OPD scenario</button></div><p><a href="https://nhm.gov.in/images/pdf/guidelines/iphs/iphs-revised-guidlines-2022/01-SDH_DH_IPHS_Guidelines-2022.pdf#page=80" target="_blank" rel="noreferrer">IPHS 2022, printed p. 50</a> · 75 patients/day for a medical officer and 60 for general medicine as published workload norms. Optional consultation-only model, not verified site capacity.</p>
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
      {step===0&&<><p>A shared transport corridor can become unavailable while independent resources remain accessible.</p><label>Forecast city <select value={city} onChange={e=>setCity(e.target.value)}>{['lucknow','delhi','shimla','mumbai'].map(c=><option key={c}>{c}</option>)}</select></label> <button disabled={busy||agentBusy} onClick={()=>void update(true)}>Use 72-hour forecast</button> <button disabled={busy||agentBusy} onClick={()=>void update(false,true)}>Replay documented 2024 fog</button><p>Forecast assessment uses retrieved weather inputs and explicit planning rules; manual outages are separate stress scenarios.</p><p><a href="https://lucknow.nic.in/public-utility-category/hospitals/" target="_blank" rel="noreferrer">Official Lucknow hospital directory</a> · <a href="https://dgmh.up.gov.in/" target="_blank" rel="noreferrer">UP medical reports (regional OPD context)</a>. No actual backup contracts or facility capacities inferred.</p></>}
      {step===1&&result&&<><label>Hour {hour}<input type="range" min={0} max={71} value={hour} onChange={e=>setHour(Number(e.target.value))}/></label>
      <PremiumXRay nodes={input.plan.nodes} shared={result.shared} availability={result.baseline.timeline[hour]?.availability??{}} hour={hour}/>
      <div className="adv-controls"><label>Resource to stress<select value={failureResource} onChange={e=>setFailureResource(e.target.value)}>{input.plan.nodes.filter(n=>n.kind==='resource').map(n=><option key={n.id} value={n.id}>{n.label}</option>)}</select></label><label>Start hour<input type="number" min={0} max={71} value={failureStart} onChange={e=>setFailureStart(Number(e.target.value))}/></label><label>End hour<input type="number" min={1} max={72} value={failureEnd} onChange={e=>setFailureEnd(Number(e.target.value))}/></label><label>Resource availability %<input type="number" min={0} max={100} value={failureAvailability} onChange={e=>setFailureAvailability(Number(e.target.value))}/></label><button disabled={busy||agentBusy} onClick={()=>void changeFailure()}>Inject resource outage</button><button disabled={busy||agentBusy} onClick={()=>void changeFailure(true)}>Clear manual outages</button></div>
      <div className="adv-nodes">{input.plan.nodes.map(n=><article key={n.id}><small>{n.kind}</small><strong>{n.label}</strong><span>{Math.round((result.baseline.timeline[hour]?.availability[n.id]??0)*100)}% available</span><small>{n.depends_on.length?'Depends on '+n.depends_on.join(', '):'No recorded dependency'}</small>{n.kind==='resource'&&<button onClick={()=>setFailureResource(n.id)}>Select resource</button>}</article>)}</div>
      <RegionalPlot nodes={input.plan.nodes} availability={result.baseline.timeline[hour]?.availability??{}}/>
      {result.shared.map(s=><p key={s.resource}>Shared resource <b>{s.resource}</b> affects {s.providers.join(', ')}.</p>)}</>}
      {step===2&&result&&<><div className="adv-kpis"><article><small>Demand</small><strong>{result.baseline.demand}</strong></article><article><small>Covered slots</small><strong>{result.baseline.covered}</strong></article><article><small>Coverage</small><strong>{result.baseline.coverage}%</strong></article></div><p>{result.baseline.alerts.length} modeled operating hours below 70% coverage. This is a planning threshold, not an official alert.</p></>}
      {step===3&&result&&<><SpecialistReview key={JSON.stringify(input)} api={api} input={input} disabled={busy||agentBusy}/><p>Deterministic red-team stress case: additional demand +20% and susceptible resource availability −20%.</p><strong>Compound stress baseline: {result.baseline_stress}% coverage.</strong><p>Run the optional genuine Strands agent to audit this exact model. Without it, the results remain deterministic calculations.</p>{HOSTED?<p>Live Strands review runs in the local edition. This hosted workspace executes the actual deterministic solver.</p>:PUBLIC_DEMO&&<p>Live local Strands review · one review at a time. Computational results remain available while the AI is busy.</p>}<button disabled={HOSTED||agentBusy||busy} onClick={()=>void liveAgent()}>{agentBusy?'Executing live agents…':'Run genuine Strands review'}</button>{Object.entries(progress).map(([role,status])=><p key={role} role="status">{role}: {status}</p>)}{agentError&&<p role="alert">{agentError}</p>}{agent&&<pre>{JSON.stringify(agent,null,2)}</pre>}</>}
      {step===4&&result&&<><BenchmarkPanel data={result.benchmark}/><Pareto key={JSON.stringify(result.selected)} points={result.pareto??[]} selected={result.selected} budget={input.budget} actions={input.plan.actions} effects={result.counterfactuals}/><Evidence kind="model"/><p>CP-SAT selected robust actions: {currency(result.selected.cost)} of {currency(input.budget)}.</p>{input.plan.actions.filter(a=>result.selected.ids.includes(a.id)).map(a=><p key={a.id}><b>{a.label}</b> · {currency(a.cost)} · {a.lead_days} days · removal loses {result.counterfactuals.find(c=>c.action===a.id)?.coverage_loss_pp} nominal pp and {result.counterfactuals.find(c=>c.action===a.id)?.stress_loss_pp} stressed pp. {a.cost===0?'Zero-cost action; ratio not defined.':'Stress pp per ₹1,000: '+(result.counterfactuals.find(c=>c.action===a.id)?.stress_pp_per_1000_inr??'N/A')}</p>)}</>}
      {step===5&&result&&<><div className="adv-kpis"><article><small>Original</small><strong>{result.baseline.coverage}%</strong></article><article><small>Optimized</small><strong>{result.improved.coverage}%</strong></article><article><small>Stressed optimized</small><strong>{result.selected.stress_coverage}%</strong></article></div>
      <h4>Cost / worst-case coverage / lead time Pareto frontier</h4><p>Non-dominated portfolios within the preparation window, including those above the current budget. Lead time is the longest parallel action.</p><div className="adv-frontier">{result.pareto?.map((p,i)=><div key={i}><span>{currency(p.cost)} · {p.lead_days} days{p.cost>input.budget?' · above budget':''}</span><meter min={0} max={100} value={p.stress_coverage}/><span>{p.stress_coverage}% stressed · {p.ids.map(id=>input.plan.actions.find(a=>a.id===id)?.label??id).join(', ')||'No actions'}</span></div>)}</div><h4>Budget / resilience frontier</h4><div className="adv-frontier">{result.frontier.map((c,i)=><div key={i}><span>{currency(c.cost)}</span><meter min={0} max={100} value={c.stress_coverage}/><span>{c.stress_coverage}% stressed · {c.coverage}% nominal</span></div>)}</div></>}
      {step===6&&result&&<><p>Export the actual modeled comparison and assumptions from this run.</p><button disabled={busy} onClick={exportResult}>Download assessment JSON</button> <button disabled={busy} onClick={()=>void exportPdf()}>Download executive PDF</button></>}
      <div className="adv-navigation"><button disabled={step===0} onClick={()=>setStep(s=>s-1)}>Previous</button><button disabled={step===6} onClick={()=>setStep(s=>s+1)}>Next step</button></div>
      {result?.input_sensitivity&&<SensitivityPanel data={result.input_sensitivity}/>}
      <details><summary>Evidence-based input calibration and uncertainty</summary>
        <InputEditor key={JSON.stringify(input.plan)} plan={input.plan} onApply={p=>void applyEvidence(p)} disabled={busy||agentBusy}/>
      </details>
      <details><summary>Customize hospital model or import a reviewed PDF</summary>
        <p>Use a text-based PDF with explicit dependency statements. Approve edges, then confirm roles and capacity values in the editable plan. Never upload identifiable patient records.</p>
        <input type="file" accept="application/pdf" disabled={PUBLIC_DEMO} onChange={e=>setFile(e.target.files?.[0]??null)}/><button disabled={(!file&&!PUBLIC_DEMO)||busy} onClick={()=>void upload()}>{PUBLIC_DEMO?"Extract fictional sample relationships":"Extract candidate relationships"}</button>
        {candidate&&<><div className="adv-review">{candidate.edges.map(e=><label key={e.id}><input type="checkbox" checked={approved.includes(e.id)} onChange={ev=>setApproved(a=>ev.target.checked?[...a,e.id]:a.filter(x=>x!==e.id))}/>{e.evidence.map(x=>'p. '+x.page+': '+x.quote).join(' / ')}</label>)}</div><button disabled={!approved.length||busy} onClick={apply}>Apply reviewed edges to draft</button></>}
        <label>Editable plan JSON<textarea rows={20} value={draft} onChange={e=>{setDraft(e.target.value);setResult(null);setAgent(null)}} spellCheck={false} disabled={busy||agentBusy}/></label>
        <button disabled={busy||agentBusy} onClick={()=>void update()}>Validate and simulate this plan</button>
      </details>
      {result&&<p className="adv-source">{result.limitation}</p>}
    </>}
  </section>
}

function RegionalPlot({nodes,availability}:{nodes:Node[];availability:Record<string,number>}){
  const points=nodes.filter(n=>n.latitude!=null&&n.longitude!=null)
  if(!points.length)return null
  const lats=points.map(n=>n.latitude!), lons=points.map(n=>n.longitude!)
  const minLat=Math.min(...lats),maxLat=Math.max(...lats),minLon=Math.min(...lons),maxLon=Math.max(...lons)
  return <div className="adv-regional"><h4>Regional provider exposure</h4>
    <svg viewBox="0 0 560 235" role="img" aria-label="Relative locations of entered provider coordinates, not a road map">
      <rect x="0" y="0" width="560" height="235" rx="12" fill="#0a1726"/>
      {[40,80,120,160,200].map(y=><line key={y} x1="0" x2="560" y1={y} y2={y} stroke="#243b50"/>)}
      {[80,160,240,320,400,480].map(x=><line key={x} x1={x} x2={x} y1="0" y2="235" stroke="#243b50"/>)}
      {points.map(n=>{const x=65+((n.longitude!-minLon)/Math.max(maxLon-minLon,.0001))*365
        const y=35+((maxLat-n.latitude!)/Math.max(maxLat-minLat,.0001))*150
        const av=availability[n.id]??0
        return <g key={n.id}><circle cx={x} cy={y} r="10" fill={av<.5?'#fb7185':'#67e8f9'}/><text x={x} y={y+24} fill="#eaf5fb" fontSize="10" textAnchor="middle">{n.label.slice(0,30)}</text></g>})}
    </svg><p>Coordinate plot only; demo locations are fictional and not actual hospital sites. No road-route or travel-time inference.</p></div>
}

