import { useEffect, useState } from 'react'
import { Wallet, SlidersHorizontal, CheckCircle, Clock, TrendingUp, Info, ArrowRight } from 'lucide-react'
import './OptimizerPanel.css'

type Action = { id: string; label: string; cost_inr: number; daily_slots: number; lead_days: number }
type Result = { scenario: string; city: string; label: string; solver: string; solver_status: string; duration_hours: number; budget_inr: number; prep_days: number; spent_inr: number; remaining_budget_inr: number; requested_slots: number; baseline_covered: number; optimized_covered: number; additional_slots_covered: number; baseline_coverage: number; optimized_coverage: number; cost_per_additional_slot_inr: number | null; selected_actions: Action[]; catalogue: (Action & { eligible: boolean; selected: boolean })[]; limitation: string }
const money = (n: number) => new Intl.NumberFormat('en-IN', {style:'currency',currency:'INR',maximumFractionDigits:2}).format(n)
const num = (n: number) => n.toLocaleString('en-IN', {maximumFractionDigits:2})
const scenarios = [['cold_fog','Lucknow — Cold and fog'],['air_pollution','Delhi — Air pollution'],['mountain_winter','Shimla — Mountain winter'],['festive','Mumbai — Festive season']]
export default function OptimizerPanel({api}:{api:string}) {
  const [budget,setBudget] = useState(800000)
  const [days,setDays] = useState(14)
  const [scenario,setScenario] = useState('cold_fog')
  const [request,setRequest] = useState({budget:800000,days:14,scenario:'cold_fog'})
  const [data,setData] = useState<Result|null>(null)
  const [loading,setLoading] = useState(true)
  const [error,setError] = useState('')
  useEffect(() => {
    const controller = new AbortController()
    async function run() {
      setLoading(true); setError(''); setData(null)
      try {
        const query = new URLSearchParams({budget_inr:String(request.budget),prep_days:String(request.days),scenario:request.scenario})
        const response = await fetch(`${api}/api/optimizer?${query}`,{signal:controller.signal})
        if(!response.ok) throw new Error(`HTTP ${response.status}`)
        const result: Result = await response.json()
        if(result.solver_status !== 'OPTIMAL' || !Array.isArray(result.catalogue) || !Array.isArray(result.selected_actions)) throw new Error('Unexpected optimizer response')
        if(!controller.signal.aborted) setData(result)
      } catch(e) {
        if(!controller.signal.aborted) setError(`Unable to optimize. Check the backend and retry. ${e instanceof Error ? e.message : ''}`)
      } finally { if(!controller.signal.aborted) setLoading(false) }
    }
    void run(); return () => controller.abort()
  },[api,request])
  const dirty = budget!==request.budget || days!==request.days || scenario!==request.scenario
  return <section className="opt-panel" id="budget-optimizer">
    <div className="opt-kicker"><Wallet size={17}/> OPTIMIZATION INTELLIGENCE / 07</div>
    <div className="opt-heading"><div><h2>Make every rupee count.</h2><p>Smart Budget Optimizer · Maximum modeled service coverage, minimum cost among equally effective plans.</p></div><span className="opt-chip">OR-Tools CP-SAT</span></div>
    <div className="opt-controls">
      <label>Available budget<strong>{money(budget)}</strong><input type="range" min="0" max="2000000" step="10000" value={budget} onChange={e=>setBudget(Number(e.target.value))}/><span className="opt-row"><small>₹0</small><small>₹20 lakh</small></span></label>
      <label>Preparation time<strong>{days} days</strong><input type="range" min="0" max="90" step="1" value={days} onChange={e=>setDays(Number(e.target.value))}/><span className="opt-row"><small>Today</small><small>90 days</small></span></label>
      <label>Winter scenario<select value={scenario} onChange={e=>setScenario(e.target.value)}>{scenarios.map(([id,label])=><option key={id} value={id}>{label}</option>)}</select></label>
      <button disabled={loading} onClick={()=>setRequest({budget,days,scenario})}><SlidersHorizontal size={17}/>{loading?'Solving…':'Optimize plan'}</button>
    </div>
    {dirty && <p className="opt-note" role="status">Settings changed. Select Optimize plan to calculate new results.</p>}
    {loading && <p className="opt-note" role="status">Solving budget and lead-time constraints…</p>}
    {error && <p className="error" role="alert">{error}</p>}
    {data && <>
      <div className="opt-result-head"><span>{data.city} · {data.label} · {data.prep_days} preparation days · {data.duration_hours}h model</span><span className="opt-chip good"><CheckCircle size={15}/> Optimal in model</span></div>
      <div className="opt-grid">{[
        ['Budget used',money(data.spent_inr)],['Budget remaining',money(data.remaining_budget_inr)],['Additional modeled slots',`+${num(data.additional_slots_covered)}`],['Cost per additional slot',data.cost_per_additional_slot_inr===null?'Not applicable':money(data.cost_per_additional_slot_inr)]
      ].map(([label,value])=><article key={label}><small>{label}</small><strong>{value}</strong></article>)}</div>
      <div className="opt-card"><h3><TrendingUp size={20}/> Coverage uplift</h3><div className="opt-big"><strong>{num(data.baseline_coverage)}%</strong><ArrowRight size={26}/><strong className="good">{num(data.optimized_coverage)}%</strong></div>
        {[{label:'Original plan',value:data.baseline_coverage,color:'#fbbf24'},{label:'Optimized plan',value:data.optimized_coverage,color:'#34d399'}].map(r=><div key={r.label} className="opt-coverage"><div className="opt-row"><span>{r.label}</span><strong>{num(r.value)}%</strong></div><div className="opt-track"><i style={{width:`${r.value}%`,background:r.color}}/></div></div>)}
        <p className="opt-note">{num(data.optimized_covered)} of {num(data.requested_slots)} modeled appointment slots covered, compared with {num(data.baseline_covered)} originally. These are capacity estimates, not actual patient outcomes.</p>
      </div>
      <div className="opt-card"><h3>Recommended action plan</h3><p className="opt-note">{data.selected_actions.length} selected actions · grouped by lead time</p>
      {data.selected_actions.length===0 && <p className="opt-note">No eligible action improves the modeled objective under these constraints.</p>}
      {[...data.selected_actions].sort((a,b)=>a.lead_days-b.lead_days || a.cost_inr-b.cost_inr).map(a=><div className="opt-action" key={a.id}><CheckCircle size={21} className="good"/><div><strong>{a.label}</strong><small>+{num(a.daily_slots)} nominal slots/day · <Clock size={12}/> {a.lead_days} day lead time</small></div><b>{money(a.cost_inr)}</b></div>)}
      </div>
      <details className="opt-card opt-details"><summary>Review all available improvements</summary>{data.catalogue.map(a=><div className="opt-action" key={a.id}><div><strong>{a.label}</strong><small>{money(a.cost_inr)} · {a.lead_days} days · +{a.daily_slots} nominal slots/day</small></div><b className={a.selected?'good':''}>{a.selected?'Selected':a.eligible?'Not selected':'Lead time exceeds limit'}</b></div>)}</details>
      <div className="opt-note"><Info size={16}/> {data.limitation}</div>
    </>}
  </section>
}
