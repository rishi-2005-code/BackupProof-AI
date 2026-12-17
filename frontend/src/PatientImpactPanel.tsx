import { useEffect, useRef, useState } from 'react'
import { HeartPulse, Clock, Users, Wallet } from 'lucide-react'
import './PatientImpactPanel.css'

type Plan = {covered_slots:number; uncovered_slots:number; coverage_percent:number; appointment_hours:number}
type Impact = {city:string; stress_label:string; requested_slots:number; slot_minutes:number; budget_inr:number; prep_days:number; spent_inr:number; remaining_budget_inr:number; baseline:Plan; nominal_plan:Plan; robust_plan:Plan; additional_covered_slots:number; additional_appointment_hours:number; shortfall_reduction_percent:number|null; cost_per_additional_slot_inr:number|null; selected_actions:{id:string;label:string;cost_inr:number;lead_days:number}[]; limitation:string}
const number=(n:number)=>n.toLocaleString('en-IN',{maximumFractionDigits:2})
const money=(n:number)=>'₹'+number(n)
const scenarios=[['cold_fog','Lucknow · Cold and fog'],['air_pollution','Delhi · Winter pollution'],['mountain_winter','Shimla · Mountain winter'],['festive','Mumbai · Festive season']]
const stresses=[['seasonal','Reference winter conditions'],['demand_surge','Demand surge +20%'],['availability_loss','Availability loss −20%'],['compound','Compound winter crisis']]

export default function PatientImpactPanel({api}:{api:string}) {
  const [scenario,setScenario]=useState('cold_fog')
  const [stress,setStress]=useState('seasonal')
  const [budget,setBudget]=useState('200000')
  const [days,setDays]=useState('14')
  const [minutes,setMinutes]=useState('30')
  const [data,setData]=useState<Impact|null>(null)
  const [error,setError]=useState('')
  const [busy,setBusy]=useState(false)
  const pending=useRef<AbortController|null>(null)
  useEffect(()=>()=>pending.current?.abort(),[])
  const valid=(v:string,low:number,high:number)=>v.trim()!==''&&Number.isInteger(Number(v))&&Number(v)>=low&&Number(v)<=high
  const ready=valid(budget,0,2000000)&&valid(days,0,90)&&valid(minutes,15,120)
  function clear(){setData(null);setError('')}
  async function run(){
    if(!ready||pending.current)return
    const ctrl=new AbortController();pending.current=ctrl;setBusy(true);clear()
    const timeout=window.setTimeout(()=>ctrl.abort(),20000)
    try{
      const query=new URLSearchParams({scenario,stress,budget_inr:budget,prep_days:days,slot_minutes:minutes})
      const res=await fetch(`${api}/api/patient-impact?${query}`,{signal:ctrl.signal})
      if(!res.ok)throw new Error(`Assessment failed (${res.status})`)
      const result:Impact=await res.json()
      if(!result.baseline||!result.robust_plan||!Array.isArray(result.selected_actions))throw new Error('Unexpected assessment response')
      if(!ctrl.signal.aborted)setData(result)
    }catch(e){if(pending.current===ctrl)setError(ctrl.signal.aborted?'Request timed out. Retry when the backend is ready.':e instanceof Error?e.message:'Assessment failed')}
    finally{window.clearTimeout(timeout);if(pending.current===ctrl){pending.current=null;setBusy(false)}}
  }
  return <section className="pi-panel" id="patient-impact">
    <div className="pi-kicker"><HeartPulse size={18}/> OPERATIONAL IMPACT / 10</div>
    <h2>Every appointment matters.</h2>
    <p className="pi-muted">Patient-impact intelligence · 72-hour synthetic healthcare capacity assessment</p>
    <div className="pi-controls">
      <label>Winter scenario<select disabled={busy} value={scenario} onChange={e=>{clear();setScenario(e.target.value)}}>{scenarios.map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label>
      <label>Stress case<select disabled={busy} value={stress} onChange={e=>{clear();setStress(e.target.value)}}>{stresses.map(([v,l])=><option key={v} value={v}>{l}</option>)}</select></label>
      <label>Budget (INR)<input disabled={busy} type="number" min={0} max={2000000} step={1} value={budget} onChange={e=>{clear();setBudget(e.target.value)}}/></label>
      <label>Preparation days<input disabled={busy} type="number" min={0} max={90} step={1} value={days} onChange={e=>{clear();setDays(e.target.value)}}/></label>
      <label>Average appointment (min)<input disabled={busy} type="number" min={15} max={120} step={1} value={minutes} onChange={e=>{clear();setMinutes(e.target.value)}}/></label>
      <button disabled={busy||!ready} onClick={()=>void run()}>{busy?'Calculating…':'Calculate impact'}</button>
    </div>
    {error&&<p role="alert" className="pi-error">{error}</p>}
    {!data&&!busy&&!error&&<p className="pi-muted">Choose a scenario and calculate to see the modeled operational benefit.</p>}
    {data&&<>
      <p className="pi-muted">{data.city} · {data.stress_label} · {data.slot_minutes} min/slot · {money(data.budget_inr)} budget</p>
      <div className="pi-metrics">
        <article><Users size={22}/><small>Additional covered slots</small><strong>+{number(data.additional_covered_slots)}</strong></article>
        <article><Clock size={22}/><small>Additional appointment-hours</small><strong>+{number(data.additional_appointment_hours)} h</strong></article>
        <article><HeartPulse size={22}/><small>Capacity shortfall reduction</small><strong>{data.shortfall_reduction_percent===null?'N/A':number(data.shortfall_reduction_percent)+'%'}</strong></article>
        <article><Wallet size={22}/><small>Cost per additional slot</small><strong>{data.cost_per_additional_slot_inr===null?'N/A':money(data.cost_per_additional_slot_inr)}</strong></article>
      </div>
      <div className="pi-chart"><h3>Appointment coverage vs. demand</h3><p className="pi-muted">{number(data.requested_slots)} modeled requested slots · same stress case for every plan</p>
        {[{name:'Original plan',p:data.baseline,color:'#fbbf24'},{name:'Nominal optimized plan',p:data.nominal_plan,color:'#38bdf8'},{name:'Robust defended plan',p:data.robust_plan,color:'#34d399'}].map(({name,p,color})=><div key={name} className="pi-row"><div><span>{name}</span><strong>{number(p.coverage_percent)}%</strong></div><div className="pi-track"><span style={{width:`${p.coverage_percent}%`,background:color}}/></div><p className="pi-muted">{number(p.covered_slots)} covered · {number(p.uncovered_slots)} uncovered</p></div>)}
      </div>
      <div className="pi-chart"><h3>Recommended operational improvements</h3><p className="pi-muted">Robust plan · {money(data.spent_inr)} allocated · {money(data.remaining_budget_inr)} unspent</p>
        {data.selected_actions.length===0?<p>No eligible improvements under these constraints.</p>:data.selected_actions.map(a=><div className="pi-action" key={a.id}><span>{a.label}<small>{a.lead_days} days lead time</small></span><strong>{money(a.cost_inr)}</strong></div>)}
      </div><p className="pi-muted">{data.limitation}</p>
    </>}
  </section>
}
