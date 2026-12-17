import {useState} from 'react'
import {Evidence} from './PremiumExperience'
type Field='slots'|'extra_slots'|'cost'|'lead_days'
type Source='assumption'|'published_reference'|'site_supplied'
export type InputEvidence={target:string;field:Field;lower:number;reference:number;upper:number;source_type:Source;source_reference:string;observation_period:string}
type Node={id:string;label:string;kind:string;slots:number}
type Action={id:string;label:string;extra_slots:number;cost:number;lead_days:number}
type Editable={nodes:Node[];actions:Action[];input_evidence?:InputEvidence[]}
export type Sensitivity={tracked_fields:number;total_fields:number;source_counts:Record<Source,number>;cases:{case:string;status:string;cost:number|null;lead_days:number|null;stress_coverage:number|null}[];limitation:string}
const fields:Exclude<Field,'slots'>[]=['extra_slots','cost','lead_days']
const labels:Record<Field,string>={slots:'Daily slots',extra_slots:'Added daily slots',cost:'Cost (INR)',lead_days:'Lead time (days)'}
const bounds:Record<Field,[number,number]>={slots:[0,10000],extra_slots:[1,10000],cost:[0,2000000],lead_days:[0,90]}
const key=(r:InputEvidence)=>r.target+':'+r.field
function make(target:string,field:Field,reference:number):InputEvidence{return {target,field,reference,lower:reference,upper:reference,source_type:'assumption',source_reference:'',observation_period:''}}
export function InputEditor<T extends Editable>({plan,onApply,disabled}:{plan:T;onApply:(p:T)=>void;disabled:boolean}){
 const [rows,setRows]=useState<InputEvidence[]>(()=>[...plan.nodes.filter(n=>n.kind==='provider'||n.kind==='service').map(n=>make(n.id,'slots',n.slots)),...plan.actions.flatMap(a=>fields.map(f=>make(a.id,f,a[f])))].map(r=>plan.input_evidence?.find(x=>key(x)===key(r))??r))
 const [error,setError]=useState('')
 const [authorized,setAuthorized]=useState(false)
 function change(i:number,patch:Partial<InputEvidence>){setRows(old=>old.map((r,j)=>i===j?{...r,...patch}:r));setError('')}
 function apply(){
  try{
   if(!authorized&&rows.some(r=>r.source_type!=='assumption'))throw Error('Confirm permission to share non-identifying aggregate inputs with the assessment API.')
   const next=structuredClone(plan)
   for(const r of rows){const [lo,hi]=bounds[r.field];if(![r.lower,r.reference,r.upper].every(Number.isInteger)||r.lower<lo||r.upper>hi||r.lower>r.reference||r.reference>r.upper)throw Error('Invalid numeric bounds for '+key(r))
    if(r.source_type!=='assumption'&&(!r.source_reference.trim()||!r.observation_period.trim()))throw Error('Source and period required for '+key(r))
    if(r.field==='slots'){const n=next.nodes.find(n=>n.id===r.target);if(!n)throw Error('Missing node');n.slots=r.reference}
    else{const a=next.actions.find(a=>a.id===r.target);if(!a)throw Error('Missing action');a[r.field]=r.reference}
   }
   next.input_evidence=rows;onApply(next);setError('')
  }catch(e){setError(String(e))}
 }
 function download(){const url=URL.createObjectURL(new Blob([JSON.stringify(rows,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='backupproof-input-evidence.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
 return <section className="pe-section" aria-label="Evidence-based input calibration"><Evidence kind="assumption"/><h3>Evidence-based input calibration</h3><p>Replace individual fictional values with authorized, aggregate planning inputs. Track the provenance and uncertainty of each field. Published references may provide context; do not transfer a national average to a specific facility without justification.</p><p>Default bounds equal the fictional reference values. Choose ranges explicitly; source tags are self-reported, not verified. No patient data, names or private contract identifiers. Submitted values are processed by the existing hosted solver.</p>
 <div className="pe-grid">{rows.map((r,i)=><article className="pe-chart" key={key(r)}><small>{plan.nodes.find(n=>n.id===r.target&&r.field==='slots')?.label??plan.actions.find(a=>a.id===r.target)?.label??r.target}</small><strong>{labels[r.field]}</strong><div className="pe-slider">{(['lower','reference','upper'] as const).map(k=><label key={k}>{k}<input aria-label={key(r)+' '+k} type="number" min={bounds[r.field][0]} max={bounds[r.field][1]} value={Number.isNaN(r[k])?'':r[k]} onChange={e=>change(i,{[k]:e.target.value===''?NaN:Number(e.target.value)})} disabled={disabled}/></label>)}</div><label>Input origin<select value={r.source_type} disabled={disabled} onChange={e=>change(i,{source_type:e.target.value as Source})}><option value="assumption">Planning assumption</option><option value="published_reference">Published reference (user declared)</option><option value="site_supplied">Authorized site aggregate (user declared)</option></select></label>{r.source_type!=='assumption'&&<><label>Non-identifying source reference<input maxLength={160} value={r.source_reference} onChange={e=>change(i,{source_reference:e.target.value})}/></label><label>Observation period<input maxLength={80} value={r.observation_period} onChange={e=>change(i,{observation_period:e.target.value})}/></label></>}</article>)}</div>
 <p><label><input type="checkbox" checked={authorized} onChange={e=>setAuthorized(e.target.checked)}/> I am authorized to submit these non-identifying aggregate inputs to the assessment API.</label></p><div className="pe-actions"><button type="button" disabled={disabled} onClick={apply}>Apply inputs and run sensitivity</button><button type="button" onClick={download}>Download input evidence JSON</button></div>{error&&<p role="alert">{error}</p>}</section>
}
export function SensitivityPanel({data}:{data:Sensitivity}){
 return <section className="pe-section" aria-label="Input uncertainty sensitivity"><Evidence kind="model"/><h3>Fixed portfolio under input uncertainty</h3><p>{data.tracked_fields}/{data.total_fields} numeric fields tracked · {data.source_counts.assumption} assumed · {data.source_counts.published_reference} published references · {data.source_counts.site_supplied} site-supplied (self-reported)</p><div className="pe-grid">{data.cases.map(c=><article className="pe-chart" key={c.case}><small>{c.case}</small><strong className="pe-big">{c.stress_coverage===null?'Not evaluated':c.stress_coverage.toFixed(2)+'%'}</strong><p>{c.status==='infeasible'?'Infeasible: exceeds budget or lead-time constraint':c.status==='no_demand'?'Zero demand corner': 'Feasible in this scenario'}</p><p>{c.cost===null?'—':'₹'+c.cost.toLocaleString('en-IN')} · {c.lead_days??'—'} days</p></article>)}</div><p>{data.limitation}</p></section>
}
