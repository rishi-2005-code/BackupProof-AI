import {useEffect,useRef,useState} from 'react'
import {Evidence} from './PremiumExperience'
type Portfolio={ids:string[];cost:number;stress_coverage:number;coverage:number;lead_days:number}
export type Benchmark={capacity_first:Portfolio;greedy:Portfolio;cp_sat:Portfolio;feasible_portfolios:number;gain_vs_capacity_first_pp:number;gain_vs_greedy_pp:number;method:string;limitation:string}
export function BenchmarkPanel({data}:{data:Benchmark}){
 return <section className="pe-section" aria-label="Optimizer benchmark"><Evidence kind="model"/><h3>CP-SAT vs simple planning</h3><p>Identical scenario and constraints · {data.feasible_portfolios} feasible portfolios</p><div className="pe-grid">{([['Capacity-first',data.capacity_first],['Marginal-gain greedy',data.greedy],['CP-SAT optimum',data.cp_sat]] as const).map(([name,p])=><article className="pe-chart" key={name}><small>{name}</small><strong className="pe-big">{p.stress_coverage.toFixed(2)}%</strong><progress value={p.stress_coverage} max={100}/><p>Nominal {p.coverage}% · ₹{p.cost.toLocaleString('en-IN')} · {p.lead_days} days</p><p>{p.ids.join(', ')||'No actions'}</p></article>)}</div><p>CP-SAT advantage: {data.gain_vs_capacity_first_pp.toFixed(2)} pp vs capacity-first; {data.gain_vs_greedy_pp.toFixed(2)} pp vs greedy.</p><p>{data.method} {data.limitation}</p></section>
}
const SOURCE='https://digital.nhs.uk/data-and-information/publications/statistical/hospital-outpatient-activity/2024-25/summary-reports'
export function AttendanceSensitivity({demand,covered}:{demand:number;covered:number}){
 const [rate,setRate]=useState(5.6)
 return <section className="pe-section" aria-label="Published no-show sensitivity"><Evidence kind="source"/><h3>Public-data attendance sensitivity</h3><p>England NHS outpatient did-not-attend rates: 6.2% (2019–20), 5.9% (2023–24), 5.6% (2024–25). <a href={SOURCE} target="_blank" rel="noreferrer">Official NHS summary</a></p><label className="pe-slider">External no-show scenario<select aria-label="External no-show scenario" value={rate} onChange={e=>setRate(Number(e.target.value))}>{[0,5.6,5.9,6.2].map(n=><option key={n} value={n}>{n}%</option>)}</select></label><Evidence kind="assumption"/><div className="pe-grid">{[['Modeled scheduled demand',demand],['Expected attendance demand',demand*(1-rate/100)],['Expected attended covered slots',covered*(1-rate/100)],['Expected attended uncovered demand',Math.max(0,demand-covered)*(1-rate/100)]].map(([label,value])=><article className="pe-chart" key={label}><small>{label}</small><strong className="pe-big">{Number(value).toFixed(2)}</strong></article>)}</div><p>Uniform independent no-show sensitivity applied to modeled scheduled appointments; not an Indian hospital estimate, actual attended volume, or calibrated failure probability. Does not reduce the solver's required reserved capacity or modify its coverage percentage.</p></section>
}
type Input={plan:{nodes:{id:string;label:string;kind:string;depends_on:string[];slots:number}[]};signals:unknown[];failures:{resource:string;start:number;end:number;availability:number}[];budget:number;prep_days:number;cascade?:boolean}
type Result={baseline_stress:number;selected:Portfolio;benchmark:Benchmark;improved:{covered:number;demand:number}}
type Turn={question:string;answer:string;result?:Result;trace?:string[]}
export default function WhatIfChat({api}:{api:string}){
 const [input,setInput]=useState<Input|null>(null),[query,setQuery]=useState(''),[turns,setTurns]=useState<Turn[]>([]),[busy,setBusy]=useState(false),[pending,setPending]=useState<Input|null>(null),[trace,setTrace]=useState<string[]>([])
 const controller=useRef<AbortController|null>(null)
 useEffect(()=>()=>controller.current?.abort(),[])
 async function run(next:Input,question:string){
  if(controller.current)return
  const ctrl=new AbortController();controller.current=ctrl;setBusy(true);setTrace(['Validated scenario inputs'])
  try{
   const r=await fetch(api+'/api/advanced/assess',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(next),signal:ctrl.signal})
   if(!r.ok)throw Error('Optimizer returned HTTP '+r.status)
   const result:Result=await r.json()
   if(!result.benchmark||!Number.isFinite(result.selected.stress_coverage))throw Error('Incomplete solver response')
   const records=['Validated scenario inputs','Executed POST /api/advanced/assess','Received CP-SAT result and comparative benchmark']
   setTrace(records);setInput(next);setPending(null);setTurns(t=>[...t,{question,answer:'With ₹'+next.budget.toLocaleString('en-IN')+' and '+next.prep_days+' preparation days, the modeled stressed coverage is '+result.selected.stress_coverage+'% (original '+result.baseline_stress+'%). Selected actions: '+(result.selected.ids.join(', ')||'none')+'.',result,trace:records}])
  }catch(e){if(!ctrl.signal.aborted)setTurns(t=>[...t,{question,answer:'Request failed: '+String(e)+'. The last verified scenario is unchanged.'}])}finally{controller.current=null;setBusy(false)}
 }
 async function start(){
  if(controller.current)return
  const ctrl=new AbortController();controller.current=ctrl;setBusy(true)
  try{const r=await fetch(api+'/api/advanced/demo',{signal:ctrl.signal});if(!r.ok)throw Error('Demo unavailable');const seed:Input=await r.json();controller.current=null;await run(seed,'Load the reference scenario')}catch(e){if(!ctrl.signal.aborted)setTurns(t=>[...t,{question:'Load reference scenario',answer:String(e)}]);controller.current=null;setBusy(false)}
 }
 function propose(q:string){
  if(!input||busy)return
  const text=q.trim().toLowerCase()
  const next:Input=structuredClone(input)
  const budget=text.match(/(?:budget\s*(?:to|of|=)?\s*|₹\s*)([\d,]+(?:\.\d+)?)\s*(lakh|lakhs|k)?\b/)
  const days=text.match(/(?:prep(?:aration)?\s*(?:days)?\s*(?:to|=)?\s*)(\d+)\s*(?:days)?\b/)
  const outage=text.match(/(?:road|corridor|transport)\s+(?:loss|outage)\s*(?:to|=)?\s*(\d+)\s*%/)
  const cascade=text.match(/^(?:turn\s+)?cascade\s+(on|off)$/)
  // Restrict grammar; do not silently infer unsupported free text or clinical requests.
  const supported=/^(?:set\s+)?(?:budget\s*(?:to|of|=)?\s*|₹\s*)[\d,]+(?:\.\d+)?\s*(?:lakh|lakhs|k)?$/.test(text)||/^(?:set\s+)?prep(?:aration)?\s*(?:days)?\s*(?:to|=)?\s*\d+\s*(?:days)?$/.test(text)||/^(?:set\s+)?(?:road|corridor|transport)\s+(?:loss|outage)\s*(?:to|=)?\s*\d+\s*%$/.test(text)||!!cascade
  if(!supported){setTurns(t=>[...t,{question:q,answer:'I support bounded scenario commands: budget 1.2 lakh, prep 7 days, road loss 80%, cascade on/off. Other requests are not interpreted.'}]);return}
  if(budget)next.budget=Number(budget[1].replaceAll(',',''))*(budget[2]?.startsWith('lakh')?100000:budget[2]==='k'?1000:1)
  if(days)next.prep_days=Number(days[1])
  if(outage){const loss=Number(outage[1]);if(loss>100){setTurns(t=>[...t,{question:q,answer:'Road loss must be between 0% and 100%.'}]);return}next.failures=[...next.failures.filter(f=>f.resource!=='road'),{resource:'road',start:8,end:12,availability:1-loss/100}]}
  if(cascade)next.cascade=cascade[1]==='on'
  if(!Number.isInteger(next.budget)||next.budget<0||next.budget>2000000||next.prep_days<0||next.prep_days>90){setTurns(t=>[...t,{question:q,answer:'Budget must be a whole number from ₹0 to ₹20,00,000; preparation 0–90 days.'}]);return}
  setPending(next);setTurns(t=>[...t,{question:q,answer:'Proposed change — budget ₹'+next.budget.toLocaleString('en-IN')+'; '+next.prep_days+' days; road availability '+((next.failures.find(f=>f.resource==='road')?.availability??1)*100).toFixed(0)+'% during hours 8–12; cascade '+(next.cascade?'on':'off')+'. Confirm to execute the real optimizer.'}])
 }
 return <section className="pe-section" aria-label="Scenario what-if chat"><Evidence kind="model"/><h3>What-if planning copilot</h3><p>Bounded, deterministic command interpreter with real optimizer tool execution. Not an LLM or autonomous clinical agent. Local model-driven Strands reviews remain available separately.</p>{!input&&<button disabled={busy} onClick={()=>void start()}>Initialize scenario chat</button>}<div aria-live="polite">{turns.map((t,i)=><article className="pe-chart" key={i}><small>Planner · {t.question}</small><p>{t.answer}</p>{t.trace&&<details><summary>Actual execution trace</summary>{t.trace.map(x=><p key={x}>{x}</p>)}</details>}{t.result&&<><BenchmarkPanel data={t.result.benchmark}/><AttendanceSensitivity demand={t.result.improved.demand} covered={t.result.improved.covered}/></>}</article>)}</div>{busy&&<p role="status">{trace[0]??'Loading reference scenario'} · awaiting API response</p>}{pending&&<div className="pe-actions"><button disabled={busy} onClick={()=>void run(pending,'Confirm proposed scenario')}>Run proposed scenario</button><button disabled={busy} onClick={()=>setPending(null)}>Discard change</button></div>}{input&&<><div className="pe-actions">{['budget 1.2 lakh','prep 7 days','road loss 80%','cascade on'].map(q=><button key={q} disabled={busy||!!pending} onClick={()=>propose(q)}>{q}</button>)}</div><form onSubmit={e=>{e.preventDefault();if(query.trim()){propose(query);setQuery('')}}}><label className="pe-slider">What-if command<input aria-label="What-if command" value={query} maxLength={100} onChange={e=>setQuery(e.target.value)} placeholder="budget 1.2 lakh" disabled={busy||!!pending}/></label><button disabled={busy||!!pending||!query.trim()}>Propose change</button></form></>}</section>
}
