import {useEffect,useState} from 'react'
import './GeographyPanel.css'
import {Evidence} from './PremiumExperience'
type Facility={id:string;name:string;short:string;lat:number;lon:number;locality:string;directory:string;coordinate_source:string;osm?:string;coordinate_note:string;city:string}
type Route={distance_km:number;minutes:number;geometry:number[][]}
type Leg={destination:string;straight_km:number;routes:Route[];status:string;retrieved_at:string|null}
type Overlap={shared_segments:number;a_segments:number;b_segments:number;shared_percent_of_shorter:number;diversity_index:number}
type Comparison={a:number;b:number;overlap:Overlap|null;total_km:number;total_minutes:number}
type Result={origin:string;a:Leg;b:Leg;status:string;comparisons:Comparison[];suggested:Comparison|null;metric:string;limitation:string}
const money=(n:number)=>n.toFixed(1)
type Catalog={city:string;region:string;map_center:[number,number];map_zoom:number;defaults:[string,string,string];directory:string;facilities:Facility[]}
const width=640,height=540
const cities=[['lucknow','Lucknow'],['delhi','Delhi'],['shimla','Shimla'],['mumbai','Mumbai']]
export default function GeographyPanel({api}:{api:string}){
 const [city,setCity]=useState('lucknow')
 const [catalog,setCatalog]=useState<Catalog|null>(null)
 const facilities=catalog?.facilities??[]
 const [origin,setOrigin]=useState('kgmu'),[a,setA]=useState('civil'),[b,setB]=useState('sgpgi')
 const [result,setResult]=useState<Result|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState('')
 const [ia,setIa]=useState(0),[ib,setIb]=useState(0),[selected,setSelected]=useState('kgmu')
 const [basemap,setBasemap]=useState(false)
 const [links,setLinks]=useState(false)
 useEffect(()=>{const c=new AbortController();fetch(api+'/api/geo/facilities?city='+city,{signal:c.signal}).then(r=>{if(!r.ok)throw Error();return r.json()}).then((d:Catalog)=>{if(c.signal.aborted)return;setCatalog(d);setOrigin(d.defaults[0]);setA(d.defaults[1]);setB(d.defaults[2]);setSelected(d.defaults[0])}).catch(()=>{if(!c.signal.aborted)setError('Facility catalog unavailable.')});return()=>c.abort()},[api,city])
 const routeA=result?.a.routes[ia],routeB=result?.b.routes[ib]
 // Fit all facilities and both selected route geometries within the viewport.
 const coords=[...facilities.map(f=>[f.lon,f.lat]),...(routeA?.geometry??[]),...(routeB?.geometry??[])]
 const worldXY=(lon:number,lat:number,z:number)=>[(lon+180)/360*256*2**z,(1-Math.asinh(Math.tan(lat*Math.PI/180))/Math.PI)/2*256*2**z]
 let zoom=catalog?.map_zoom??12
 let center=worldXY(...(catalog?.map_center??[80.94,26.808] as [number,number]),zoom)
 while(coords.length){
   const projected=coords.map(([lon,lat])=>worldXY(lon,lat,zoom))
   const xs=projected.map(p=>p[0]),ys=projected.map(p=>p[1])
   const minX=Math.min(...xs),maxX=Math.max(...xs),minY=Math.min(...ys),maxY=Math.max(...ys)
   center=[(minX+maxX)/2,(minY+maxY)/2]
   if((maxX-minX<=width-150&&maxY-minY<=height-100)||zoom<=8)break
   zoom--
 }
 const left=center[0]-width/2,top=center[1]-height/2
 const project=(lon:number,lat:number)=>{const p=worldXY(lon,lat,zoom);return [p[0]-left,p[1]-top]}
 const tiles=Array.from({length:Math.floor((left+width)/256)-Math.floor(left/256)+1},(_,i)=>Math.floor(left/256)+i).flatMap(x=>Array.from({length:Math.floor((top+height)/256)-Math.floor(top/256)+1},(_,i)=>({x,y:Math.floor(top/256)+i})))
 const switchCity=(v:string)=>{setCity(v);setCatalog(null);setResult(null);setError('');setIa(0);setIb(0);setBasemap(false);setLinks(false)}
 const change=(setter:(v:string)=>void,v:string)=>{setter(v);setResult(null);setError('')}
 async function run(){
   setBusy(true);setError('');setResult(null);setIa(0);setIb(0)
   try{const q=new URLSearchParams({city,origin,a,b});const res=await fetch(api+'/api/geo/compare?'+q);if(!res.ok)throw Error('Road network request failed.');const data:Result=await res.json();setResult(data)}
   catch(e){setError(String(e))}finally{setBusy(false)}
 }
 const metric=result?.comparisons.find(p=>p.a===ia&&p.b===ib)?.overlap
 const place=facilities.find(f=>f.id===selected)
 const routePath=(r:Route)=>r.geometry.map(([lon,lat],i)=>{const [x,y]=project(lon,lat);return (i?'L':'M')+x.toFixed(1)+' '+y.toFixed(1)}).join(' ')
 const valid=new Set([origin,a,b]).size===3
 return <section className="geo-panel" id="geo-intelligence">
   <div className="geo-head"><div><small>INFRASTRUCTURE INTELLIGENCE / 51</small><h2>Regional geographic intelligence</h2><p>{catalog?.region??cities.find(c=>c[0]===city)?.[1]} · public hospital locations and mapped road network</p></div>{catalog&&<a href={catalog.directory} target="_blank" rel="noreferrer">Official hospital directory ↗</a>}</div>
   <div className="geo-controls"><label>Geographic city<select value={city} disabled={busy} onChange={e=>switchCity(e.target.value)}>{cities.map(([id,name])=><option key={id} value={id}>{name}</option>)}</select></label>{[{label:'Reference facility',value:origin,set:setOrigin},{label:'Candidate A',value:a,set:setA},{label:'Candidate B',value:b,set:setB}].map(c=><label key={c.label}>{c.label}<select disabled={busy} value={c.value} onChange={e=>change(c.set,e.target.value)}>{facilities.map(f=><option key={f.id} value={f.id}>{f.short}</option>)}</select></label>)}<button disabled={busy||!valid||facilities.length<3} onClick={()=>void run()}>{busy?'Retrieving road network…':'Compare road corridors'}</button></div>
   {!valid&&<p role="alert">Select three distinct facilities.</p>}{error&&<p role="alert">{error}</p>}
   <div className="geo-mapgrid"><div><div className="geo-mapbar"><button onClick={()=>setBasemap(v=>!v)}>{basemap?'Hide street basemap':'Load OpenStreetMap basemap'}</button><button aria-pressed={links} onClick={()=>setLinks(v=>!v)}>{links?'Hide hypothetical links':'Show hypothetical links'}</button><span>Campus reference points · select a marker</span></div>
   <svg viewBox={`0 0 ${width} ${height}`} className="geo-map" role="img" aria-label="Geographic hospital map with road corridors"><rect width={width} height={height} fill="#12283a"/>
    {basemap&&tiles.map(t=><image key={t.x+':'+t.y} href={`https://tile.openstreetmap.org/${zoom}/${t.x}/${t.y}.png`} x={t.x*256-left} y={t.y*256-top} width="256" height="256"/>)}
    {!basemap&&Array.from({length:10},(_,i)=><g key={i}><path d={`M${i*70} 0 V540 M0 ${i*60} H640`} stroke="#244254" strokeWidth=".6"/></g>)}
    {routeA&&<path d={routePath(routeA)} stroke="#0b1823" strokeWidth="8" fill="none" strokeLinejoin="round"/>}{routeB&&<path d={routePath(routeB)} stroke="#0b1823" strokeWidth="8" fill="none" strokeLinejoin="round"/>}
    {routeA&&<path d={routePath(routeA)} stroke="#38bdf8" strokeWidth="4" fill="none" strokeLinejoin="round"/>}{routeB&&<path d={routePath(routeB)} stroke="#f59e0b" strokeWidth="4" fill="none" strokeLinejoin="round"/>}
    {links&&facilities.filter(f=>f.id===a||f.id===b).map(f=>{const o=facilities.find(p=>p.id===origin);if(!o)return null;const [x,y]=project(o.lon,o.lat),[xx,yy]=project(f.lon,f.lat);return <path key={f.id} d={'M '+x+' '+y+' L '+xx+' '+yy} stroke={f.id===a?'#38bdf8':'#f59e0b'} strokeWidth="2" strokeDasharray="7 6" fill="none"/>})}
    {facilities.map(f=>{const [x,y]=project(f.lon,f.lat);return <g key={f.id} role="button" tabIndex={0} aria-label={f.name} onClick={()=>setSelected(f.id)} onKeyDown={e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();setSelected(f.id)}}} style={{cursor:'pointer'}}><circle cx={x} cy={y} r={selected===f.id?12:8} fill={f.id===origin?'#6ee7b7':f.id===a?'#38bdf8':f.id===b?'#f59e0b':'#d0e2ef'} stroke="#0b1725" strokeWidth="3"/><text x={x+13} y={y-10} fill="#fff" stroke="#0b1725" strokeWidth="3" paintOrder="stroke" fontSize="14" fontWeight="bold">{f.short}</text></g>})}
   </svg><div className="geo-attribution"><a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap contributors · ODbL</a> · <a href="https://routing.openstreetmap.de/about.html" target="_blank" rel="noreferrer">OSRM / FOSSGIS</a> · <a href="https://www.openstreetmap.org/fixthemap" target="_blank" rel="noreferrer">Fix the map</a></div></div>
   <div className="geo-info"><h3>Facility evidence</h3>{place&&<><strong>{place.name}</strong><p>{place.locality}, India</p><p>Approximate coordinates: {place.lat.toFixed(5)}, {place.lon.toFixed(5)}</p><p>{place.coordinate_note}</p><a href={place.directory} target="_blank" rel="noreferrer">Official directory ↗</a><a href={place.coordinate_source} target="_blank" rel="noreferrer">Coordinate source ↗</a><a href={place.osm??`https://www.openstreetmap.org/?mlat=${place.lat}&mlon=${place.lon}#map=16/${place.lat}/${place.lon}`} target="_blank" rel="noreferrer">Open map ↗</a></>}
   <h3>Route intelligence</h3>{links&&<p>Dashed lines are hypothetical relationships, not road routes or measured hazard zones.</p>}<Evidence kind="source"/> <Evidence kind="assumption"/><p>Compare two hypothetical backup corridors from a common reference facility. Actual provider contracts and service capacity are not inferred.</p><p><span style={{color:'#38bdf8'}}>● Candidate A</span> · <span style={{color:'#f59e0b'}}>● Candidate B</span></p>{result&&<p>Road network status: {result.status} · routes are estimates, not live traffic.</p>}</div></div>
   {result&&<><div className="geo-cards">{[{leg:result.a,index:ia,set:setIa,label:'Candidate A'},{leg:result.b,index:ib,set:setIb,label:'Candidate B'}].map(c=><article key={c.label}><h3>{c.label} · {facilities.find(f=>f.id===c.leg.destination)?.short}</h3>{c.leg.routes.length?<><label>Route <select value={c.index} onChange={e=>c.set(Number(e.target.value))}>{c.leg.routes.map((r,i)=><option key={i} value={i}>{i===0?'Primary':'Alternative '+i} · {r.distance_km} km</option>)}</select></label><strong>{c.leg.routes[c.index].distance_km} km</strong><p>Estimated drive: {c.leg.routes[c.index].minutes} min · straight-line {c.leg.straight_km} km</p><small>Retrieved {c.leg.retrieved_at?new Date(c.leg.retrieved_at).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'}):'Unavailable'} IST</small></>:<p>Road routing unavailable. Straight-line distance only: {c.leg.straight_km} km.</p>}</article>)}<article><h3>Corridor diversity index</h3><Evidence kind="model"/><strong>{metric?money(metric.diversity_index)+'/100':'Unavailable'}</strong><p>{metric?`${metric.shared_segments} shared mapped segments · ${metric.shared_percent_of_shorter}% of shorter corridor`:'Requires both route node annotations.'}</p>{metric&&<><small>Shared proportion of shorter route</small><div className="pe-geo-meter"><i style={{width:Math.min(100,Math.max(0,metric.shared_percent_of_shorter))+'%'}}/></div></>}{result.suggested&&<button onClick={()=>{setIa(result.suggested!.a);setIb(result.suggested!.b)}}>Select lowest-overlap pair</button>}</article></div><details><summary>How route diversity is calculated</summary><p>{result.metric} {result.limitation}</p><p>Candidate locations are real; the assumed backup relationship is illustrative. Do not use these estimates for emergency dispatch.</p></details></>}
   <p className="geo-foot">Mapped geography is separate from the reference-plan capacity model. No patient records or paid AWS services are used.</p>
 </section>
}
