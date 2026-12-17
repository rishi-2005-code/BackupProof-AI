import {useEffect,useState} from 'react'
import './JudgeProof.css'
import {CascadeReplay,Evidence} from './PremiumExperience'
type Input={plan:{nodes:{id:string;label:string;kind:string;depends_on:string[]}[]};signals:unknown[];failures:{resource:string;start:number;end:number;availability:number}[];budget:number;prep_days:number;cascade:boolean}
type Event={wave:number;provider:string;offered:number;capacity_before:number;capacity_after:number}
type Result={baseline_stress:number;selected:{stress_coverage:number;cost:number};baseline:{coverage:number;timeline:{hour:number;cascade_events:Event[]}[]};improved:{coverage:number;timeline:{hour:number;cascade_events:Event[]}[]}}
export default function LiveStress({api}:{api:string}){
 const [seed,setSeed]=useState<Input|null>(null),[severity,setSeverity]=useState(80),[resource,setResource]=useState('road'),[cascade,setCascade]=useState(true),[result,setResult]=useState<Result|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState('')
 async function start(){setBusy(true);setError('');try{const r=await fetch(api+'/api/advanced/demo');if(!r.ok)throw Error('Scenario unavailable');setSeed(await r.json())}catch(e){setError(String(e));setBusy(false)}}
 useEffect(()=>{
  if(!seed)return
  const ctrl=new AbortController()
  setResult(null);setBusy(true);setError('')
  const timer=window.setTimeout(async()=>{
   try{
    const plan={...seed.plan,nodes:seed.plan.nodes.map(n=>resource==='staff'&&n.id==='a'?{...n,depends_on:[...new Set([...n.depends_on,'staff'])]}:n)}
    const input={...seed,plan,cascade,failures:[{resource,start:8,end:16,availability:1-severity/100}]}
    const r=await fetch(api+'/api/advanced/assess',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(input),signal:ctrl.signal})
    if(!r.ok)throw Error('Stress calculation failed: '+r.status)
    const data=await r.json();if(!ctrl.signal.aborted)setResult(data)
   }catch(e){if(!ctrl.signal.aborted)setError(String(e))}finally{if(!ctrl.signal.aborted)setBusy(false)}
  },650)
  return ()=>{window.clearTimeout(timer);ctrl.abort()}
 },[api,seed,severity,resource,cascade])
 const events=result?.baseline.timeline.flatMap(t=>t.cascade_events.map(e=>({...e,hour:t.hour})))??[]
 return <section className="jp" aria-label="Live attack lab"><h3>Live attack lab · shared resource and overload</h3><p>Fictional Lucknow exercise; adjust one resource outage during hours 8–16. The staff variant explicitly makes both providers share one staffing pool. The Red Team computation is deterministic, not an LLM call.</p>
 {!seed?<button disabled={busy} onClick={()=>void start()}>Load live stress laboratory</button>:<>
 <label>Shared resource <select value={resource} onChange={e=>setResource(e.target.value)}><option value="road">Transport corridor</option><option value="staff">Shared staff pool (variant)</option></select></label>
 <p><label>Resource loss: {severity}% <input aria-label="Resource loss" type="range" min={0} max={100} step={10} value={severity} onChange={e=>setSeverity(Number(e.target.value))}/></label></p>
 <p><label><input type="checkbox" checked={cascade} onChange={e=>setCascade(e.target.checked)}/> Enable secondary overload propagation</label></p>
 <p>Assumption: load above 110% of available capacity derates that provider by 25% once per hour; demand can shift only along existing service links. Not a calibrated operational law.</p>
 </>}
 {busy&&<p role="status">Recomputing attack and robust portfolio…</p>}{error&&<p role="alert">{error}</p>}
 {result&&<><Evidence kind="model"/><div className="pe-duel"><article><small>Red · stressed original</small><strong>{result.baseline_stress}%</strong></article><article><small>Blue · stressed optimized</small><strong>{result.selected.stress_coverage}%</strong></article></div><p>Original overload events (nominal): <b>{events.length}</b></p><CascadeReplay key={resource+severity+String(cascade)} events={events} labels={Object.fromEntries(seed?.plan.nodes.map(n=>[n.id,n.label])??[])}/><p>Original nominal coverage {result.baseline.coverage}% → optimized {result.improved.coverage}% · portfolio ₹{result.selected.cost.toLocaleString('en-IN')}</p><details><summary>Inspect propagated overloads (nominal)</summary>{events.length?<table><thead><tr><th>Hour / wave</th><th>Provider</th><th>Offered</th><th>Capacity before → after</th></tr></thead><tbody>{events.map((e,i)=><tr key={i}><td>{e.hour} / {e.wave}</td><td>{seed?.plan.nodes.find(n=>n.id===e.provider)?.label??e.provider}</td><td>{e.offered}</td><td>{e.capacity_before} → {e.capacity_after}</td></tr>)}</tbody></table>:<p>No secondary overload events under these assumptions.</p>}</details></>}
 </section>
}
