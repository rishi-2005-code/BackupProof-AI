import {useState} from 'react'
import './RegionalNetworkPanel.css'
type Transfer={origin:string;destination:string;slots:number;independent_destination:boolean}
type Day={day:number;coverage:number;demand:number;covered:number;uncovered:number;transferred:number;transfer_limit:number;resources:Record<string,number>;facilities:{id:string;demand:number;capacity:number;local_covered:number;transferred_out:number;transferred_in:number;uncovered:number}[];transfers:Transfer[]}
type Run={coverage:number;demand:number;covered:number;uncovered:number;transferred:number;days:Day[]}
type Report={city:string;scenario:string;budget:number;cost:number;baseline:Run;optimized:Run;baseline_worst:number;optimized_worst:number;candidates_evaluated:number;selected_actions:{id:string;label:string;cost:number;lead_days:number}[];scenario_comparison:{scenario:string;baseline:number;optimized:number}[];shared_conflicts:{resource:string;facilities:string[];mechanism:string}[];network:{id:string;name:string;dependencies:string[]}[];geographic_context:{id:string;name:string;locality:string;directory:string;coordinate_note:string}[];limitation:string;objective:string}
const money=(n:number)=>'₹'+n.toLocaleString('en-IN')
const label=(s:string)=>s.replaceAll('_',' ')
export default function RegionalNetworkPanel({api}:{api:string}){
 const [city,setCity]=useState('lucknow'),[scenario,setScenario]=useState('compound'),[budget,setBudget]=useState(200000),[prep,setPrep]=useState(14),[surge,setSurge]=useState(0)
 const [report,setReport]=useState<Report|null>(null),[day,setDay]=useState(0),[busy,setBusy]=useState(false),[error,setError]=useState('')
 const reset=()=>{setReport(null);setError('')}
 async function run(){
  setBusy(true);reset();setDay(0)
  try{const r=await fetch(api+'/api/regional/optimize',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({city,scenario,budget,prep_days:prep,demand_surge:surge})});if(!r.ok)throw Error('Network analysis unavailable (HTTP '+r.status+')');setReport(await r.json())}catch(e){setError(String(e))}finally{setBusy(false)}
 }
 function download(){const u=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download='regional-network-assessment.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
 const d=report?.optimized.days[day]
 return <section className="rn-panel" id="regional-network">
  <small>REGIONAL RESILIENCE / 56</small><h2>Multi-hospital regional intelligence</h2><p>Three-day fictional appointment network · common resource cascade · capacity-constrained allocation. No real patient referrals.</p>
  <div className="rn-controls"><label>Network region<select value={city} disabled={busy} onChange={e=>{setCity(e.target.value);reset()}}>{['lucknow','delhi','shimla','mumbai'].map(c=><option key={c} value={c}>{c}</option>)}</select></label><label>Disruption scenario<select value={scenario} disabled={busy} onChange={e=>{setScenario(e.target.value);reset()}}><option value="fog">Fog / road disruption</option><option value="staff">Staff shortage</option><option value="compound">Compound disruption</option></select></label><label>Budget (INR)<input type="number" min={0} max={500000} step={10000} value={budget} disabled={busy} onChange={e=>{setBudget(Number(e.target.value));reset()}}/></label><label>Preparation days<input type="number" min={0} max={90} value={prep} disabled={busy} onChange={e=>{setPrep(Number(e.target.value));reset()}}/></label><label>Extra demand {surge}%<input type="range" min={0} max={50} value={surge} disabled={busy} onChange={e=>{setSurge(Number(e.target.value));reset()}}/></label></div>
  <button disabled={busy||budget<0||budget>500000||prep<0||prep>90||!Number.isInteger(budget)||!Number.isInteger(prep)} onClick={()=>void run()}>{busy?'Evaluating regional portfolios…':'Run regional network optimization'}</button>
  {error&&<p role="alert">{error}</p>}
  {report&&d&&<>
   <div className="rn-kpis">{[['Baseline coverage',report.baseline.coverage+'%'],['Optimized coverage',report.optimized.coverage+'%'],['Worst-case coverage',report.optimized_worst+'%'],['Uncovered slots avoided',String(report.baseline.uncovered-report.optimized.uncovered)],['Selected budget',money(report.cost)]].map(([a,b])=><article key={a}><small>{a}</small><strong>{b}</strong></article>)}</div>
   <h3>Shared-fate network</h3><div className="rn-grid">{report.network.map(n=><article key={n.id}><strong>{n.name}</strong><p>{n.dependencies.map(label).join(' · ')}</p></article>)}</div>
   {report.shared_conflicts.map(c=><p key={c.resource}>⚠ {label(c.resource)} → {c.facilities.join(' + ')} · {c.mechanism}</p>)}
   <h3>Three-day allocation</h3><label>Network day <select value={day} onChange={e=>setDay(Number(e.target.value))}>{[0,1,2].map(i=><option key={i} value={i}>Day {i+1}</option>)}</select></label><p>{d.covered}/{d.demand} covered · {d.transferred}/{d.transfer_limit} shared transfer quota · {d.uncovered} uncovered</p>
   <div className="rn-table"><table><thead><tr>{['Hospital','Demand','Capacity','Local','Out','In','Uncovered'].map(h=><th key={h}>{h}</th>)}</tr></thead><tbody>{d.facilities.map(x=><tr key={x.id}><th>{x.id}</th><td>{x.demand}</td><td>{x.capacity}</td><td>{x.local_covered}</td><td>{x.transferred_out}</td><td>{x.transferred_in}</td><td>{x.uncovered}</td></tr>)}</tbody></table></div>
   <h3>Modeled redistribution</h3>{d.transfers.length?d.transfers.map(t=><p key={t.origin+t.destination}><b>{t.origin} → {t.destination}</b> · {t.slots} slots · {t.independent_destination?'different modeled resource dependencies':'shared modeled dependencies'}</p>):<p>No feasible redistribution needed or available on this day.</p>}
   <h3>Robust portfolio</h3><p>{report.candidates_evaluated} feasible portfolios evaluated · {money(report.cost)} / {money(report.budget)}</p>{report.selected_actions.length?report.selected_actions.map(a=><p key={a.id}>{a.label} · {money(a.cost)} · {a.lead_days} days</p>):<p>No additional intervention selected.</p>}
   <div className="rn-table"><table><thead><tr><th>Stress scenario</th><th>Original</th><th>Optimized</th></tr></thead><tbody>{report.scenario_comparison.map(s=><tr key={s.scenario}><th>{s.scenario}</th><td>{s.baseline}%</td><td>{s.optimized}%</td></tr>)}</tbody></table></div>
   <details><summary>Real geographic context (not modeled hospitals)</summary><p>Public facility directory references only. No capacity, suitability, agreement or route inferred. Fictional A/B/C are not associated with these institutions.</p>{report.geographic_context.map(g=><p key={g.id}><a href={g.directory} target="_blank" rel="noreferrer">{g.name}</a> · {g.locality} · {g.coordinate_note}</p>)}</details>
   <p>{report.objective}</p><p>{report.limitation}</p><button onClick={download}>Download regional assessment JSON</button>
  </>}
 </section>
}
