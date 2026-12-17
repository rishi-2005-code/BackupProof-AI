import { useEffect, useState } from 'react'
import './HistoricalPanel.css'

type EventRecord = { id:string; city:string; date:string; label:string; scenario:string; observations:{label:string;value:number;unit:string}[]; source:string;source_url:string;relevance:string }
type Replay = {event:EventRecord; summary:{total_demand:number;baseline_covered:number;improved_covered:number;baseline_coverage:number;improved_coverage:number;additional_slots_covered:number}; limitation:string;hospital_outcomes_validated:boolean}

export default function HistoricalPanel({api}:{api:string}) {
  const [events,setEvents]=useState<EventRecord[]>([])
  const [selected,setSelected]=useState('')
  const [result,setResult]=useState<Replay|null>(null)
  const [error,setError]=useState('')
  const [loading,setLoading]=useState(true)
  const [retry,setRetry]=useState(0)
  useEffect(()=>{
    const ctrl=new AbortController()
    fetch(`${api}/api/historical-events`,{signal:ctrl.signal}).then(r=>{if(!r.ok)throw Error('Catalogue unavailable');return r.json()}).then((r:{events:EventRecord[]})=>{if(!ctrl.signal.aborted){setEvents(r.events);setSelected(r.events[0]?.id??'');setError('')}}).catch(()=>{if(!ctrl.signal.aborted){setError('Cannot load historical evidence. Check backend.');setLoading(false)}})
    return ()=>ctrl.abort()
  },[api,retry])
  useEffect(()=>{
    if(!selected)return
    const ctrl=new AbortController()
    setLoading(true);setResult(null);setError('')
    fetch(`${api}/api/historical-events/${encodeURIComponent(selected)}`,{signal:ctrl.signal}).then(r=>{if(!r.ok)throw Error('Replay failed');return r.json()}).then((r:Replay)=>{if(!ctrl.signal.aborted)setResult(r)}).catch(()=>{if(!ctrl.signal.aborted)setError('Replay unavailable. Check backend.')}).finally(()=>{if(!ctrl.signal.aborted)setLoading(false)})
    return ()=>ctrl.abort()
  },[api,selected,retry])
  return <section id="historical-intelligence" className="hist-panel">
    <div className="hist-kicker">HISTORICAL EVIDENCE / 13</div>
    <h2>Real winter events. Transparent simulations.</h2>
    <p className="hist-muted">Compare documented hazards with a fictional hospital preparedness exercise.</p>
    <label className="hist-control">Historical event <select value={selected} onChange={e=>setSelected(e.target.value)}>{events.map(e=><option key={e.id} value={e.id}>{e.city} · {e.date} · {e.label}</option>)}</select></label>
    {error&&<div role="alert">{error} <button onClick={()=>setRetry(v=>v+1)}>Retry</button></div>}
    {loading&&!error&&<p role="status">Loading historical evidence…</p>}
    {result&&<>
      <div className="hist-card"><div className="hist-kicker">OBSERVED / HISTORICAL RECORD</div><h3>{result.event.city} — {result.event.label}</h3><p>{result.event.date}</p>
        <div className="hist-grid">{result.event.observations.map(o=><article key={o.label}><small>{o.label}</small><strong>{o.value} <span>{o.unit}</span></strong></article>)}</div>
        <p>{result.event.relevance}</p><a href={result.event.source_url} target="_blank" rel="noreferrer">{result.event.source} ↗</a>
      </div>
      <div className="hist-card"><div className="hist-kicker hist-synthetic">SYNTHETIC / 72-HOUR SCENARIO REPLAY</div><h3>Modeled appointment coverage</h3>
        {[{n:'Original plan',v:result.summary.baseline_coverage,c:'#fbbf24'},{n:'Improved plan',v:result.summary.improved_coverage,c:'#34d399'}].map(m=><div className="hist-bar-row" key={m.n}><div><span>{m.n}</span><b>{m.v.toFixed(2)}%</b></div><div className="hist-track"><div style={{width:`${m.v}%`,background:m.c}}/></div></div>)}
        <div className="hist-grid"><article><small>Modeled requested slots</small><strong>{result.summary.total_demand}</strong></article><article><small>Additional modeled covered slots</small><strong>{result.summary.additional_slots_covered}</strong></article></div>
        <p className="hist-muted">{result.limitation}</p>
      </div>
    </>}
  </section>
}
