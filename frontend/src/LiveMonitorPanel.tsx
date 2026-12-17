import {useEffect,useState} from 'react'
import './LiveMonitorPanel.css'
import PredictiveAlertsPanel from './PredictiveAlertsPanel'
import type {AlertReport} from './PredictiveAlertsPanel'

type Point={time:string;baseline:number;optimized:number;visibility_m:number|null;temperature_c:number|null;us_aqi:number|null}
type Snapshot={city_name:string;retrieved_at:string;forecast_start:string;forecast_end:string;source:string;missing_hours:Record<string,number>;baseline:number;optimized:number;stressed_optimized:number;budget:number;cost:number;actions:string[];points:Point[];risk_hours:number;next_risk:string|null;severity:string;threshold:number;limitation:string}
type Event={city:string;time:string;severity:string;risk_hours:number;next_risk:string|null}
type Status={city:string;status:string;worker_running:boolean;age_seconds:number|null;refresh_interval_seconds:number;attempted_at:string|null;snapshot:Snapshot|null;history:Event[];error:string|null;alert_intelligence?:AlertReport}
const fmt=(s:string)=>new Date(s).toLocaleString('en-IN',{timeZone:'Asia/Kolkata',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})
const rupee=(n:number)=>'₹'+n.toLocaleString('en-IN')
const HOSTED=import.meta.env.VITE_HOSTED_DEMO === 'true'
export default function LiveMonitorPanel({api,alertsOnly=false}:{api:string;alertsOnly?:boolean}){
 const [city,setCity]=useState('lucknow')
 const [status,setStatus]=useState<Status|null>(null)
 const [error,setError]=useState('')
 const [selected,setSelected]=useState(0)
 useEffect(()=>{
   const controller=new AbortController()
   let pending=false
   async function poll(){
     if(pending)return
     pending=true
     try{
       const res=await fetch(api+'/api/live/monitor?city='+city,{signal:controller.signal})
       if(!res.ok)throw new Error('Monitor unavailable')
       const next:Status=await res.json()
       if(!controller.signal.aborted){setStatus(next);setError('')}
     }catch{if(!controller.signal.aborted){setError('Connection interrupted. Retrying automatically.');setStatus(null)}}
     finally{pending=false}
   }
   void poll()
   const timer=window.setInterval(()=>void poll(),30000)
   return ()=>{controller.abort();window.clearInterval(timer)}
 },[api,city])
 const data=status?.snapshot
 const point=data?.points[Math.min(selected,Math.max(0,data.points.length-1))]
 return <section id={alertsOnly?"alerts-workspace":"live-monitor"} className="lm-panel">
  <div className="lm-head"><div><small>{alertsOnly?"PREPAREDNESS INTELLIGENCE / 54":"CONTINUOUS INTELLIGENCE / 50"}</small><h2>{alertsOnly?"Regional alert feed":"Autonomous resilience monitor"}</h2><p>Forecast-driven capacity analysis · {HOSTED?'on-demand hosted refresh':'host refresh every 5 minutes'}</p></div><label>Regional feed <select value={city} onChange={e=>{setCity(e.target.value);setStatus(null);setSelected(0);setError('')}}>{['lucknow','delhi','shimla','mumbai'].map(c=><option key={c} value={c}>{c[0].toUpperCase()+c.slice(1)}</option>)}</select></label></div>
  <div className="lm-status" role="status"><span className={'lm-dot '+(status?.status==='available'?'fresh':'')}/>{error||(!status?'Connecting to monitoring engine…':status.status==='available'?'Forecast retrieved · analysis computed':status.status==='stale'?'Last successful analysis · stale':status.status==='unavailable'?'Forecast temporarily unavailable':status.worker_running||HOSTED?'Awaiting first forecast cycle':'Monitor not started on host')}{status?.age_seconds!=null&&<span> · {Math.floor(status.age_seconds/60)}m since retrieval</span>}</div>
  {!alertsOnly&&data&&status&&<>
   <div className="lm-kpis">{[['Baseline coverage',data.baseline+'%'],['Optimized coverage',data.optimized+'%'],['Stress coverage',data.stressed_optimized+'%'],['At-risk operating hours',String(data.risk_hours)]].map(([name,value])=><article key={name}><small>{name}</small><strong>{value}</strong></article>)}</div>
   <div className="lm-chart"><h3>72-hour service continuity outlook</h3><p>Modeled operating hours only · select an hour for environmental context</p><div className="lm-legend"><span>Baseline</span><span>Optimized</span></div><div className="lm-bars">{data.points.map((p,i)=><button key={p.time} className={i===selected?'chosen':''} aria-label={fmt(p.time)+' baseline '+p.baseline+' percent'} onClick={()=>setSelected(i)}><span style={{height:p.baseline+'%'}}/><span style={{height:p.optimized+'%'}}/></button>)}</div>
   {point&&<p>{fmt(point.time)} IST · baseline {point.baseline}% · optimized {point.optimized}% · visibility {point.visibility_m??'Unavailable'} m · temperature {point.temperature_c??'Unavailable'} °C · US AQI {point.us_aqi??'Unavailable'}</p>}</div>
   <div className="lm-grid"><article><h3>Preparedness signals</h3><strong>{data.severity==='elevated'?data.risk_hours+' hours below '+data.threshold+'%':'No modeled threshold breach'}</strong><p>{data.next_risk?'First projected breach: '+fmt(data.next_risk)+' IST':'No breach identified in the modeled horizon.'}</p>{status.status!=='available'&&<p>Stale result: do not interpret as current conditions.</p>}<h4>Recent threshold transitions</h4>{status.history.length?status.history.map(e=><p key={e.time+e.severity}>{fmt(e.time)} · {e.severity==='elevated'?'Elevated planning risk':'Below alert threshold'} · {e.risk_hours} hours</p>):<p>No recorded transitions this server session.</p>}</article><article><h3>Recommended portfolio</h3><strong>{rupee(data.cost)} / {rupee(data.budget)}</strong>{data.actions.length?data.actions.map(a=><p key={a}>↳ {a}</p>):<p>No additional intervention selected.</p>}<p>Calculated by the existing robust portfolio optimizer.</p></article></div>
   <details><summary>Forecast provenance &amp; coverage</summary><p>{data.source} · retrieved {fmt(data.retrieved_at)} IST · {fmt(data.forecast_start)} to {fmt(data.forecast_end)} IST.</p><p>Missing hourly values: {Object.entries(data.missing_hours).map(([k,v])=>k+' '+v+'/72').join(' · ')}. Missing values do not imply safety.</p><p>{data.limitation}</p></details>
  </>}
  {alertsOnly?<PredictiveAlertsPanel report={status?.alert_intelligence} city={city}/>:<p><a href="#predictive-alerts">Open predictive alert intelligence ↗</a></p>}
  <p className="lm-foot">Browser checks every 30 seconds. {HOSTED?'Hosted refresh is request-driven; history is instance-local, not continuous background monitoring. ':''}Alerts are planning signals, not emergency dispatch. The monitored facility is an illustrative reference plan.</p>
 </section>
}
