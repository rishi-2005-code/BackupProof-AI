import { useEffect, useRef, useState } from 'react'
import { BrainCircuit, CheckCircle, Play, Clock, ShieldCheck } from 'lucide-react'
import './AgentPanel.css'

type Action = { id: string; label: string; cost_inr: number; daily_slots: number; lead_days: number }
type Coverage = { total_demand: number; baseline_coverage: number; improved_coverage: number }
type Plan = { solver_status: string; budget_inr: number; prep_days: number; spent_inr: number; remaining_budget_inr: number; optimized_coverage: number; additional_slots_covered: number; selected_actions: Action[] }
type Trace = { tool: string; status: string; duration_ms: number; output: unknown }
type Assessment = { framework: string; model: string; mode: string; status: string; scenario: string; trace: Trace[]; results: { assess_winter_coverage: Coverage; recommend_budget_plan: Plan }; limitation: string }
const cities = [['cold_fog','Lucknow — Cold and fog'],['air_pollution','Delhi — Air pollution'],['mountain_winter','Shimla — Mountain winter'],['festive','Mumbai — Festive season']]
const money = (n: number) => n.toLocaleString('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 })
const labels: Record<string,string> = { assess_winter_coverage: 'Winter coverage simulation', recommend_budget_plan: 'OR-Tools budget optimization' }

export default function AgentPanel({ api }: { api: string }) {
  const [scenario, setScenario] = useState('cold_fog')
  const [budget, setBudget] = useState(200000)
  const [days, setDays] = useState(14)
  const [busy, setBusy] = useState(false)
  const [elapsed, setElapsed] = useState(0)
  const [error, setError] = useState('')
  const [result, setResult] = useState<Assessment | null>(null)
  const controller = useRef<AbortController | null>(null)
  useEffect(() => () => controller.current?.abort(), [])
  useEffect(() => {
    if (!busy) return
    const start = Date.now()
    const timer = window.setInterval(() => setElapsed(Math.floor((Date.now() - start)/1000)), 1000)
    return () => window.clearInterval(timer)
  }, [busy])

  async function run() {
    if (controller.current) return
    const ctrl = new AbortController()
    controller.current = ctrl
    setBusy(true); setElapsed(0); setError(''); setResult(null)
    const timeout = window.setTimeout(() => ctrl.abort(), 195000)
    const query = new URLSearchParams({ scenario, budget_inr: String(budget), prep_days: String(days) })
    try {
      const response = await fetch(`${api}/api/agent/assess?${query}`, {method: 'POST', signal: ctrl.signal})
      const data = await response.json()
      if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : `Request failed (${response.status})`)
      const value = data as Assessment
      const required = ['assess_winter_coverage', 'recommend_budget_plan']
      if (value.status !== 'completed' || !Array.isArray(value.trace) || !required.every(t => value.trace.some(r => r.tool === t && r.status === 'completed')) || !value.results?.assess_winter_coverage || !value.results?.recommend_budget_plan) throw new Error('Both computational tools must complete before displaying results.')
      if (!ctrl.signal.aborted) setResult(value)
    } catch (e) {
      setError(ctrl.signal.aborted ? 'Request timed out. The server may still be finishing the assessment.' : e instanceof Error ? e.message : 'Assessment failed.')
    } finally {
      window.clearTimeout(timeout)
      controller.current = null
      setBusy(false)
    }
  }
  const coverage = result?.results.assess_winter_coverage
  const plan = result?.results.recommend_budget_plan
  const valid = Number.isInteger(budget) && budget >= 0 && budget <= 2000000 && Number.isInteger(days) && days >= 0 && days <= 90

  return <section className="ag-panel" id="strands-intelligence">
    <header className="ag-header"><div><div className="ag-kicker"><BrainCircuit size={18}/> AGENTIC INTELLIGENCE / 08</div><h2>Strands Intelligence Centre</h2><p>Local AI orchestration. Measurable computational evidence.</p></div><span className="ag-provider">AWS Strands · Qwen3:4b · Local</span></header>
    <div className="ag-controls">
      <label>Winter scenario<select disabled={busy} value={scenario} onChange={e=>setScenario(e.target.value)}>{cities.map(([id,label])=><option key={id} value={id}>{label}</option>)}</select></label>
      <label>Budget (INR)<input disabled={busy} type="number" min="0" max="2000000" step="1" value={budget} onChange={e=>setBudget(e.target.value === '' ? NaN : Number(e.target.value))}/></label>
      <label>Preparation days<input disabled={busy} type="number" min="0" max="90" step="1" value={days} onChange={e=>setDays(e.target.value === '' ? NaN : Number(e.target.value))}/></label>
      {import.meta.env.VITE_PUBLIC_DEMO === "true"&&<p>{import.meta.env.VITE_HOSTED_DEMO === "true"?"Live inference is available in the local edition.":"Open live guided Strands review:"} <a href="#winter-demo">Guided assessment ↗</a></p>}<button disabled={import.meta.env.VITE_PUBLIC_DEMO === "true"||busy || !valid} onClick={()=>void run()}><Play size={16}/> {busy ? 'Assessment running' : 'Run Strands assessment'}</button>
    </div>
    {busy && <div className="ag-progress" role="status"><Clock size={20}/><div><strong>Local agent processing · {elapsed}s elapsed</strong><p>Awaiting the server response. Tool records appear after completion; no simulated progress.</p></div></div>}
    {error && <div className="ag-error" role="alert">{error}</div>}
    {!busy && !result && !error && <p className="ag-note">Run an assessment to execute the simulation and optimizer through Strands. No automatic inference on page load.</p>}
    {result && coverage && plan && <>
      <div className="ag-verified"><ShieldCheck size={22}/> Both required tools completed <span>{result.framework} · {result.model}</span></div>
      <p className="ag-note">{cities.find(c=>c[0]===result.scenario)?.[1] ?? result.scenario} · {money(plan.budget_inr)} budget · {plan.prep_days} days</p>
      <div className="ag-metrics">{[['Original coverage',`${coverage.baseline_coverage}%`],['Improved coverage',`${coverage.improved_coverage}%`],['Optimized coverage',`${plan.optimized_coverage}%`],['Additional modeled slots',`+${plan.additional_slots_covered}`],['Recommended spending',money(plan.spent_inr)],['Budget remaining',money(plan.remaining_budget_inr)]].map(([name,value])=><article key={name}><small>{name}</small><strong>{value}</strong></article>)}</div>
      <div className="ag-card"><h3>Recorded tool execution</h3><p className="ag-note">Actual tool durations; excludes model generation and orchestration time.</p>{result.trace.map((t,i)=><details key={`${t.tool}-${i}`} className="ag-trace"><summary><CheckCircle size={19}/><span>{labels[t.tool] ?? t.tool}</span><b>{t.status} · {t.duration_ms.toFixed(2)} ms</b></summary><pre>{JSON.stringify(t.output,null,2)}</pre></details>)}</div>
      <div className="ag-card"><h3>Recommended action plan</h3><p className="ag-note">Solver status: {plan.solver_status}</p>{plan.selected_actions.length === 0 && <p>No improvements selected under the supplied constraints.</p>}{plan.selected_actions.map(a=><div className="ag-action" key={a.id}><div><strong>{a.label}</strong><small>{a.lead_days} day lead time · +{a.daily_slots} nominal slots/day</small></div><b>{money(a.cost_inr)}</b></div>)}</div>
      <div className="ag-card"><h3>Evidence-based assessment summary</h3><p>The optimizer estimates {plan.optimized_coverage}% appointment coverage, compared with {coverage.baseline_coverage}% under the original plan, using {money(plan.spent_inr)} of the {money(plan.budget_inr)} budget.</p><p className="ag-note">Generated directly from recorded tool results, not unverified model prose.</p></div>
      <p className="ag-note">{result.limitation} No live hospital safety or clinical outcome claims.</p>
    </>}
  </section>
}
