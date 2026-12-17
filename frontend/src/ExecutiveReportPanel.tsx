import {useState} from 'react'
import './ExecutiveReportPanel.css'
export default function ExecutiveReportPanel({api}:{api:string}) {
  const [scenario,setScenario]=useState('cold_fog')
  const [budget,setBudget]=useState(200000)
  const [days,setDays]=useState(14)
  const [busy,setBusy]=useState(false)
  const [message,setMessage]=useState('')
  const [error,setError]=useState('')
  async function download(){
    setBusy(true);setError('');setMessage('')
    try {
      const r=await fetch(`${api}/api/executive-report?scenario=${encodeURIComponent(scenario)}&budget_inr=${budget}&prep_days=${days}`)
      if(!r.ok || !r.headers.get('content-type')?.includes('application/pdf'))throw Error('Report unavailable')
      const url=URL.createObjectURL(await r.blob())
      const a=document.createElement('a'); a.href=url;a.download=`BackupProof-${scenario}.pdf`;document.body.appendChild(a);a.click();a.remove();window.setTimeout(()=>URL.revokeObjectURL(url),30000)
      setMessage('PDF generated. Check your browser downloads.')
    }catch{setError('Could not generate PDF. Check the backend and retry.')}
    finally{setBusy(false)}
  }
  const valid=Number.isInteger(budget)&&budget>=0&&budget<=2000000&&Number.isInteger(days)&&days>=0&&days<=90
  return <section id="executive-report" className="er-panel">
    <div className="er-kicker">EXECUTIVE INTELLIGENCE / 14</div>
    <h2>Turn intelligence into an action brief.</h2>
    <p className="er-muted">Download a printable report of your synthetic winter scenario, budget and stress-test results.</p>
    <div className="er-grid"><label>Winter scenario<select disabled={busy} value={scenario} onChange={e=>setScenario(e.target.value)}><option value="cold_fog">Lucknow — Cold and fog</option><option value="air_pollution">Delhi — Air pollution</option><option value="mountain_winter">Shimla — Mountain winter</option><option value="festive">Mumbai — Festive season</option></select></label><label>Budget (INR)<input disabled={busy} type="number" min={0} max={2000000} step={1} value={budget} onChange={e=>setBudget(e.target.valueAsNumber)}/></label><label>Preparation days<input disabled={busy} type="number" min={0} max={90} step={1} value={days} onChange={e=>setDays(e.target.valueAsNumber)}/></label></div>
    <div className="er-preview"><div className="er-paper" aria-hidden="true"><span>BACKUPPROOF AI</span><b>Winter preparedness</b><i/><i/><div/><i/><i/></div><div><h3>Executive PDF report</h3><p>Coverage and budget comparison · recommended actions · four stress scenarios · documented historical context where available · assumptions and limitations.</p><button type="button" disabled={busy||!valid} onClick={()=>void download()}>{busy?'Generating report…':'Download executive PDF'}</button></div></div>
    {error&&<p role="alert" className="er-error">{error}</p>}{message&&<p role="status">{message}</p>}
    <p className="er-muted">Computed from the existing planning engines. No patient records, cloud calls or new LLM inference. Synthetic estimates are not clinical validation.</p>
  </section>
}
