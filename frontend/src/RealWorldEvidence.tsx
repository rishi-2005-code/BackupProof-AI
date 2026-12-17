import {useState} from 'react'
import {Evidence} from './PremiumExperience'
type Row={day:string;phase:'before'|'after';requested:number;completed:number;disruption_minutes:number}
const SOURCE='https://cag.gov.in/en/audit-report/details/120811'
const NHS='https://digital.nhs.uk/data-and-information/publications/statistical/hospital-outpatient-activity/2024-25/summary-reports'
const services=[{name:'OPD',before:104,after:106},{name:'Emergency',before:101,after:104},{name:'Operating theatre',before:100,after:103},{name:'Imaging diagnostics',before:86,after:89},{name:'Pathology',before:102,after:105}]
const pct=(a:number,b:number)=>100*a/b
const f=(v:number)=>v.toFixed(2)
function download(name:string,value:string,mime:string){const u=URL.createObjectURL(new Blob([value],{type:mime}));const a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)}
function evaluate(raw:string){
 const lines=raw.trim().split(/\r?\n/);if(lines.shift()?.trim()!=='day,phase,requested,completed,disruption_minutes')throw Error('Use the exact template headers.')
 if(lines.length<14||lines.length>366)throw Error('Provide 7–183 days per phase, no more than 366 rows in total.')
 const seen=new Set<string>()
 const rows:Row[]=lines.map((line,i)=>{
  const cells=line.split(',').map(x=>x.trim());if(cells.length!==5)throw Error('Unexpected fields on row '+(i+2))
  const [day,phase,r,c,d]=cells
  if(!/^\d{4}-\d{2}-\d{2}$/.test(day)||!Number.isFinite(Date.parse(day))||new Date(day).toISOString().slice(0,10)!==day||seen.has(day))throw Error('Invalid or duplicate date on row '+(i+2))
  seen.add(day)
  if(phase!=='before'&&phase!=='after')throw Error('Phase must be before or after.')
  if(![r,c,d].every(x=>/^\d+$/.test(x)))throw Error('Counts and minutes must be nonnegative whole numbers.')
  const requested=Number(r),completed=Number(c),disruption_minutes=Number(d)
  if(requested<1||requested>100000||completed>requested||disruption_minutes>1440)throw Error('Out-of-range aggregate values on row '+(i+2))
  return {day,phase,requested,completed,disruption_minutes}
 })
 const before=rows.filter(r=>r.phase==='before'),after=rows.filter(r=>r.phase==='after')
 if(before.length<7||after.length<7||before.length>183||after.length>183)throw Error('At least seven distinct days in each phase are required.')
 if(before.some(b=>after.some(a=>a.day<=b.day)))throw Error('All before days must precede all after days.')
 const summarize=(rs:Row[])=>{const requested=rs.reduce((a,b)=>a+b.requested,0),completed=rs.reduce((a,b)=>a+b.completed,0);return {days:rs.length,requested,completed,completion_percent:pct(completed,requested),mean_daily_disruption_minutes:rs.reduce((a,b)=>a+b.disruption_minutes,0)/rs.length}}
 const baseline=summarize(before),followup=summarize(after)
 return {baseline,followup,change_pp:followup.completion_percent-baseline.completion_percent,change_disruption_minutes:followup.mean_daily_disruption_minutes-baseline.mean_daily_disruption_minutes,limitation:'Self-reported aggregate before/after association only. Case mix, demand, staffing, seasonality and other interventions may confound changes. No independent verification or causal attribution.'}
}
export default function RealWorldEvidence(){
 const [raw,setRaw]=useState(''),[consent,setConsent]=useState(false),[result,setResult]=useState<ReturnType<typeof evaluate>|null>(null),[error,setError]=useState('')
 function run(){setResult(null);setError('');try{if(!consent)throw Error('Authorization confirmation required.');setResult(evaluate(raw))}catch(e){setError(String(e))}}
 return <section className="pe-section" aria-label="Real-world evidence and pilot measurement">
 <header className="pe-header"><div><small>REAL-WORLD EVIDENCE / 59</small><h3>From simulation to measured operations</h3><p>Published external observations are separate from BackupProof predictions and any future hospital pilot.</p></div></header>
 <Evidence kind="source"/><h3>Uttar Pradesh hospital audit</h3><p>CAG Report No. 8 of 2024, Chapter III, Table 3.1: reported district hospital line-service availability at two historical snapshots (104 reporting hospitals in March 2017; 106 in March 2022).</p>
 <div className="pe-grid">{services.map(s=><article className="pe-chart" key={s.name}><small>{s.name}</small><strong className="pe-big">{f(pct(s.after,106))}%</strong><p>{s.before}/104 (2017) → {s.after}/106 (2022)</p><p>{f(pct(s.after,106)-pct(s.before,104))} pp observed difference</p></article>)}</div>
 <div className="pe-chart"><h4>Local registration workload anchor</h4><p>Balrampur Hospital, Lucknow: 1,452 average patients per day per registration counter, compared with 587 across the seven sampled district male hospitals (2016–22 audit period). This is registration workload, not outpatient service capacity or a failure probability.</p><a href={SOURCE} target="_blank" rel="noreferrer">Official CAG report · Chapter III, §3.2.1.5</a></div>
 <h3>External outpatient cancellation benchmark</h3><div className="pe-grid">{[['2019–20',8.7],['2023–24',9.9],['2024–25',9.2]].map(([year,value])=><article className="pe-chart" key={year}><small>{year}</small><strong className="pe-big">{value}%</strong><p>Hospital-cancelled outpatient appointments · England</p></article>)}</div><p><a href={NHS} target="_blank" rel="noreferrer">NHS England 2024–25 outpatient activity summary</a>. The reported cancellation rate fell 0.7 percentage points from 2023–24. This is an external observed change, not a result of BackupProof. Definitions and health systems differ.</p>
 <Evidence kind="assumption"/><p>Provider capacity, intervention prices, transfer contracts and failure probabilities still require authorized site-specific evidence. Published workload or facility-level service presence cannot substitute for these inputs.</p>
 <button onClick={()=>download('backupproof-input-calibration-template.csv','input_id,input_type,unit,lower_bound,reference_value,upper_bound,observation_period,source_reference,verification_status\n','text/csv')}>Download blank input calibration register</button><p>Use one row per provider capacity, demand, outage availability, intervention price or lead time. Keep actual records local; the source reference can be a non-identifying audit or approved quotation code. Values are not automatically applied to the fictional plan.</p><h3>Measure a future authorized pilot</h3><p>Use matched definitions and a prospectively agreed intervention date. Compare at least seven days before and after a hospital-approved non-clinical operational change. Do not deploy unvalidated recommendations to patient-facing operations.</p>
 <button onClick={()=>download('backupproof-pilot-template.csv','day,phase,requested,completed,disruption_minutes\n','text/csv')}>Download blank pilot CSV template</button>
 <p>Only non-identifying daily counts; no names, patient records or institution identifiers. The calculation runs in this browser, without an API request or persistent storage.</p>
 <label>Aggregate pilot CSV<textarea aria-label="Pilot aggregate CSV" rows={7} value={raw} onChange={e=>{setRaw(e.target.value);setResult(null)}} placeholder="Paste completed authorized CSV" style={{width:'100%',background:'#102236',color:'#e4f4ff'}}/></label>
 <p><label><input type="checkbox" checked={consent} onChange={e=>{setConsent(e.target.checked);setResult(null)}}/> I have authorization to use these non-identifying aggregates and confirm the before/after periods.</label></p>
 <button disabled={!consent||!raw.trim()} onClick={run}>Evaluate observed pilot change</button>{error&&<p role="alert">{error}</p>}
 {result&&<><div className="pe-grid">{[['Before completion',f(result.baseline.completion_percent)+'%'],['After completion',f(result.followup.completion_percent)+'%'],['Observed change',f(result.change_pp)+' pp'],['Daily disruption change',f(result.change_disruption_minutes)+' min']].map(([k,v])=><article className="pe-chart" key={k}><small>{k}</small><strong className="pe-big">{v}</strong></article>)}</div><p>{result.baseline.days} before / {result.followup.days} after days. {result.limitation}</p><button onClick={()=>download('backupproof-pilot-summary.json',JSON.stringify({...result,status:'self_reported_not_independently_verified'},null,2),'application/json')}>Download pilot summary</button></>}
 <p>Current status: no BackupProof hospital pilot or independently verified administrator review has been recorded in this repository.</p>
 </section>
}
