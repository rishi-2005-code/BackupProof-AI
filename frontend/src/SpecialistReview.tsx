import {useState} from 'react'
import './SpecialistReview.css'
type Finding={id:string;role:string;tool:string;status:string;duration_ms:number;output_sha256:string;findings:Record<string,unknown>}
type Review={framework:string;sdk_version:string;mode:string;llm_used:boolean;status:string;input_sha256:string;generated_at:string;records:Finding[];approval_required:boolean;limitation:string}
const names:Record<string,string>={evidence:'Input quality',dependency:'Common dependencies',continuity:'Coverage and stress',procurement:'Budget and lead time',assurance:'Human review gate'}
export default function SpecialistReview({api,input,disabled}:{api:string;input:unknown;disabled:boolean}){
 const [review,setReview]=useState<Review|null>(null)
 const [busy,setBusy]=useState(false)
 const [error,setError]=useState('')
 async function run(){
   setBusy(true);setReview(null);setError('')
   try{
     const res=await fetch(api+'/api/advanced/specialists',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(input)})
     if(!res.ok)throw new Error('Review unavailable (HTTP '+res.status+'). Retry when ready.')
     setReview(await res.json())
   }catch(e){setError(String(e))}finally{setBusy(false)}
 }
 function download(){
   const url=URL.createObjectURL(new Blob([JSON.stringify(review,null,2)],{type:'application/json'}))
   const a=document.createElement('a');a.href=url;a.download='backupproof-specialist-audit.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
 }
 return <section className="sr-panel" aria-label="Specialist review">
  <small>ASSURANCE INTELLIGENCE / 55</small><h3>Strands specialist review</h3>
  <p>Five read-only specialists use the AWS Strands SDK tool interfaces and the exact submitted planning model. No LLM calls, cloud credentials or automated external actions.</p>
  <button disabled={disabled||busy} onClick={()=>void run()}>{busy?'Executing specialist tools…':'Run five specialist tools'}</button>
  {error&&<p role="alert">{error}</p>}
  {review&&<><p role="status">{review.records.length} specialist tools completed · Strands SDK {review.sdk_version} · deterministic mode</p>
   <div className="sr-grid">{review.records.map(x=><article key={x.id}><small>{names[x.id]}</small><h4>{x.role}</h4><p>{String(x.findings.status).replaceAll('_',' ')}</p><details><summary>Inspect actual tool output</summary><pre>{JSON.stringify(x.findings,null,2)}</pre><p>Output SHA-256: <code>{x.output_sha256}</code></p></details></article>)}</div>
   <p><strong>Human approval required.</strong> No actions executed. {review.limitation}</p>
   <details><summary>Execution provenance</summary><p>Input SHA-256: <code>{review.input_sha256}</code></p><p>Generated: {review.generated_at}</p></details>
   <button onClick={download}>Download specialist audit JSON</button>
  </>}
 </section>
}
