import { useState } from 'react'
import './ArchivePanel.css'

const PUBLIC_DEMO = import.meta.env.VITE_PUBLIC_DEMO === 'true'
type Assessment = { city: string; stress_label: string; budget_inr: number; prep_days: number; spent_inr: number; baseline: {coverage_percent:number}; robust_plan:{coverage_percent:number}; additional_covered_slots:number }
type RecordItem = {assessment_id:string; created_at:string; assessment:Assessment}
const money = (n:number) => '₹'+n.toLocaleString('en-IN')
export default function ArchivePanel({api}:{api:string}) {
  const [scenario,setScenario]=useState('cold_fog')
  const [stress,setStress]=useState('seasonal')
  const [budget,setBudget]=useState(200000)
  const [days,setDays]=useState(14)
  const [records,setRecords]=useState<RecordItem[]>([])
  const [busy,setBusy]=useState(false)
  const [message,setMessage]=useState('Load history or save a new synthetic assessment.')
  async function request(save:boolean) {
    setBusy(true); setMessage(save?'Calculating and saving…':'Loading archive…')
    try {
      if(PUBLIC_DEMO){
        if(!save){setMessage('Showing this browser session only.');return}
        const query=new URLSearchParams({scenario,stress,budget_inr:String(budget),prep_days:String(days),slot_minutes:'30'})
        const response=await fetch(`${api}/api/patient-impact?${query}`)
        if(!response.ok)throw new Error('Calculation failed.')
        const assessment:Assessment=await response.json()
        const row={assessment_id:crypto.randomUUID(),created_at:new Date().toISOString(),assessment}
        setRecords(old=>[row,...old].slice(0,20));setMessage('Saved in this browser session only; no server write.');return
      }
      if(save){
        const res=await fetch(`${api}/api/assessment-archive`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({scenario,stress,budget_inr:budget,prep_days:days,slot_minutes:30})})
        if(!res.ok) throw new Error(`Save failed (HTTP ${res.status}). Check DynamoDB Local.`)
        const row:RecordItem=await res.json()
        setRecords(old=>[row,...old.filter(r=>r.assessment_id!==row.assessment_id)].slice(0,20))
        setMessage('Assessment saved to DynamoDB Local.');
      }else{
        const res=await fetch(`${api}/api/assessment-archive`)
        if(!res.ok) throw new Error(`Load failed (HTTP ${res.status}). Check DynamoDB Local.`)
        const result=await res.json(); setRecords(result.records); setMessage('Archive loaded from DynamoDB Local.')
      }
    }catch(e){setMessage(e instanceof Error?e.message:'Archive unavailable.')}
    finally{setBusy(false)}
  }
  return <section className="archive-panel" id="assessment-archive">
    <div className="archive-kicker">AWS STORAGE / 12</div><h2>Assessment Archive</h2><p>{PUBLIC_DEMO?"Public session archive — calculations stay in this page until refreshed.":"Save reproducible winter planning results in DynamoDB Local."}</p>
    <div className="archive-controls">
      <label>City scenario<select value={scenario} onChange={e=>setScenario(e.target.value)}><option value="cold_fog">Lucknow · Cold and fog</option><option value="air_pollution">Delhi · Air pollution</option><option value="mountain_winter">Shimla · Mountain winter</option><option value="festive">Mumbai · Festive</option></select></label>
      <label>Stress scenario<select value={stress} onChange={e=>setStress(e.target.value)}><option value="seasonal">Reference winter</option><option value="demand_surge">Demand surge</option><option value="availability_loss">Availability loss</option><option value="compound">Compound crisis</option></select></label>
      <label>Budget (₹)<input type="number" min={0} max={2000000} value={budget} onChange={e=>setBudget(Number(e.target.value))}/></label>
      <label>Preparation days<input type="number" min={0} max={90} value={days} onChange={e=>setDays(Number(e.target.value))}/></label>
      <button disabled={busy||!Number.isInteger(budget)||budget<0||budget>2000000||!Number.isInteger(days)||days<0||days>90} onClick={()=>void request(true)}>Calculate & save</button>
      <button disabled={busy} onClick={()=>void request(false)}>Load history</button>
    </div><p className="archive-message" role="status">{message}</p>
    <div className="archive-records">{records.map(r=><article key={r.assessment_id}>
      <header><strong>{r.assessment.city} · {r.assessment.stress_label}</strong><small>{new Date(r.created_at).toLocaleString()}</small></header>
      <div className="archive-grid"><div><small>Original coverage</small><strong>{r.assessment.baseline.coverage_percent}%</strong></div><div><small>Robust coverage</small><strong>{r.assessment.robust_plan.coverage_percent}%</strong></div><div><small>Spend / budget</small><strong>{money(r.assessment.spent_inr)} / {money(r.assessment.budget_inr)}</strong></div><div><small>Additional slots</small><strong>{r.assessment.additional_covered_slots}</strong></div></div>
      <details><summary>Assessment details</summary><pre>{JSON.stringify(r,null,2)}</pre></details>
    </article>)}</div><p className="archive-note">{PUBLIC_DEMO?"Session-only records; no shared database access.":"Local development storage only. Latest 20 records; synthetic inputs and computed outputs, not patient data. No authentication or production data safeguards."} Appointment duration fixed at 30 minutes in this view.</p>
  </section>
}
