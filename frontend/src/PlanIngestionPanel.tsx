import { useRef, useState } from 'react'
import { FileText, ArrowRight, Download, Upload } from 'lucide-react'
import './PlanIngestionPanel.css'

const PUBLIC_DEMO = import.meta.env.VITE_PUBLIC_DEMO === 'true'
type Node = {id:string; label:string}
type Edge = {id:string; source:string; target:string; evidence:{page:number;quote:string}[]}
type Result = {nodes:Node[];edges:Edge[];warnings:string[];page_count:number;limitation:string;data_type:string}

export default function PlanIngestionPanel({api}:{api:string}) {
  const [file,setFile]=useState<File|null>(null)
  const [result,setResult]=useState<Result|null>(null)
  const [approved,setApproved]=useState<string[]>([])
  const [busy,setBusy]=useState(false)
  const [error,setError]=useState('')
  const lock=useRef(false)
  async function upload() {
    if((!file && !PUBLIC_DEMO) || lock.current) return
    if(file && file.size>5*1024*1024){setError('PDF must be at most 5 MiB.');return}
    lock.current=true;setBusy(true);setError('');setResult(null);setApproved([])
    const controller=new AbortController()
    const timer=window.setTimeout(()=>controller.abort(),45000)
    try {
      const body=new FormData();if(file)body.append('file',file)
      const response=await fetch(`${api}${PUBLIC_DEMO?'/api/public/sample-plan':'/api/plan-ingestion'}`,PUBLIC_DEMO?{signal:controller.signal}:{method:'POST',body,signal:controller.signal})
      const json=await response.json()
      if(!response.ok) throw new Error(typeof json.detail==='string'?json.detail:'Could not read PDF.')
      setResult(json as Result)
    } catch(e) {setError(controller.signal.aborted?'Request timed out. Try a smaller document.':e instanceof Error?e.message:'Upload failed.')}
    finally{window.clearTimeout(timer);lock.current=false;setBusy(false)}
  }
  const labels=new Map(result?.nodes.map(n=>[n.id,n.label])??[])
  const selected=result?.edges.filter(e=>approved.includes(e.id))??[]
  const groups=new Map<string,Edge[]>()
  for(const e of selected) groups.set(e.target,[...(groups.get(e.target)??[]),e])
  const shared=[...groups.entries()].filter(([,edges])=>edges.length>1)
  function exportGraph(){
    if(!result || !selected.length) return
    const ids=new Set(selected.flatMap(e=>[e.source,e.target]))
    const graph={schema_version:1,review_status:'user_selected_not_independently_verified',nodes:result.nodes.filter(n=>ids.has(n.id)),edges:selected,limitation:result.limitation}
    const url=URL.createObjectURL(new Blob([JSON.stringify(graph,null,2)],{type:'application/json'}))
    const a=document.createElement('a');a.href=url;a.download='reviewed-dependency-graph.json';a.click();window.setTimeout(()=>URL.revokeObjectURL(url),1000)
  }
  return <section className="ing-panel" id="plan-ingestion">
    <div className="ing-kicker"><FileText size={17}/> DOCUMENT INTELLIGENCE / 11</div>
    <h2>From contingency plan to dependency graph</h2>
    <p className="ing-muted">Upload a text-based PDF. Review each explicit dependency and uncover shared resources before relying on the plan.</p>
    <div className="ing-upload">
      <label htmlFor="ing-file">Contingency plan PDF (up to 5 MiB, 30 pages)</label>
      <input id="ing-file" type="file" accept="application/pdf,.pdf" disabled={busy||PUBLIC_DEMO} onChange={e=>{setFile(e.target.files?.[0]??null);setResult(null);setApproved([]);setError('')}}/>
      <button disabled={(!file&&!PUBLIC_DEMO)||busy} onClick={()=>void upload()}><Upload size={16}/>{busy?'Extracting…':PUBLIC_DEMO?'Extract from fictional sample PDF':'Extract dependency candidates'}</button>
      {PUBLIC_DEMO&&<small>Public mode uses the shipped sample PDF; visitor uploads are disabled.</small>}
      <small>Use a fictional or de-identified plan only. Local extraction; no cloud or AI calls. Scanned pages are not supported.</small>
      <details><summary>Supported document wording</summary><p>Dependency: Clinic A -&gt; Vendor A</p><p>Vendor A depends on Staff Pool.</p><p>Vendor B relies on Staff Pool.</p></details>
    </div>
    {error&&<p className="ing-error" role="alert">{error}</p>}
    {busy&&<p role="status">Reading the PDF and locating explicit dependency statements…</p>}
    {result&&<>
      <div className="ing-stats">{[['Pages read',result.page_count],['Candidates',result.edges.length],['Reviewed selections',selected.length],['Shared resources',shared.length]].map(([name,value])=><article key={name}><small>{name}</small><strong>{value}</strong></article>)}</div>
      {result.warnings.map(w=><p className="ing-warning" key={w}>{w}</p>)}
      <h3>Review extracted relationships</h3><p className="ing-muted">Check a relationship only after comparing it with the original plan. All candidates start unselected.</p>
      {result.edges.map(e=><article className="ing-evidence" key={e.id}>
        <label><input type="checkbox" checked={approved.includes(e.id)} onChange={ev=>setApproved(prev=>ev.target.checked?[...prev,e.id]:prev.filter(id=>id!==e.id))}/><span>{labels.get(e.source)} <ArrowRight size={15}/> {labels.get(e.target)}</span></label>
        {e.evidence.map((v,i)=><p key={i}><small>Page {v.page}</small> “{v.quote}”</p>)}
      </article>)}
      <div className="ing-graph"><h3>Reviewed dependency graph</h3><p className="ing-muted">Arrows point from a dependent entity to its required resource.</p>
      {selected.length===0?<p>No relationships selected yet.</p>:[...groups.entries()].map(([target,edges])=><div className="ing-group" key={target}>
        <div className="ing-sources">{edges.map(e=><div className="ing-node" key={e.id}>{labels.get(e.source)}</div>)}</div>
        <ArrowRight size={25} className="ing-arrow"/>
        <div className={'ing-node ing-target'+(edges.length>1?' ing-shared':'')}>{labels.get(target)}{edges.length>1&&<small>Shared dependency · {edges.length} entities</small>}</div>
      </div>)}
      <button disabled={!selected.length} onClick={exportGraph}><Download size={16}/> Export reviewed graph (JSON)</button></div>
      <p className="ing-muted">{result.limitation} Shared dependencies indicate a potential common constraint, not quantified failure risk.</p>
    </>}
  </section>
}
