import { useEffect, useRef, useState } from 'react'
import { ShieldAlert, ShieldCheck, Activity, Play, Clock } from 'lucide-react'
import './WarRoomPanel.css'
import {Evidence} from './PremiumExperience'
import LiveStress from './LiveStress'

type Case = { id: string; label: string; coverage: number; requested_slots: number; covered_slots: number }
type Plan = { cases: Case[]; worst_coverage: number }
type Action = { id: string; label: string; cost_inr: number; daily_slots: number; lead_days: number }
type Assessment = { scenario: string; budget_inr: number; prep_days: number; spent_inr: number; remaining_budget_inr: number; selected_actions: Action[]; feasible_plans_evaluated: number; baseline: Plan; nominal_plan: Plan; robust_plan: Plan; worst_case_gain_pp: number; method: string; limitation: string }
type Trace = { role: string; tool: string; status: string; duration_ms: number }
type AgentResult = { status: string; framework: string; model: string; mode: string; role_status: Record<string,string>; trace: Trace[]; blue: Assessment; red: Plan }
const scenarios = [['cold_fog','Lucknow · Cold and fog'],['air_pollution','Delhi · Winter pollution'],['mountain_winter','Shimla · Mountain winter'],['festive','Mumbai · Festive season']]
const money = (n: number) => n.toLocaleString('en-IN', {style:'currency',currency:'INR',maximumFractionDigits:0})
const percent = (n: number) => `${n.toFixed(2)}%`

export default function WarRoomPanel({api}: {api:string}) {
  const [scenario,setScenario] = useState('cold_fog')
  const [budget,setBudget] = useState('200000')
  const [days,setDays] = useState('14')
  const [busy,setBusy] = useState<'math'|'agents'|null>(null)
  const [elapsed,setElapsed] = useState(0)
  const [error,setError] = useState('')
  const [result,setResult] = useState<Assessment|null>(null)
  const [agent,setAgent] = useState<AgentResult|null>(null)
  const pending = useRef<AbortController|null>(null)
  useEffect(()=>()=>pending.current?.abort(),[])
  useEffect(()=>{
    if (!busy) return
    const start=Date.now()
    const timer=window.setInterval(()=>setElapsed(Math.floor((Date.now()-start)/1000)),1000)
    return ()=>window.clearInterval(timer)
  },[busy])
  const valid = budget.trim()!=='' && days.trim()!=='' && Number.isInteger(Number(budget)) && Number(budget)>=0 && Number(budget)<=2000000 && Number.isInteger(Number(days)) && Number(days)>=0 && Number(days)<=90
  function reset() {setResult(null);setAgent(null);setError('')}
  async function run(mode:'math'|'agents') {
    if (!valid || pending.current) return
    const ctrl=new AbortController(); pending.current=ctrl
    reset();setBusy(mode);setElapsed(0)
    const timeout=window.setTimeout(()=>ctrl.abort(),mode==='agents'?315000:20000)
    const query=new URLSearchParams({scenario,budget_inr:budget,prep_days:days})
    try {
      const res=await fetch(`${api}/api/tabletop${mode==='agents'?'/agents':''}?${query}`,{method:mode==='agents'?'POST':'GET',signal:ctrl.signal})
      const value=await res.json()
      if (!res.ok) throw new Error(typeof value.detail==='string'?value.detail:`Request failed (${res.status})`)
      const data:Assessment=mode==='agents'?value.blue:value
      if (!data || data.scenario!==scenario || data.budget_inr!==Number(budget) || data.prep_days!==Number(days) || !Array.isArray(data.baseline?.cases) || !Array.isArray(data.robust_plan?.cases) || !Array.isArray(data.nominal_plan?.cases) || !Array.isArray(data.selected_actions)) throw new Error('Unexpected assessment response.')
      if (mode==='agents') {
        const a=value as AgentResult
        if (a.status!=='tools_verified' || !Array.isArray(a.trace) || ![['Red Team','challenge_plan'],['Blue Team','defend_plan']].every(([role,tool])=>a.trace.some(t=>t.role===role && t.tool===tool && t.status==='completed'))) throw new Error('Both required agent tool records were not verified.')
        if (!ctrl.signal.aborted) setAgent(a)
      }
      if (!ctrl.signal.aborted) setResult(data)
    } catch(e) {
      setError(ctrl.signal.aborted?'Request stopped or timed out. A server-side agent may still be finishing.':e instanceof Error?e.message:'Assessment failed.')
    } finally {
      window.clearTimeout(timeout);pending.current=null;setBusy(null)
    }
  }
  return <section id="winter-war-room" className="wr-panel">
    <div className="wr-kicker"><Activity size={17}/> MULTI-AGENT INTELLIGENCE / 09</div>
    <h2>Winter Crisis War Room</h2><div className="pe-duel"><article><ShieldAlert size={26}/><small>RED TEAM / ATTACK</small><b>Expose shared failure domains</b></article><article><ShieldCheck size={26}/><small>BLUE TEAM / DEFENCE</small><b>Optimize resilient interventions</b></article></div><Evidence kind="model"/><p className="wr-muted">Challenge the plan. Compare defenses. Inspect the evidence.</p>
    <div className="wr-controls">
      <label>Winter scenario<select disabled={!!busy} value={scenario} onChange={e=>{setScenario(e.target.value);reset()}}>{scenarios.map(([key,label])=><option key={key} value={key}>{label}</option>)}</select></label>
      <label>Budget (INR)<input disabled={!!busy} type="number" min="0" max="2000000" step="1" value={budget} onChange={e=>{setBudget(e.target.value);reset()}}/></label>
      <label>Preparation days<input disabled={!!busy} type="number" min="0" max="90" step="1" value={days} onChange={e=>{setDays(e.target.value);reset()}}/></label>
      {import.meta.env.VITE_PUBLIC_DEMO === "true"&&<p>{import.meta.env.VITE_HOSTED_DEMO === "true"?"Live agents run in the local edition.":"Open live guided review:"} <a href="#winter-demo">Red / Blue Team assessment ↗</a></p>}<div className="wr-buttons"><button disabled={!valid||!!busy} onClick={()=>void run('math')}><Activity size={16}/> Quick stress test</button><button className="wr-primary" disabled={import.meta.env.VITE_PUBLIC_DEMO === "true"||!valid||!!busy} onClick={()=>void run('agents')}><Play size={16}/> Run both Strands agents</button></div>
    </div>
    {!valid && <p role="alert" className="wr-error">Enter a whole budget of ₹0–20,00,000 and 0–90 preparation days.</p>}
    {busy && <div className="wr-progress" role="status"><Clock size={20}/><div><strong>{busy==='agents'?'Local two-agent assessment':'Computing stress scenarios'} · {elapsed}s</strong><p>Awaiting backend results. Recorded tool events appear after completion, not as a simulated live feed.</p></div></div>}
    {error && <p className="wr-error" role="alert">{error}</p>}
    {!busy&&!result&&!error&&<p className="wr-muted">Quick stress test uses deterministic calculations only. Run both Strands agents to verify local AI tool execution. No inference starts automatically.</p>}
    {result&&<>
      <div className="wr-status">{agent?`${agent.framework} · ${agent.model} · verified tool execution`:'Deterministic stress test · no AI calls'}</div>
      <div className="wr-duel"><article className="wr-red"><ShieldAlert size={30}/><h3>Red Team · Original plan</h3><small>Worst-case modeled coverage</small><strong>{percent(result.baseline.worst_coverage)}</strong></article><article className="wr-blue"><ShieldCheck size={30}/><h3>Blue Team · Robust plan</h3><small>Worst-case modeled coverage</small><strong>{percent(result.robust_plan.worst_coverage)}</strong></article></div>
      <div className="wr-metrics">{[['Worst-case gain',`${result.worst_case_gain_pp.toFixed(2)} pp`],['Recommended spend',money(result.spent_inr)],['Budget remaining',money(result.remaining_budget_inr)],['Feasible plans assessed',String(result.feasible_plans_evaluated)]].map(([label,value])=><article key={label}><small>{label}</small><strong>{value}</strong></article>)}</div>
      <div className="wr-card"><h3>Four stress scenarios</h3><p className="wr-muted">Appointment coverage over 72 hours · original, nominal and robust plans</p><div className="wr-legend"><span>Original</span><span>Nominal optimizer</span><span>Robust optimizer</span></div>
      {result.baseline.cases.map(c=>{const nominal=result.nominal_plan.cases.find(r=>r.id===c.id);const robust=result.robust_plan.cases.find(r=>r.id===c.id);return <div className="wr-case" key={c.id}><h4>{c.label}</h4>{[{label:'Original',v:c.coverage,color:'#fb7185'},{label:'Nominal',v:nominal?.coverage,color:'#60a5fa'},{label:'Robust',v:robust?.coverage,color:'#34d399'}].map(s=><div className="wr-bar-row" key={s.label}><span>{s.label}</span><div className="wr-track"><i style={{width:`${Math.max(0,Math.min(100,s.v??0))}%`,background:s.color}}/></div><b>{s.v===undefined?'N/A':percent(s.v)}</b></div>)}</div>})}</div>
      <div className="wr-card"><h3>Defensive action plan</h3>{result.selected_actions.length===0&&<p>No improvements selected under the supplied constraints.</p>}{result.selected_actions.map(a=><div key={a.id} className="wr-action"><div><strong>{a.label}</strong><small>{a.lead_days} days lead time · +{a.daily_slots} nominal slots/day</small></div><b>{money(a.cost_inr)}</b></div>)}</div>
      {agent&&<div className="wr-card"><h3>Recorded Strands execution</h3><p className="wr-muted">Actual tool durations exclude model generation. Repeated tool requests may be deduplicated by the backend.</p>{agent.trace.map((t,i)=><details key={`${t.role}-${i}`} className="wr-trace"><summary>{t.role} · {t.tool} <span>{t.status} · {t.duration_ms.toFixed(2)} ms</span></summary><pre>{JSON.stringify(t.role==='Red Team'?agent.red:agent.blue,null,2)}</pre></details>)}<p className="wr-muted">Model completion: Red {agent.role_status?.red??'unknown'} · Blue {agent.role_status?.blue??'unknown'}</p></div>}
      <details className="wr-card"><summary>Methodology and limitations</summary><p>{result.method}</p><p>{result.limitation}</p><p>Robust optimization covers only the four predefined stress cases and eligible catalogue actions. It is not a guarantee of hospital safety.</p></details>
    </>}
    <LiveStress api={api}/>
    <p className="wr-muted">Synthetic planning exercise · local computation · no Bedrock invocation.</p>
  </section>
}
