import { useEffect, useState } from 'react'
import { Activity, SlidersHorizontal, Target, Info, RefreshCw } from 'lucide-react'
import './DecisionPanel.css'

type Factor = { factor: string; label: string; minus_20_coverage: number; plus_20_coverage: number; minus_20_change_pp: number; plus_20_change_pp: number; impact_range_pp: number }
type Assessment = { reference_coverage: number; factors: Factor[]; most_sensitive_factor: string }
type Sensitivity = { baseline: Assessment; improved: Assessment; variation_percent: number; method: string; limitation: string }
type Gap = { declared_target: number; original_coverage: number; improved_coverage: number; original_gap_pp: number; remaining_gap_pp: number; gap_closed_pp: number; gap_reduction_percent: number; target_met: boolean; additional_slots_covered: number; limitation: string }
const scenarios = [ ['cold_fog','Lucknow — Cold and fog'], ['air_pollution','Delhi — Air pollution'], ['mountain_winter','Shimla — Mountain winter'], ['festive','Mumbai — Festive season'] ]
const fmt = (n: number) => n.toFixed(2)
const signed = (n: number) => `${n > 0 ? '+' : ''}${fmt(n)}`

export default function DecisionPanel({ api }: { api: string }) {
  const [scenario, setScenario] = useState('cold_fog')
  const [plan, setPlan] = useState<'baseline' | 'improved'>('baseline')
  const [target, setTarget] = useState(100)
  const [applied, setApplied] = useState({ scenario: 'cold_fog', target: 100 })
  const [data, setData] = useState<{ sensitivity: Sensitivity; gap: Gap } | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      setLoading(true); setError(''); setData(null)
      try {
        const query = `scenario=${encodeURIComponent(applied.scenario)}`
        const responses = await Promise.all([
          fetch(`${api}/api/sensitivity?${query}`, { signal: controller.signal }),
          fetch(`${api}/api/plan-reality?${query}&declared_target=${applied.target}`, { signal: controller.signal })
        ])
        if (responses.some(r => !r.ok)) throw new Error('Assessment unavailable')
        const [sensitivity, gap] = await Promise.all(responses.map(r => r.json()))
        if (!controller.signal.aborted) setData({ sensitivity, gap })
      } catch {
        if (!controller.signal.aborted) setError('Unable to load assessments. Check the backend on port 8080 and try again.')
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }
    void load()
    return () => controller.abort()
  }, [api, applied])
  const assessment = data?.sensitivity[plan]
  const scale = Math.max(1, ...(assessment?.factors ?? []).flatMap(f => [Math.abs(f.minus_20_change_pp), Math.abs(f.plus_20_change_pp)]))
  const dirty = target !== applied.target || scenario !== applied.scenario
  const gap = data?.gap
  return (
    <section className="decision-panel" id="decision-intelligence">
      <div className="decision-kicker"><SlidersHorizontal size={16}/> DECISION INTELLIGENCE / 06</div>
      <h2>From uncertainty to decisions.</h2>
      <p className="decision-muted">Explore the assumptions behind your winter preparedness plan.</p>
      <div className="decision-controls">
        <label>Winter scenario<select value={scenario} onChange={e => setScenario(e.target.value)}>{scenarios.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</select></label>
        <label>Declared service coverage target <strong>{target}%</strong><input type="range" min="0" max="100" step="1" value={target} onChange={e => setTarget(Number(e.target.value))}/></label>
        <button disabled={loading} onClick={() => setApplied({scenario, target})}><RefreshCw size={16}/>{loading ? 'Calculating…' : 'Apply assessment'}</button>
      </div>
      {dirty && <p className="decision-muted" role="status">Unapplied changes — select Apply assessment to update results.</p>}
      {error && <p className="error" role="alert">{error}</p>}
      {loading && <p className="decision-muted" role="status">Calculating sensitivity and target gaps…</p>}
      {data && assessment && gap && <>
        <p className="decision-context">{scenarios.find(s => s[0] === applied.scenario)?.[1]} · Applied target {applied.target}% · Synthetic model</p>
        <div className="decision-card" id="sensitivity">
          <div className="decision-head"><div><h3><Activity size={19}/> Sensitivity analysis</h3><p className="decision-muted">One assumption at a time, ±{data.sensitivity.variation_percent}%</p></div><div className="decision-toggle"><button aria-pressed={plan === 'baseline'} onClick={() => setPlan('baseline')}>Original</button><button aria-pressed={plan === 'improved'} onClick={() => setPlan('improved')}>Improved</button></div></div>
          <div className="decision-highlight"><span>Most sensitive assumption</span><strong>{assessment.most_sensitive_factor}</strong><small>Reference coverage: {fmt(assessment.reference_coverage)}%</small></div>
          <div className="decision-axis"><span>−{fmt(scale)} pp</span><span>0</span><span>+{fmt(scale)} pp</span></div>
          {assessment.factors.map(f => {
            const points = [ { label: '−20% input', delta: f.minus_20_change_pp }, { label: '+20% input', delta: f.plus_20_change_pp } ]
            return <div className="decision-factor" key={f.factor}>
              <div className="decision-row"><strong>{f.label}</strong><small>{fmt(f.impact_range_pp)} pp spread</small></div>
              {points.map(p => <div className="decision-lane" key={p.label}><span>{p.label}</span><div className="decision-track" role="img" aria-label={`${f.label}, ${p.label}: ${signed(p.delta)} percentage points`}><i style={{left: `${50 + Math.min(p.delta, 0) / scale * 50}%`, width: `${Math.abs(p.delta) / scale * 50}%`, background: p.delta < 0 ? '#fb7185' : '#34d399'}}/></div><b style={{color:p.delta < 0 ? '#fb7185' : p.delta > 0 ? '#34d399' : '#94a3b8'}}>{signed(p.delta)} pp</b></div>)}
              <small>Coverage: {fmt(f.minus_20_coverage)}% at −20% input · {fmt(f.plus_20_coverage)}% at +20% input</small>
            </div>
          })}
          <p className="decision-muted">Red = lower modeled coverage; green = higher modeled coverage. All changes are percentage points.</p>
        </div>
        <div className="decision-card" id="plan-reality">
          <h3><Target size={19}/> Plan vs. Reality</h3><p className="decision-muted">Declared target versus modeled coverage — not observed outcomes.</p>
          {[
            {label:'Declared target',value:gap.declared_target,color:'#7dd3fc'},
            {label:'Original plan',value:gap.original_coverage,color:'#fbbf24'},
            {label:'Improved plan',value:gap.improved_coverage,color:'#34d399'}
          ].map(r => <div className="decision-coverage" key={r.label}><div className="decision-row"><span>{r.label}</span><strong style={{color:r.color}}>{fmt(r.value)}%</strong></div><div className="decision-progress"><div style={{width:`${r.value}%`,background:r.color}}/></div></div>)}
          <div className="decision-metrics">{[
            {label:'Original shortfall',value:`${fmt(gap.original_gap_pp)} pp`},
            {label:'Remaining shortfall',value:`${fmt(gap.remaining_gap_pp)} pp`},
            {label:'Gap closed',value:`${fmt(gap.gap_closed_pp)} pp`},
            {label:'Additional modeled slots',value:fmt(gap.additional_slots_covered)}
          ].map(m => <div key={m.label}><small>{m.label}</small><strong>{m.value}</strong></div>)}</div>
          <p className="decision-outcome" style={{color:gap.target_met?'#34d399':'#fbbf24'}}>{gap.target_met?'Improved plan meets the applied target in this model.':'Improved plan remains below the applied target.'} {gap.original_gap_pp > 0 ? `${fmt(gap.gap_reduction_percent)}% of original gap closed.` : 'There was no original shortfall against this target.'}</p>
        </div>
        <details className="decision-method"><summary><Info size={16}/> Methodology and limitations</summary><p>{data.sensitivity.method}. {data.sensitivity.limitation}</p><p>{gap.limitation}</p><p>Scenario assumptions are illustrative, not calibrated hospital measurements. Not a clinical safety or compliance certification.</p></details>
      </>}
    </section>
  )
}
