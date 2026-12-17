import { useCallback, useEffect, useState } from 'react'
import {
  ShieldCheck, Snowflake, Hospital, HeartPulse,
  Users, Wallet, Network, Activity, Clock,
  BrainCircuit, RefreshCw, ArrowUpRight, FileText
} from 'lucide-react'
import './App.css'
import TwinPanel from './TwinPanel'
import IndependencePanel from './IndependencePanel'
import SimulationPanel from './SimulationPanel'
import MonteCarloPanel from './MonteCarloPanel'
import DecisionPanel from './DecisionPanel'
import OptimizerPanel from './OptimizerPanel'
import AgentPanel from './AgentPanel'
import WarRoomPanel from './WarRoomPanel'
import PatientImpactPanel from './PatientImpactPanel'
import PlanIngestionPanel from './PlanIngestionPanel'
import ArchivePanel from './ArchivePanel'
import HistoricalPanel from './HistoricalPanel'
import ExecutiveReportPanel from './ExecutiveReportPanel'
import WinterPanel from './WinterPanel'
import AdvancedPanel from './AdvancedPanel'
import LiveMonitorPanel from './LiveMonitorPanel'
import GeographyPanel from './GeographyPanel'
import RegionalNetworkPanel from './RegionalNetworkPanel'
import HistoricalArchivePanel from './HistoricalArchivePanel'
import ScientificEvaluationPanel from './ScientificEvaluationPanel'

const PUBLIC_DEMO = import.meta.env.VITE_PUBLIC_DEMO === 'true'
const HOSTED = import.meta.env.VITE_HOSTED_DEMO === 'true'
const API = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8080'

interface HospitalData {
  name: string
  city: string
  data_type: string
  total_beds: number
  icu_beds: number
  staff: number
  daily_opd_capacity: number
  simulation_hours: number
  budget_inr: number
}

const modules = [
  { name: 'Shared-Fate X-Ray', icon: Network, text: 'Visualize overlapping recovery commitments.' },
  { name: 'Independence Score', icon: ShieldCheck, text: 'Measure backup independence.' },
  { name: 'Winter Simulator', icon: Snowflake, text: 'Evaluate seasonal service continuity.' },
  { name: 'Budget Optimizer', icon: Wallet, text: 'Compare affordable improvements.' },
  { name: 'Strands Intelligence', icon: BrainCircuit, text: 'AI-powered computational tool orchestration.' },
  { name: 'Plan vs. Reality', icon: Activity, text: 'Compare declared and modeled preparedness.' }
]

function App() {
  const [hospital, setHospital] = useState<HospitalData | null>(null)
  const [online, setOnline] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [now,setNow]=useState(new Date())
  const [checked,setChecked]=useState<Date|null>(null)

  const refresh = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [health, facility] = await Promise.all([
        fetch(`${API}/api/health`),
        fetch(`${API}/api/hospital`)
      ])
      if (!health.ok || !facility.ok) throw new Error()
      const status = await health.json()
      setHospital(await facility.json())
      setOnline(status.status === 'healthy')
      setChecked(new Date())
    } catch {
      setOnline(false)
      setHospital(null)
      setError('Backend unavailable. Check the Python server on port 8080.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void refresh()
    const timer=window.setInterval(()=>void refresh(),60000)
    return ()=>window.clearInterval(timer)
  }, [refresh])
  useEffect(()=>{const timer=window.setInterval(()=>setNow(new Date()),1000);return ()=>window.clearInterval(timer)},[])

  const metrics = [
    { name: 'Hospital beds', value: hospital?.total_beds, icon: Hospital },
    { name: 'ICU capacity', value: hospital?.icu_beds, icon: HeartPulse },
    { name: 'Healthcare staff', value: hospital?.staff, icon: Users },
    { name: 'Daily OPD capacity', value: hospital?.daily_opd_capacity, icon: Activity },
    { name: 'Planning horizon', value: hospital ? `${hospital.simulation_hours}h` : undefined, icon: Clock },
    { name: 'Available budget', value: hospital ? `₹${hospital.budget_inr.toLocaleString('en-IN')}` : undefined, icon: Wallet }
  ]

  return (
    <div className="dashboard">
      <aside>
        <div className="brand">
          <div className="logo"><ShieldCheck size={30}/></div>
          <div><strong>BackupProof AI</strong><small>RESILIENCE INTELLIGENCE</small></div>
        </div>

        <div className="nav-heading">COMMAND CENTRE</div>
        <a href="#live-monitor"><Activity size={19}/> Autonomous monitoring</a>
        <a href="#predictive-alerts">Predictive alerts</a>
        <a href="#geo-intelligence"><Network size={19}/> Geographic intelligence</a>
        <a href="#regional-network"><Network size={19}/> Regional hospital network</a>
        <a href="#winter-demo">Start winter crisis demo</a>
        <a className="selected" href="#overview"><Hospital size={19}/> Overview</a>
        <a href="#assessment"><ShieldCheck size={19}/> Resilience assessment</a>
        <a href="#decision-intelligence"><Activity size={19}/> Decision intelligence</a>
        <a href="#budget-optimizer"><Wallet size={19}/> Budget optimizer</a>
        <a href="#strands-intelligence">Strands intelligence</a>
        <a href="#winter-war-room">Winter crisis war room</a>
        <a href="#patient-impact">Patient impact</a>
        <a href="#plan-ingestion">Plan ingestion</a>
        <a href="#assessment-archive">Assessment archive</a>
        <a href="#historical-archive-data">Historical datasets</a>
        <a href="#scientific-evaluation">Scientific evaluation</a>
        <a href="#historical-intelligence">Historical evidence</a>
        <a href="#executive-report">Executive report</a>
        <a href="#modules"><Network size={19}/> Intelligence modules</a>
        <a href={`${API}/docs`} target="_blank" rel="noreferrer"><FileText size={19}/> API documentation</a>

        <div className="nav-heading secondary">INTELLIGENCE INDEX</div>
        {modules.map(({name, icon: Icon}) => (
          <div className="nav-pending" key={name}><Icon size={17}/>{name}</div>
        ))}

        <div className="sidebar-bottom">
          <Snowflake size={24}/>
          <strong>Winter Resilience Edition</strong>
          <small>Amazon Winter Hacks 2026</small>
        </div>
      </aside>

      <main id="overview">
        <header>
          <div className="eyebrow">INFRASTRUCTURE / COMMAND CENTRE</div>
          <div className={`status ${online ? 'online' : 'offline'}`} aria-live="polite">
            <span className="status-dot"/>
            {loading ? 'Connecting' : online ? 'Backend online' : 'Backend offline'}
          </div>
        </header>

        <section className="hero">
          <div className="hero-content">
            <div className="eyebrow"><Snowflake size={15}/> WINTER RESILIENCE INTELLIGENCE</div>
            <h1>Prepared for<br/><em>the unexpected.</em></h1>
            <p>Because redundancy without independence is an illusion of safety.</p>
            <div className="facility">{hospital?.name ?? 'Facility unavailable'} · {hospital?.city ?? 'India'}{HOSTED?' · Hosted research workspace':''}</div>
          </div>
          <Snowflake className="hero-snow" size={210}/>
        </section>

        <section className="ops-status" aria-label="Operational status">
          <div><small>COMMAND CENTRE · IST</small><strong>{now.toLocaleTimeString('en-IN',{timeZone:'Asia/Kolkata',hour12:false})}</strong><span>{now.toLocaleDateString('en-IN',{timeZone:'Asia/Kolkata',day:'numeric',month:'short',year:'numeric'})}</span></div>
          <div><small>COMPUTE ENGINE</small><strong className={online?'ops-online':''}>{online?'Connected':'Unavailable'}</strong><span>{checked?'Last response '+checked.toLocaleTimeString('en-IN',{timeZone:'Asia/Kolkata',hour12:false}):'Checking connection'}</span></div>
          <div><small>ENVIRONMENTAL INTELLIGENCE</small><a href="#winter">Weather &amp; air quality ↗</a><span>Automatic refresh · every 5 min</span></div>
          <div><small>PLANNING WORKSPACE</small><strong>Scenario analysis</strong><span>Model-based capacity estimates</span></div>
        </section>
        <details className="ops-method"><summary>Data provenance &amp; methodology</summary><p>Environmental inputs are current model estimates and forecasts from Open-Meteo and CAMS when available. Facility capacities, dependencies and intervention costs are illustrative planning inputs, not live hospital records. Outputs are planning estimates, not clinical validation. {HOSTED?'Hosted workspace: live deterministic analysis, sample PDF and session-only archive. Live Strands inference is available in the local edition.':PUBLIC_DEMO?'Public workspace: sample PDF and session-only archive; live guided AI review is rate limited.':'Local workspace: use non-identifiable inputs only.'}</p></details>
        {error && <div className="error" role="alert">{error}</div>}

        <LiveMonitorPanel api={API}/>
        <GeographyPanel api={API}/>
        <RegionalNetworkPanel api={API}/>
        <AdvancedPanel api={API}/>
        <WinterPanel api={API}/>
<div className="section-heading">
          <div><h2>Facility overview</h2><p>Synthetic hospital planning model</p></div>
          <button onClick={() => void refresh()} disabled={loading}>
            <RefreshCw size={16}/>{loading ? 'Loading…' : 'Refresh data'}
          </button>
        </div>

        <section className="metrics">
          {metrics.map(({name, value, icon: Icon}) => (
            <article className="metric" key={name}>
              <div className="metric-icon"><Icon size={22}/></div>
              <span>{name}</span>
              <strong>{value ?? '—'}</strong>
            </article>
          ))}
        </section>

        <div className="section-heading" id="assessment">
          <div><h2>Resilience assessment</h2><p>Core computational intelligence</p></div>
        </div>

        <TwinPanel api={API}/>
<IndependencePanel api={API}/>
<SimulationPanel api={API}/>
<MonteCarloPanel api={API}/>
        <DecisionPanel api={API}/>
<OptimizerPanel api={API}/>
<AgentPanel api={API}/>
<WarRoomPanel api={API}/>
<PatientImpactPanel api={API}/>
<PlanIngestionPanel api={API}/>
<ArchivePanel api={API}/>
<HistoricalArchivePanel api={API}/>
<ScientificEvaluationPanel api={API}/>
<HistoricalPanel api={API}/>
<ExecutiveReportPanel api={API}/>

        <div className="section-heading" id="modules">
          <div><h2>Intelligence modules</h2><p>Designed for winter healthcare preparedness</p></div>
        </div>

        <section className="modules">
          {modules.map(({name, text, icon: Icon}) => (
            <article className="module" key={name}>
              <div className="module-top"><Icon size={27}/><ArrowUpRight size={17}/></div>
              <h3>{name}</h3>
              <p>{text}</p>
              <span className="pending">{['Shared-Fate X-Ray', 'Independence Score', 'Winter Simulator', 'Plan vs. Reality', 'Budget Optimizer', 'Strands Intelligence'].includes(name) ? 'Available' : 'Integration pending'}</span>
            </article>
          ))}
        </section>

        <footer>BackupProof AI · Research prototype · Synthetic data · Not a hospital safety certification.</footer>
      </main>
    </div>
  )
}

export default App
