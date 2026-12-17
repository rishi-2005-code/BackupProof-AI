import {useState} from 'react'
import './HistoricalArchivePanel.css'
type Strategy={coverage:number;stress:number;risk_hours:number;covered_slots:number;demand_slots:number;scenario_mean:number;p05:number;p50:number;p95:number;min:number;max:number;sensitivity:{case:string;coverage:number}[]}
type Policy={ids:string[];actions:string[];cost:number}
type Result={city:string;status:string;selection_year:number;evaluation_years:number[];windows:{year:number;status:string;coverage:Record<string,number>}[];policies:Record<string,Policy>|null;results:{year:number;strategies:Record<string,Strategy>}[];budget?:number;seed:number;samples:number;method:string;uncertainty:string;limitation:string}
const names:Record<string,string>={unchanged:'No intervention',nominal:'Nominal optimizer',robust:'Robust optimizer'}
const keys=['unchanged','nominal','robust']
export default function ScientificEvaluationPanel({api}:{api:string}){
 const [city,setCity]=useState('lucknow'),[result,setResult]=useState<Result|null>(null)
 const [busy,setBusy]=useState(false),[progress,setProgress]=useState(''),[error,setError]=useState('')
 async function run(){
   setBusy(true);setError('');setResult(null)
   try{
     if(import.meta.env.VITE_HOSTED_DEMO !== 'true') for(const year of [2024,2025,2026]){
       setProgress('Retrieving '+year+' archive…')
       const res=await fetch(api+'/api/archive-data/window?city='+city+'&year='+year)
       if(!res.ok)throw Error('Archive request failed for '+year+' (HTTP '+res.status+')')
       await res.json()
     }
     setProgress('Retrieving archives and evaluating fixed portfolios…')
     const res=await fetch(api+'/api/evaluation/benchmark?city='+city)
     if(!res.ok)throw Error('Evaluation unavailable (HTTP '+res.status+'). Retry if busy.')
     setResult(await res.json())
   }catch(e){setError(String(e))}finally{setBusy(false);setProgress('')}
 }
 function download(){
   if(!result)return
   const u=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=u;a.download='backupproof-'+city+'-scenario-evaluation.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)
 }
 return <section className="ha-panel" id="scientific-evaluation">
  <div className="ha-head"><small>MODEL EVALUATION / 53</small><h2>Scientific robustness laboratory</h2><p>Evaluate fixed preparedness strategies on unseen archived environmental windows.</p></div>
  <div className="ha-controls"><label>Evaluation city<select value={city} disabled={busy} onChange={e=>{setCity(e.target.value);setResult(null);setError('')}}>{['lucknow','delhi','shimla','mumbai'].map(c=><option key={c} value={c}>{c[0].toUpperCase()+c.slice(1)}</option>)}</select></label><button disabled={busy} onClick={()=>void run()}>{busy?'Evaluating…':'Run historical robustness benchmark'}</button></div>
  {progress&&<p role="status">{progress}</p>}{error&&<p role="alert">{error}</p>}
  <div className="ha-kpis"><article><small>PORTFOLIO SELECTION</small><strong>2024</strong></article><article><small>HELD-OUT WINDOWS</small><strong>2025–26</strong></article><article><small>SCENARIO DRAWS / WINDOW</small><strong>24</strong></article></div>
  {result&&<>
   <p role="status">Benchmark: {result.status} · seed {result.seed}</p>
   <div className="ha-grid">{result.windows.map(w=><article key={w.year}><h3>{w.year} · {w.status}</h3><p>Temperature {w.coverage.temperature_2m??0}/72 · visibility {w.coverage.visibility??0}/72 · AQI {w.coverage.us_aqi??0}/72</p></article>)}</div>
   {result.policies&&<div className="ha-grid">{keys.map(k=><article key={k}><h3>{names[k]}</h3><strong>₹{result.policies![k].cost.toLocaleString('en-IN')}</strong>{result.policies![k].actions.length?result.policies![k].actions.map(a=><p key={a}>{a}</p>):<p>Existing plan only</p>}</article>)}</div>}
   {!result.results.length&&<p>Evaluation withheld until a complete selection window and at least one complete held-out window are available. No replacement data is generated.</p>}
   {result.results.map(w=><article key={w.year} className="ha-health"><h3>{w.year} held-out scenario results</h3><div style={{overflowX:'auto'}}><table><thead><tr><th>Strategy</th><th>Coverage</th><th>Stress</th><th>Risk hours</th><th>Scenario P05–P95</th></tr></thead><tbody>{keys.map(k=>{const s=w.strategies[k];return <tr key={k}><td>{names[k]}</td><td>{s.coverage}%</td><td>{s.stress}%</td><td>{s.risk_hours}</td><td>{s.p05}–{s.p95}%</td></tr>})}</tbody></table></div>
    <h4>Scenario coverage ranges</h4>{keys.map(k=>{const s=w.strategies[k];return <div key={k} style={{margin:'12px 0'}}><small>{names[k]} · median {s.p50}%</small><div style={{height:14,background:'#0b1825',borderRadius:5,position:'relative'}}><div style={{position:'absolute',left:s.p05+'%',width:Math.max(0.5,s.p95-s.p05)+'%',height:14,background:k==='robust'?'#5eead4':'#82a8bf',borderRadius:5}}/><span style={{position:'absolute',left:s.p50+'%',height:14,borderLeft:'2px solid white'}}/></div></div>})}
    <h4>One-factor and compound sensitivity</h4><table><thead><tr><th>Assumed change</th><th>No intervention</th><th>Robust optimizer</th></tr></thead><tbody>{w.strategies.robust.sensitivity.map((s,i)=><tr key={s.case}><td>{s.case}</td><td>{w.strategies.unchanged.sensitivity[i].coverage}%</td><td>{s.coverage}%</td></tr>)}</tbody></table></article>)}
   <details><summary>Scientific methodology and limits</summary><p>{result.method}</p><p>{result.uncertainty}</p><p>{result.limitation}</p></details><button onClick={download}>Download evaluation evidence JSON</button>
  </>}
  <p>Scenario robustness is not empirical prediction accuracy. Matched hospital outcome records are required for MAE, calibration or clinical performance claims.</p>
 </section>
}
