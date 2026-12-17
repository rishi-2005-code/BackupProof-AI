import {useEffect,useState} from 'react'
import './JudgeProof.css'
import {XRayTimeline} from './PremiumXRay'
import {JudgeGuide,Evidence} from './PremiumExperience'
import WhatIfChat,{BenchmarkPanel,AttendanceSensitivity} from './WhatIfChat'
import type {Benchmark} from './WhatIfChat'

type Node={id:string;label:string;kind:string;depends_on:string[];serves?:string[];slots?:number}
type Action={id:string;label:string;provider:string;cost:number;lead_days:number;extra_slots:number}
type Input={plan:{name:string;nodes:Node[];actions:Action[]};signals:unknown[];failures:{resource:string;start:number;end:number;availability:number}[];budget:number;prep_days:number}
type Run={coverage:number;covered:number;demand:number;timeline:{hour:number;availability:Record<string,number>}[]}
type Result={benchmark:Benchmark;baseline:Run;improved:Run;baseline_stress:number;selected:{ids:string[];cost:number;stress_coverage:number};shared:{resource:string;providers:string[]}[];counterfactuals:{action:string;coverage_loss_pp:number}[];limitation:string}
type Audit={framework:string;sdk_version:string;input_sha256:string;mode:string;records:{id:string;role:string;tool:string;output_sha256:string;findings:Record<string,unknown>}[];limitation:string}
type Agent={framework:string;status:string;mode:string;tools:Record<string,unknown>;role_status:Record<string,string>}
const hosted=import.meta.env.VITE_HOSTED_DEMO==='true'
const money=(v:number)=>'₹'+v.toLocaleString('en-IN')
const pct=(v:number)=>v.toFixed(2)+'%'
async function request<T>(api:string,path:string,body?:Input):Promise<T>{
 const r=await fetch(api+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:undefined)
 if(!r.ok)throw Error('HTTP '+r.status+' — service unavailable or request rejected.')
 return r.json()
}
export default function JudgeDemoPanel({api}:{api:string}){
 const [proof,setProof]=useState<{input:Input;result:Result}|null>(null)
 const [audit,setAudit]=useState<Audit|null>(null)
 const [agent,setAgent]=useState<Agent|null>(null)
 const [busy,setBusy]=useState('')
 const [error,setError]=useState('')
 const [progress,setProgress]=useState<Record<string,string>>({})
 async function run(){
  setBusy('scenario');setError('');setProof(null);setAudit(null);setAgent(null);setProgress({})
  try{
   const input=await request<Input>(api,'/api/advanced/demo')
   const result=await request<Result>(api,'/api/advanced/assess',input)
   setProof({input,result})
  }catch(e){setError(String(e))}finally{setBusy('')}
 }
 useEffect(()=>{
  if(new URLSearchParams(window.location.search).get('demo')!=='lucknow')return
  const ctrl=new AbortController()
  setBusy('scenario')
  async function load(){
   try{
    const d=await fetch(api+'/api/advanced/demo',{signal:ctrl.signal});if(!d.ok)throw Error('Scenario unavailable')
    const input:Input=await d.json()
    const r=await fetch(api+'/api/advanced/assess',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(input),signal:ctrl.signal});if(!r.ok)throw Error('Solver unavailable: '+r.status)
    const result:Result=await r.json()
    if(!ctrl.signal.aborted)setProof({input,result})
   }catch(e){if(!ctrl.signal.aborted)setError(String(e))}finally{if(!ctrl.signal.aborted)setBusy('')}
  }
  void load()
  return ()=>ctrl.abort()
 },[api])
 async function review(){
  if(!proof)return
  setBusy('audit');setError('');setAudit(null)
  try{
   const value=await request<Audit>(api,'/api/advanced/specialists',proof.input)
   const continuity=value.records.find(x=>x.id==='continuity')?.findings
   if(continuity?.baseline_stress!==proof.result.baseline_stress||continuity?.optimized_stress!==proof.result.selected.stress_coverage)throw Error('Audit does not match the displayed solver output.')
   setAudit(value)
  }catch(e){setError(String(e))}finally{setBusy('')}
 }
 async function live(){
  if(!proof||hosted)return
  setBusy('agent');setError('');setAgent(null);setProgress({})
  try{
   const r=await fetch(api+'/api/advanced/agent/stream',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(proof.input)})
   if(!r.ok||!r.body)throw Error('Live agent review unavailable (HTTP '+r.status+').')
   const reader=r.body.getReader(),decoder=new TextDecoder()
   let buffer='',verified:Agent|null=null
   function consume(line:string){
    if(!line.trim())return
    const e=JSON.parse(line)
    if(e.event==='error')throw Error(e.message)
    if(e.event==='progress')setProgress(p=>({...p,[e.role]:e.status}))
    if(e.event==='result')verified=e.result as Agent
   }
   try{
    for(;;){const part=await reader.read();if(part.done)break;buffer+=decoder.decode(part.value,{stream:true});const lines=buffer.split('\n');buffer=lines.pop()??'';lines.forEach(consume)}
    buffer+=decoder.decode();consume(buffer)
   }finally{await reader.cancel().catch(()=>{});reader.releaseLock()}
   const result=verified as Agent|null
   if(!result||result.status!=='completed'||!result.tools.red||!result.tools.blue)throw Error('Both actual tool outputs are required.')
   const red=result.tools.red as {stressed_coverage?:number},blue=result.tools.blue as {selected?:{stress_coverage?:number}}
   if(red.stressed_coverage!==proof.result.baseline_stress||blue.selected?.stress_coverage!==proof.result.selected.stress_coverage)throw Error('Agent evidence does not match the displayed scenario.')
   setAgent(result)
  }catch(e){setError(String(e))}finally{setBusy('')}
 }
 function download(){
  if(!proof)return
  const payload={schema:'backupproof-judge-proof-v1',scope:'Fictional modeled capacity; no measured hospital outcomes',...proof,specialist_audit:audit,live_agent_review:agent,exported_at:new Date().toISOString()}
  const url=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'}))
  const a=document.createElement('a');a.href=url;a.download='backupproof-judge-evidence.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
 }
 const labels=new Map(proof?.input.plan.nodes.map(n=>[n.id,n.label])??[])
 const failure=proof?.input.failures[0]
 const shared=proof?.result.shared.find(s=>s.resource===failure?.resource)
 const outage=proof?.result.baseline.timeline.find(t=>t.hour===failure?.start)
 const selected=proof?proof.input.plan.actions.filter(a=>proof.result.selected.ids.includes(a.id)):[]
 return <section className="jp" id="judge-demo">
  <small>JUDGE DEMONSTRATION · FIXED REPRODUCIBLE EXERCISE</small>
  <h2>Two backups. One hidden failure.</h2>
  <p>Discover why two backup providers can fail together, then see how an affordable independent alternative changes modeled continuity. No login, live weather or database needed.</p>
  <button disabled={!!busy} onClick={()=>void run()}>{busy==='scenario'?'Running actual solver…':'Run judge scenario'}</button>
  {error&&<p role="alert">{error}</p>}
  <JudgeGuide/>
  {proof&&<>
   <h3>Computed shared dependencies</h3>
   <XRayTimeline nodes={proof.input.plan.nodes} shared={proof.result.shared} frames={proof.result.baseline.timeline} initialHour={failure?.start??8}/>
   {shared&&failure&&outage?<div className="jp-graph">
    <p>Both providers inherit the same failed dependency. A second provider is not necessarily a second failure domain.</p>
    {selected.filter(a=>!shared.providers.includes(a.provider)).map(a=><article className="jp-good" key={a.id}><strong>{a.label} → {labels.get(a.provider)}</strong><span>+{a.extra_slots} modeled capacity units · {money(a.cost)} · {a.lead_days} days lead time</span></article>)}
   </div>:<p>No matching explicit common outage returned by the solver.</p>}
   <h3>2. Compare like for like</h3><Evidence kind="model"/>
   <p>Same fictional hospital, 72 hourly signals, outage schedule, budget and preparation window. Only the selected interventions change.</p>
   <div className="jp-metrics">
    <article><small>Original worst-case coverage</small><strong>{pct(proof.result.baseline_stress)}</strong></article>
    <article><small>Robust worst-case coverage</small><strong>{pct(proof.result.selected.stress_coverage)}</strong></article>
    <article><small>Modeled improvement</small><strong>{(proof.result.selected.stress_coverage-proof.result.baseline_stress).toFixed(2)} pp</strong></article>
   </div>
   <div className="jp-bars">{[['Original worst-case',proof.result.baseline_stress],['Improved worst-case',proof.result.selected.stress_coverage]].map(([label,value])=><div key={String(label)}><span>{label} · {pct(Number(value))}</span><progress max={100} value={Number(value)}/></div>)}</div>
   <p>Budget {money(proof.input.budget)} · spent {money(proof.result.selected.cost)} · remaining {money(proof.input.budget-proof.result.selected.cost)} · {proof.input.prep_days} preparation days.</p>
   <ul>{selected.map(a=><li key={a.id}>{a.label} — {money(a.cost)} · {a.lead_days} days</li>)}</ul>
   <p><strong>Residual risk:</strong> {pct(100-proof.result.selected.stress_coverage)} of worst-case modeled demand remains uncovered. This is not a hospital safety certification.</p>
   <details><summary>Inspect exact scenario inputs and solver output</summary><pre>{JSON.stringify(proof,null,2)}</pre></details>
   <BenchmarkPanel data={proof.result.benchmark}/>
   <AttendanceSensitivity demand={proof.result.improved.demand} covered={proof.result.improved.covered}/>
   <h3>3. Verify the evidence</h3>
   <p>Hosted review executes real AWS Strands SDK tools directly; it does not use LLM inference. Local edition additionally supports two genuine model-driven role agents.</p>
   <div className="jp-actions"><button disabled={!!busy} onClick={()=>void review()}>{busy==='audit'?'Executing tools…':'Verify five Strands tools'}</button><button disabled={!!busy||hosted} onClick={()=>void live()}>{busy==='agent'?'Running local role agents…':'Run genuine Red + Blue agents'}</button></div>
   {hosted&&<p>Live LLM agents require the local edition; hosted verification is independent of the presenter laptop.</p>}
   {Object.entries(progress).map(([role,status])=><p key={role}>{role}: {status}</p>)}
   {audit&&<><p role="status">{audit.records.length} verified Strands tools · SDK {audit.sdk_version}</p><p>Exact input hash: <code>{audit.input_sha256}</code></p>{audit.records.map(x=><details key={x.id}><summary>{x.role} — {x.tool}</summary><pre>{JSON.stringify(x.findings,null,2)}</pre><p>Output SHA-256: <code>{x.output_sha256}</code></p></details>)}</>}
   {agent&&<details open><summary>Both genuine role agent tool outputs verified ({agent.mode})</summary><pre>{JSON.stringify(agent,null,2)}</pre></details>}
   <h3>4. Take away the evidence</h3>
   <button disabled={!!busy} onClick={download}>Download judge evidence JSON</button> <a href="#winter-demo">Open full guided crisis workspace</a>
   <p>{proof.result.limitation} No external actions or approvals are performed.</p>
  </>}
  <WhatIfChat api={api}/>
  <h3>Explore the evidence</h3><p><a href="#winter-demo">Guided crisis workspace</a> · <a href="#regional-network">Regional network</a> · <a href="#assurance-validation">Validation and equity</a></p>
 </section>
}
