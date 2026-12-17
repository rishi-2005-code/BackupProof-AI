import {useEffect,useId,useState} from 'react'
import {Activity,AlertTriangle,Network,ScanLine,ShieldCheck,Play,Pause} from 'lucide-react'
import './PremiumXRay.css'

export type XNode={id:string;label:string;kind:string;depends_on:string[];serves?:string[];slots?:number}
export type Shared={resource:string;providers:string[]}
export type Frame={hour:number;availability:Record<string,number>}
type Props={nodes:XNode[];shared:Shared[];availability:Record<string,number>;hour:number}
const pct=(v:number|undefined)=>v===undefined?'Unknown':Math.round(v*100)+'%'
const status=(v:number|undefined)=>v===undefined?'unknown':v<.5?'critical':v<1?'degraded':'healthy'
const columns=['resource','provider','service']
const names=['RESOURCE LAYER','PROVIDER LAYER','SERVICE LAYER']

export function PremiumXRay({nodes,shared,availability,hour}:Props){
 const uid=useId().replace(/[^a-zA-Z0-9_-]/g,'')
 const [selected,setSelected]=useState('')
 const [onlyRisk,setOnlyRisk]=useState(false)
 const byId=new Map(nodes.map(n=>[n.id,n]))
 const sharedIds=new Set(shared.map(s=>s.resource))
 const linkedProviders=new Set(shared.flatMap(s=>s.providers))
 const affected=nodes.filter(n=>n.kind==='provider'&&(availability[n.id]??1)<1)
 const critical=nodes.filter(n=>n.kind==='resource'&&(availability[n.id]??1)<.5)
 const focus=byId.get(selected)??byId.get(shared[0]?.resource??'')??nodes[0]
 const related=new Set([focus?.id??'',...(focus?.depends_on??[]),...(focus?.serves??[]),...nodes.filter(n=>n.depends_on.includes(focus?.id??'')||n.serves?.includes(focus?.id??'')).map(n=>n.id),...(shared.find(s=>s.resource===focus?.id)?.providers??[])])
 const groups=columns.map(k=>nodes.filter(n=>n.kind===k))
 const height=Math.max(360,Math.max(...groups.map(g=>g.length))*92+78)
 const positions=new Map<string,{x:number;y:number}>()
 groups.forEach((g,i)=>g.forEach((n,j)=>positions.set(n.id,{x:20+i*250,y:50+(height-70-g.length*84)/2+j*84})))
 const edges=nodes.flatMap(n=>[...n.depends_on.map(d=>({from:d,to:n.id,dependency:true})),...(n.serves??[]).map(s=>({from:n.id,to:s,dependency:false}))])
 const direct=edges.filter(e=>e.from===focus?.id||e.to===focus?.id)
 const linked=shared.find(s=>s.resource===focus?.id)
 return <section className="pxr" aria-label="Interactive dependency X-Ray">
  <div className="pxr-head"><div><div className="pxr-kicker"><ScanLine size={15}/> SHARED-FATE INTELLIGENCE / 01</div><h4>Dependency propagation at selected hour</h4><p>Trace the shared resource, follow its blast radius, and inspect the solver's actual availability values.</p></div><div className="pxr-time"><Activity size={14}/> MODEL HOUR {String(hour).padStart(2,'0')} / 72</div></div>
  <div className="pxr-kpis">
   <article><Network size={18}/><small>Shared resources</small><strong>{shared.length}</strong><span>Common failure domains</span></article>
   <article><AlertTriangle size={18}/><small>Critical resources</small><strong className={critical.length?'pxr-red':''}>{critical.length}</strong><span>Below 50% availability</span></article>
   <article><Activity size={18}/><small>Degraded providers</small><strong className={affected.length?'pxr-amber':''}>{affected.length}<em> / {groups[1].length}</em></strong><span>Below full availability</span></article>
   <article><ShieldCheck size={18}/><small>Shared-domain providers</small><strong>{linkedProviders.size}</strong><span>Structurally connected</span></article>
  </div>
  <div className="pxr-layout">
   <div className="pxr-canvas"><div className="pxr-toolbar"><span><i/> DEPENDENCY TOPOLOGY</span><button type="button" aria-pressed={onlyRisk} onClick={()=>setOnlyRisk(v=>!v)}>{onlyRisk?'Show all paths':'Highlight risk paths'}</button></div>
    <div className="pxr-scroll"><svg viewBox={'0 0 770 '+height} role="group" aria-label="Interactive resource provider service network">
     <defs><pattern id={uid+'grid'} width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="#203c53" strokeWidth=".65"/></pattern></defs>
     <rect width="770" height={height} fill={'url(#'+uid+'grid)'}/>
     {names.map((n,i)=><g key={n}><rect x={10+i*250} y="10" width="234" height={height-20} rx="12" fill="#13243a" fillOpacity=".24" stroke="#28405a" strokeDasharray="3 6"/><text className="pxr-column" x={24+i*250} y="31">{n}</text></g>)}
     {edges.map((e,i)=>{const a=positions.get(e.from),b=positions.get(e.to);if(!a||!b)return null;const v=availability[e.from],risk=v!==undefined&&v<1,hit=related.has(e.from)&&related.has(e.to);const same=a.x===b.x;const d=same?'M '+(a.x+214)+' '+(a.y+30)+' C '+(a.x+244)+' '+(a.y+30)+' '+(b.x+244)+' '+(b.y+30)+' '+(b.x+214)+' '+(b.y+30):'M '+(a.x+214)+' '+(a.y+30)+' C '+(a.x+240)+' '+(a.y+30)+' '+(b.x-26)+' '+(b.y+30)+' '+b.x+' '+(b.y+30);return <g key={i} className={(risk?'pxr-edge risk':'pxr-edge')+(hit?' selected':'')+(onlyRisk&&!risk?' dim':'')}><path d={d}/>{risk&&<path className="pxr-pulse" d={d}/>}</g>})}
     {nodes.map(n=>{const p=positions.get(n.id);if(!p)return null;const v=availability[n.id],s=status(v),chosen=focus?.id===n.id,sharedResource=sharedIds.has(n.id);return <g key={n.id} className={'pxr-node '+s+(chosen?' chosen':'')+(onlyRisk&&s==='healthy'&&!sharedResource?' dim':'')} role="button" tabIndex={0} aria-label={'Inspect '+n.label} aria-pressed={chosen} onClick={()=>setSelected(n.id)} onKeyDown={e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();setSelected(n.id)}}}>
      <title>{n.label} · {n.kind==='service'?'Service demand':pct(v)+' available'}</title>
      <rect className="pxr-node-body" x={p.x} y={p.y} width="214" height="60" rx="11"/>
      <circle cx={p.x+16} cy={p.y+16} r="4.5" className="pxr-node-dot"/>
      <text x={p.x+27} y={p.y+20} className="pxr-node-tag">{sharedResource?'SHARED RESOURCE':n.kind.toUpperCase()}</text>
      <text x={p.x+10} y={p.y+36} className="pxr-node-label">{n.label.length>29?n.label.slice(0,27)+'…':n.label}</text>
      <text x={p.x+10} y={p.y+51} className="pxr-node-stat">{n.kind==='service'?(n.slots===undefined?'Service demand':n.slots+' nominal slots/day'):pct(v)+' available'}</text>
     </g>})}
    </svg></div>
    <div className="pxr-legend"><span><i className="ok"/>Available</span><span><i className="warn"/>Degraded</span><span><i className="bad"/>Critical</span><span>Click any node to inspect</span></div>
   </div>
   <aside className="pxr-inspector" aria-label="Selected node details"><div className="pxr-kicker">NODE INSPECTOR</div>{focus&&<><span className={'pxr-state '+status(availability[focus.id])}>{focus.kind==='service'?'Service node':status(availability[focus.id])}</span><h5>{focus.label}</h5><small>{focus.kind==='service'?'Resource availability (not coverage)':'Modeled availability'}</small><div className="pxr-value">{pct(availability[focus.id])}</div><div className="pxr-meter"><i style={{width:Math.max(0,Math.min(100,(availability[focus.id]??0)*100))+'%'}}/></div>
    <dl><div><dt>Direct links</dt><dd>{direct.length}</dd></div><div><dt>Shared domain</dt><dd>{sharedIds.has(focus.id)||linkedProviders.has(focus.id)?'Yes':'No'}</dd></div>{linked&&<div><dt>Dependent providers</dt><dd>{linked.providers.length}</dd></div>}</dl>
    <p>{linked?'This resource is a common dependency of '+linked.providers.map(id=>byId.get(id)?.label??id).join(' and ')+'. A failure here may affect multiple backups simultaneously.':focus.kind==='provider'?'Inspect its upstream resources to understand the modeled availability.':focus.kind==='service'?'Actual covered appointments are computed separately by the capacity solver.':'No shared provider dependency was returned for this resource.'}</p>
    <div className="pxr-related">{[...related].filter(id=>id&&id!==focus.id&&byId.has(id)).map(id=><button type="button" key={id} onClick={()=>setSelected(id)}>Inspect: {byId.get(id)?.label}</button>)}</div></>}
   </aside>
  </div>
  <p className="pxr-foot">Live view of a computed planning scenario, not real hospital telemetry. Availability is not appointment coverage. Red paths indicate upstream resource impairment, not a clinical safety classification.</p>
 </section>
}

export function XRayTimeline({nodes,shared,frames,initialHour=8}:{nodes:XNode[];shared:Shared[];frames:Frame[];initialHour?:number}){
 const [hour,setHour]=useState(initialHour)
 const [playing,setPlaying]=useState(false)
 useEffect(()=>{if(!playing)return;const timer=window.setInterval(()=>setHour(h=>(h+1)%72),650);return()=>window.clearInterval(timer)},[playing])
 const frame=frames.find(f=>f.hour===hour)
 return <div className="pxr-timeline"><div className="pxr-timeline-control"><button type="button" onClick={()=>setPlaying(v=>!v)} aria-label={playing?'Pause outage timeline':'Play outage timeline'}>{playing?<Pause size={16}/>:<Play size={16}/>} {playing?'Pause':'Play'} timeline</button><label>Simulation hour <strong>{hour}</strong><input type="range" aria-label="X-Ray simulation hour" min={0} max={71} value={hour} onChange={e=>{setPlaying(false);setHour(Number(e.target.value))}}/></label><span>72-hour model</span></div><PremiumXRay nodes={nodes} shared={shared} availability={frame?.availability??{}} hour={hour}/></div>
}

type Scenario={plan:{nodes:XNode[]};failures:{start:number}[]}
type Result={shared:Shared[];baseline:{timeline:Frame[]}}
export default function XRayScenario({api}:{api:string}){
 const [data,setData]=useState<{input:Scenario;result:Result}|null>(null),[error,setError]=useState(''),[retry,setRetry]=useState(0)
 useEffect(()=>{const ctrl=new AbortController();setError('');async function load(){try{const d=await fetch(api+'/api/advanced/demo',{signal:ctrl.signal});if(!d.ok)throw Error('Scenario unavailable');const input:Scenario=await d.json();const r=await fetch(api+'/api/advanced/assess',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(input),signal:ctrl.signal});if(!r.ok)throw Error('Solver unavailable ('+r.status+')');const result:Result=await r.json();if(!ctrl.signal.aborted)setData({input,result})}catch(e){if(!ctrl.signal.aborted)setError(String(e))}}void load();return()=>ctrl.abort()},[api,retry])
 return <div className="pxr-standalone">{data?<XRayTimeline nodes={data.input.plan.nodes} shared={data.result.shared} frames={data.result.baseline.timeline} initialHour={data.input.failures[0]?.start??8}/>:error?<div role="alert">{error} <button onClick={()=>setRetry(n=>n+1)}>Retry X-Ray</button></div>:<p role="status">Computing the 72-hour dependency model…</p>}</div>
}
