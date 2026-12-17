import {useEffect,useState} from 'react'
import './HistoricalArchivePanel.css'
import {HistoryTrends,Comparison,Evidence} from './PremiumExperience'
type Health={scope:string;unit:string;source:string;url:string;period_type:string;series:[string,number][]}
type Catalog={city:string;city_name:string;years:number[];window:string;healthcare:Health;health_limitation:string}
type Row={time:string;temperature_2m:number|null;relative_humidity_2m:number|null;precipitation:number|null;visibility:number|null;us_aqi:number|null;pm2_5:number|null;pm10:number|null}
type Data={city:string;year:number;status:string;rows:Row[];coverage:Record<string,number>;sources:{id:string;label:string;url:string;status:string;retrieved_at:string|null}[];summary:{min_temperature_c:number|null;min_visibility_m:number|null;low_visibility_hours:number|null;max_us_aqi:number|null};replay:{baseline:number;optimized:number;stress:number;cost:number;risk_hours:number;budget:number}|null;limitation:string}
const fields=[['temperature_2m','Temperature (°C)'],['relative_humidity_2m','Humidity (%)'],['precipitation','Precipitation (mm)'],['visibility','Visibility (m)'],['us_aqi','US AQI'],['pm2_5','PM2.5 (µg/m³)'],['pm10','PM10 (µg/m³)']] as const
const fmt=(n:number|null)=>n===null?'Unavailable':n.toLocaleString('en-IN',{maximumFractionDigits:2})
export default function HistoricalArchivePanel({api}:{api:string}){
 const [city,setCity]=useState('lucknow'),[year,setYear]=useState(2024)
 const [catalog,setCatalog]=useState<Catalog|null>(null),[data,setData]=useState<Data|null>(null)
 const [busy,setBusy]=useState(false),[error,setError]=useState('')
 const [allFields,setAllFields]=useState(false)
 useEffect(()=>{const c=new AbortController();fetch(api+'/api/archive-data/catalog?city='+city,{signal:c.signal}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(d=>{if(!c.signal.aborted)setCatalog(d)}).catch(()=>{if(!c.signal.aborted)setError('Healthcare source catalog unavailable.')});return()=>c.abort()},[api,city])
 async function load(){
   setBusy(true);setError('');setData(null)
   try{const r=await fetch(api+'/api/archive-data/window?city='+city+'&year='+year);if(!r.ok)throw Error('Archive request failed');setData(await r.json())}
   catch(e){setError(String(e))}finally{setBusy(false)}
 }
 function csv(){
   if(!data)return
   const keys=fields.map(f=>f[0])
   const lines=['time,'+keys.join(','),...data.rows.map(row=>[row.time,...keys.map(k=>row[k]??'')].join(','))]
   const url=URL.createObjectURL(new Blob([lines.join('\n')],{type:'text/csv'}));const a=document.createElement('a');a.href=url;a.download='backupproof-'+city+'-'+year+'-archive.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
 }
 function provenance(){
   if(!data)return
   const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='backupproof-'+city+'-'+year+'-provenance.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)
 }
 const health=catalog?.healthcare
 return <section className="ha-panel" id="historical-archive-data">
  <div className="ha-head"><div><small>RESEARCH INTELLIGENCE / 52</small><h2>Historical environmental evidence</h2><p>Compare archived winter conditions and replay the reference plan using dated inputs.</p></div></div>
  <div className="ha-controls"><label>Archive city<select value={city} disabled={busy} onChange={e=>{setCity(e.target.value);setCatalog(null);setData(null);setError('')}}>{['lucknow','delhi','shimla','mumbai'].map(c=><option value={c} key={c}>{c[0].toUpperCase()+c.slice(1)}</option>)}</select></label><label>Winter window<select value={year} disabled={busy} onChange={e=>{setYear(Number(e.target.value));setData(null)}}>{[2024,2025,2026].map(y=><option key={y} value={y}>14–16 Jan {y}</option>)}</select></label><button disabled={busy} onClick={()=>void load()}>{busy?'Retrieving archives…':'Load historical dataset'}</button></div>
  {error&&<p role="alert">{error}</p>}{busy&&<div className="pe-loading" role="status">Retrieving dated environmental archives…</div>}
  {data&&<><p role="status">Archive: {data.status} · 72 hourly timestamps · IST</p><div className="ha-kpis">{[['Minimum temperature',fmt(data.summary.min_temperature_c)+' °C'],['Minimum visibility',fmt(data.summary.min_visibility_m)+' m'],['Low visibility (<1 km)',fmt(data.summary.low_visibility_hours)+' hours'],['Maximum US AQI',fmt(data.summary.max_us_aqi)]].map(([name,value])=><article key={name}><small>{name}</small><strong>{value}</strong></article>)}</div>
   <button type="button" aria-pressed={allFields} onClick={()=>setAllFields(v=>!v)}>{allFields?'Show four key variables':'Show all seven variables'}</button>
   <HistoryTrends key={data.city+'-'+data.year} times={data.rows.map(r=>r.time)} series={fields.filter(([k])=>allFields||['temperature_2m','visibility','us_aqi','pm2_5'].includes(k)).map(([k,label],i)=>({label,values:data.rows.map(r=>r[k]),color:['#69def4','#f9b65e','#fb7185','#a5a0ff','#46d3ae','#e6c779','#9eb8e9'][i]}))}/>
   {data.replay&&<section className="pe-section"><Evidence kind="model"/><h3>Historical scenario comparison</h3><Comparison rows={[{label:'Nominal coverage',before:data.replay.baseline,after:data.replay.optimized}]}/><p>Stressed optimized coverage: {data.replay.stress}% · Portfolio ₹{fmt(data.replay.cost)}</p></section>}
   <div className="ha-grid"><article><h3>Archive completeness</h3>{fields.map(([key,label])=><p key={key}>{label}: {data.coverage[key]}/72</p>)}{data.sources.map(s=><p key={s.id}><a href={s.url} target="_blank" rel="noreferrer">{s.label}</a> · {s.status}{s.retrieved_at?' · retrieved '+new Date(s.retrieved_at).toLocaleString('en-IN',{timeZone:'Asia/Kolkata'})+' IST':''}</p>)}</article><article><h3>Historical-input replay</h3>{data.replay?<><p>Reference-plan baseline <b>{data.replay.baseline}%</b></p><p>Optimized <b>{data.replay.optimized}%</b> · stressed optimized {data.replay.stress}%</p><p>Portfolio ₹{fmt(data.replay.cost)} / ₹{fmt(data.replay.budget)} · {data.replay.risk_hours} modeled low-coverage hours</p></>:<p>Replay withheld: all 72 temperature, visibility and AQI inputs are required. No synthetic substitution.</p>}<p>{data.limitation}</p><button onClick={csv}>Download hourly CSV</button> <button onClick={provenance}>Download data &amp; provenance JSON</button></article></div></>}
  <article className="ha-health"><h3>Published healthcare activity</h3>{health?<><p>{health.scope} · {health.unit} · {health.period_type}</p><table><thead><tr><th>Period</th><th>Reported value</th></tr></thead><tbody>{health.series.map(([period,value])=><tr key={period}><td>{period}</td><td>{fmt(value)}</td></tr>)}</tbody></table><p><a href={health.url} target="_blank" rel="noreferrer">{health.source} ↗</a></p><p>{catalog?.health_limitation} Values from different cities have different institutional scope and are not directly comparable.</p></>:<p>Loading published statistics…</p>}</article>
  <FogEventReplay api={api}/>
  <p className="ha-foot">Data attribution: <a href="https://open-meteo.com/" target="_blank" rel="noreferrer">Open-Meteo</a> · <a href="https://cds.climate.copernicus.eu/" target="_blank" rel="noreferrer">Copernicus ERA5</a> · <a href="https://atmosphere.copernicus.eu/" target="_blank" rel="noreferrer">CAMS</a>. Historical environmental inputs do not establish prediction accuracy without matched hospital outcomes.</p>
 </section>
}

type FogReplay={event:string;source:string;reported_visibility_m:number;observation_scope:string;assumption:string;cost:number;cases:{assumed_operating_hours:number;baseline:number;optimized:number;gain_pp:number}[];limitation:string}
function FogEventReplay({api}:{api:string}){
 const [data,setData]=useState<FogReplay|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState('')
 async function run(){setBusy(true);setError('');try{const r=await fetch(api+'/api/advanced/event-replay');if(!r.ok)throw Error('Replay unavailable: '+r.status);setData(await r.json())}catch(e){setError(String(e))}finally{setBusy(false)}}
 return <article className="ha-health"><h3>January 2025 · IMD observed fog event</h3><p>Official IMD bulletin dated 6 January 2025 reports zero visibility in Lucknow in its preceding 24-hour weather summary. Timing and duration are not given.</p><button disabled={busy} onClick={()=>void run()}>{busy?'Running event sensitivity…':'Run event-anchored counterfactual'}</button>{error&&<p role="alert">{error}</p>}{data&&<><p><a href={data.source} target="_blank" rel="noreferrer">Official IMD report (page 1)</a> · {data.reported_visibility_m} m reported. {data.observation_scope}</p><p><Evidence kind="assumption"/> {data.assumption}</p><Evidence kind="model"/><Comparison rows={data.cases.map(x=>({label:x.assumed_operating_hours+" h assumed fog",before:x.baseline,after:x.optimized}))}/><table><thead><tr><th>Assumed operating-hour fog duration</th><th>Original coverage</th><th>Fixed portfolio coverage</th><th>Gain (pp)</th></tr></thead><tbody>{data.cases.map(x=><tr key={x.assumed_operating_hours}><td>{x.assumed_operating_hours} h</td><td>{x.baseline}%</td><td>{x.optimized}%</td><td>{x.gain_pp}</td></tr>)}</tbody></table><p>Fixed portfolio ₹{data.cost.toLocaleString('en-IN')}. {data.limitation}</p></>}</article>
}
