import {useEffect,useState} from 'react'
import './PredictiveAlertsPanel.css'

type Window={id:string;start:string;end:string;level:string;hours:number;minimum_coverage:number;minimum_optimized:number;drivers:string[];lead_hours:number;escalation:string}
export type AlertReport={city:string;policy:string;evaluated_at:string;level:string;quality:string;windows:Window[];next_risk:string|null;escalation:string;recommendations:string[];limitation:string}
type Entry={id:string;city:string;time:string;level:string;quality:string;escalation:string;count:number;next:string|null;signature:string;acknowledged:boolean}
const KEY='backupproof-planning-alert-history-v1'
const fmt=(s:string)=>new Date(s).toLocaleString('en-IN',{timeZone:'Asia/Kolkata',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})
const human=(s:string)=>s.replaceAll('_',' ')
const titles:Record<string,string>={normal:'No modeled breach',watch:'Watch',high:'High planning risk',critical:'Critical planning risk',unknown:'Unknown / verify data'}
function read():Entry[]{
 try{const d=JSON.parse(localStorage.getItem(KEY)??'[]');return Array.isArray(d)?d.filter(e=>e&&typeof e.id==='string'&&typeof e.signature==='string'&&typeof e.city==='string'&&typeof e.time==='string').slice(0,100):[]}catch{return []}
}
export default function PredictiveAlertsPanel({report,city}:{report:AlertReport|undefined;city:string}){
 const [history,setHistory]=useState<Entry[]>(read)
 const [persistent,setPersistent]=useState(true)
 useEffect(()=>{
   if(!report)return
   const signature=JSON.stringify([report.level,report.quality,report.escalation,report.windows.map(w=>w.id)])
   setHistory(old=>{
     const previous=old.find(e=>e.city===report.city)
     if(previous?.signature===signature)return old
     const entry:Entry={id:report.city+'-'+report.evaluated_at,city:report.city,time:report.evaluated_at,level:report.level,quality:report.quality,escalation:report.escalation,count:report.windows.length,next:report.next_risk,signature,acknowledged:false}
     return [entry,...old].slice(0,100)
   })
 },[report])
 useEffect(()=>{try{localStorage.setItem(KEY,JSON.stringify(history));setPersistent(true)}catch{setPersistent(false)}},[history])
 const entries=history.filter(e=>e.city===city)
 function exportHistory(){
   const url=URL.createObjectURL(new Blob([JSON.stringify({scope:'browser-local planning alert history',entries},null,2)],{type:'application/json'}))
   const a=document.createElement('a');a.href=url;a.download='backupproof-'+city+'-alert-history.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
 }
 return <section className="pa-panel" id="predictive-alerts">
  <div className="pa-head"><div><small>PREPAREDNESS INTELLIGENCE / 54</small><h2>Predictive alert intelligence</h2><p>{city[0].toUpperCase()+city.slice(1)} · derived from the regional forecast above</p></div><span className={'pa-level '+(report?.level??'unknown')}>{titles[report?.level??'unknown']}</span></div>
  {!report?<p role="status">Waiting for current alert assessment. No all-clear inferred.</p>:<>
   <div className="pa-kpis"><article><small>Data quality</small><strong>{human(report.quality)}</strong></article><article><small>Projected risk windows</small><strong>{report.windows.length}</strong></article><article><small>Escalation recommendation</small><strong>{human(report.escalation)}</strong></article></div>
   <p>Evaluated {fmt(report.evaluated_at)} IST · {report.policy}</p>
   {report.windows.length>0&&<div className="pa-windows">{report.windows.map(w=><article key={w.id}><div className="pa-window-title"><strong>{fmt(w.start)} – {fmt(w.end)} IST</strong><span className={'pa-level '+w.level}>{titles[w.level]}</span></div><p>{w.hours} operating hour(s) · {w.lead_hours}h lead · {human(w.escalation)}</p><p>Minimum modeled coverage <b>{w.minimum_coverage}%</b> → <b>{w.minimum_optimized}%</b> with optimized portfolio</p><p>Model threshold inputs: {w.drivers.length?w.drivers.map(human).join(' · '):'No listed environmental threshold crossed'}</p></article>)}</div>}
   <h3>Recommended preparedness actions</h3>{report.recommendations.map(t=><p key={t}>• {t}</p>)}
   <details><summary>Threshold policy and limitations</summary><p>Critical: below 50%; high: below 70%; watch: below 90%; otherwise no modeled breach if data are complete. Critical or high within six hours prompts urgent operational review. No notifications are sent externally.</p><p>{report.limitation}</p></details>
  </>}
  <div className="pa-history"><div className="pa-window-title"><h3>Alert transition history</h3><button onClick={exportHistory} disabled={!entries.length}>Export history JSON</button></div><p>{persistent?'Stored on this browser, across reloads.':'Browser storage unavailable; history is temporary.'} Not a shared hospital incident log. Acknowledgment only records local review.</p>
  {entries.length?entries.slice(0,12).map(e=><article key={e.id}><div className="pa-window-title"><strong>{titles[e.level]??e.level}</strong><span>{fmt(e.time)} IST</span></div><p>{human(e.quality)} · {human(e.escalation)} · {e.count} windows</p><button disabled={e.acknowledged} onClick={()=>setHistory(old=>old.map(x=>x.id===e.id?{...x,acknowledged:true}:x))}>{e.acknowledged?'Acknowledged locally':'Acknowledge review'}</button></article>):<p>No recorded transitions for this city.</p>}</div>
 </section>
}
