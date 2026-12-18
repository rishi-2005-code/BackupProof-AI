import { useCallback, useEffect, useLayoutEffect, useState } from 'react'
import {
  ShieldCheck, Snowflake, Hospital, HeartPulse,
  Users, Wallet, Activity, Clock,
  BrainCircuit, RefreshCw, ArrowUpRight, FileText, LayoutDashboard, Map, FlaskConical, ChevronRight, Menu, X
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
import WinterImpactPanel from './WinterImpactPanel'
import AdvancedPanel from './AdvancedPanel'
import LiveMonitorPanel from './LiveMonitorPanel'
import GeographyPanel from './GeographyPanel'
import RegionalNetworkPanel from './RegionalNetworkPanel'
import HistoricalArchivePanel from './HistoricalArchivePanel'
import ScientificEvaluationPanel from './ScientificEvaluationPanel'
import ScienceCentre from './ScienceCentre'
import AssurancePanel from './AssurancePanel'
import JudgeDemoPanel from './JudgeDemoPanel'
import PerspectivePanel from './PerspectivePanel'
import HospitalOperations from './HospitalOperations'
import {CommandCentre} from './PremiumExperience'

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

const groups = [
 {title:'Overview',icon:LayoutDashboard,items:[{id:'overview',label:'Overview',description:'Command centre and quick access'},{id:'judge-demo',label:'Judge demo',description:'Focused three-minute innovation walkthrough'},{id:'perspectives',label:'User & admin perspectives',description:'One continuity scenario, two stakeholder experiences'},{id:'modules',label:'Module directory',description:'Browse all intelligence tools'}]},
 {title:'Monitoring',icon:Activity,items:[{id:'live-monitor',label:'Live monitor',description:'72-hour resilience outlook'},{id:'predictive-alerts',label:'Predictive alerts',description:'Risk windows and alert history'},{id:'winter',label:'Weather & air quality',description:'Environmental intelligence'},{id:'winter-impact',label:'Winter impact intelligence',description:'Observed seasonal demand, respiratory validation and compound stress'}]},
 {title:'Regional intelligence',icon:Map,items:[{id:'geo-intelligence',label:'Geography',description:'Facility locations and road corridors'},{id:'regional-network',label:'Hospital network',description:'Regional capacity and shared resources'}]},
 {title:'Resilience planning',icon:ShieldCheck,items:[{id:'winter-demo',label:'Guided crisis demo',description:'Seven-stage winter scenario'},{id:'hospital-operations',label:'Hospital operations twin',description:'Discrete events, resource depletion and scheduled interventions'},{id:'shared-fate',label:'Shared-Fate X-Ray',description:'Dependency graph'},{id:'independence',label:'Independence score',description:'Measure backup independence'},{id:'simulation',label:'Simulator',description:'Service continuity scenarios'},{id:'monte-carlo',label:'Monte Carlo',description:'Uncertainty analysis'},{id:'decision-intelligence',label:'Decision intelligence',description:'Sensitivity and plan versus reality'},{id:'budget-optimizer',label:'Budget optimizer',description:'Affordable interventions'}]},
 {title:'AI & operations',icon:BrainCircuit,items:[{id:'strands-intelligence',label:'Strands intelligence',description:'Local live AI and guided review'},{id:'winter-war-room',label:'Crisis war room',description:'Red and blue team stress tests'},{id:'patient-impact',label:'Patient impact',description:'Modeled appointment outcomes'},{id:'plan-ingestion',label:'Plan ingestion',description:'Review contingency plan evidence'}]},
 {title:'Evidence & reports',icon:FlaskConical,items:[{id:'historical-archive-data',label:'Historical datasets',description:'Environmental archive and provenance'},{id:'scientific-evaluation',label:'Scientific evaluation',description:'Held-out scenario robustness'},{id:'science-centre',label:'Scientific Evidence Centre',description:'Data, forecasting, uncertainty and reliability audit'},{id:'historical-intelligence',label:'Historical evidence',description:'Documented winter disruptions'},{id:'assessment-archive',label:'Assessment archive',description:'Review saved assessments'},{id:'executive-report',label:'Executive report',description:'Export planning summaries'},{id:'assurance-validation',label:'Validation & equity',description:'Outcome evidence, fairness and reviewer feedback'}]}
]
const aliases:Record<string,string>={assessment:'shared-fate',sensitivity:'decision-intelligence','plan-reality':'decision-intelligence','specialist-review':'winter-demo'}
function readRoute(){
 const raw=window.location.hash.slice(1)
 const id=aliases[raw]??raw
 return groups.some(g=>g.items.some(t=>t.id===id))?id:'overview'
}

function App() {
  const [route,setRoute]=useState(readRoute)
  const [menuOpen,setMenuOpen]=useState(false)
  const group=groups.find(g=>g.items.some(t=>t.id===route))??groups[0]
  const page=group.items.find(t=>t.id===route)??group.items[0]
  useEffect(()=>{const sync=()=>{setRoute(readRoute());setMenuOpen(false)};window.addEventListener('hashchange',sync);return ()=>window.removeEventListener('hashchange',sync)},[])
  useLayoutEffect(()=>{window.scrollTo({top:0,left:0,behavior:'instant'});document.title=page.label+' | Himweft'},[route,page.label])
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
      setError(HOSTED?'Hosted backend unavailable. Try again shortly.':'Backend unavailable. Check the Python server on port 8080.')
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
    <div className="dashboard routed-dashboard">
      <aside className="workspace-sidebar">
        <div className="brand">
          <a className="brand-link" href="#overview" aria-label="Himweft home"><div className="logo"><ShieldCheck size={28}/></div><div><strong>Himweft</strong><small>Winter hospital resilience</small></div></a>
          <button className="mobile-menu" aria-label="Toggle navigation" aria-expanded={menuOpen} onClick={()=>setMenuOpen(v=>!v)}>{menuOpen?<X size={20}/>:<Menu size={20}/>}</button>
        </div>
        <nav className={'workspace-nav '+(menuOpen?'expanded':'')} aria-label="Main navigation">
          <div className="nav-heading">Workspace</div>
          {groups.map(g=><a key={g.title} href={'#'+g.items[0].id} className={'group-link '+(g.title===group.title?'selected':'')} aria-current={g.title===group.title?'true':undefined}><g.icon size={19}/><span>{g.title}</span><ChevronRight className="nav-chevron" size={15}/></a>)}
          <div className="nav-heading secondary">Resources</div>
          <a href={`${API}/docs`} target="_blank" rel="noreferrer"><FileText size={19}/> API documentation <ArrowUpRight size={13}/></a>
        </nav>
        <div className="sidebar-bottom"><Snowflake size={24}/><strong>Winter Resilience Edition</strong><small>Amazon Winter Hacks 2026</small></div>
      </aside>
      <main className="workspace-main">
        <header className="workspace-header">
          <div className="eyebrow">Workspace <ChevronRight size={12}/> {group.title}</div>
          <div className={`status ${online ? 'online' : 'offline'}`} aria-live="polite"><span className="status-dot"/>{loading?'Connecting':online?'Backend online':'Backend offline'}</div>
        </header>
        <div className="workspace-title"><div><h1>{page.label}</h1><p>{page.description}</p></div></div>
        <nav className="workspace-tabs" aria-label={group.title+' pages'}>
          {group.items.map(t=><a key={t.id} href={'#'+t.id} className={route===t.id?'active':''} aria-current={route===t.id?'page':undefined}>{t.label}</a>)}
        </nav>
        <div className="workspace-content" data-page={route} key={route}>
        {route==='overview'&&<>
        <section className="hero">
          <div className="hero-content">
            <div className="eyebrow"><Snowflake size={15}/> Winter resilience intelligence</div>
            <h1>Prepared for<br/><em>the unexpected.</em></h1>
            <p className="hero-slogan">Redundancy without independence is an illusion of safety.</p>
            <div className="facility">{hospital?.name ?? 'Facility unavailable'} · {hospital?.city ?? 'India'}{HOSTED?' · Hosted research workspace':''}</div>
          </div>
          <Snowflake className="hero-snow" size={210}/>
        </section>

        <section className="quick-links" aria-label="Stakeholder perspectives"><a className="quick-link" href="#perspectives"><Users size={22}/><div><strong>User &amp; admin perspectives</strong><small>See patient impact and administrator decisions in the same modeled scenario</small></div><ArrowUpRight size={16}/></a></section>
        <CommandCentre api={API}/>
        <section className="ops-status" aria-label="Operational status">
          <div><small>COMMAND CENTRE · IST</small><strong>{now.toLocaleTimeString('en-IN',{timeZone:'Asia/Kolkata',hour12:false})}</strong><span>{now.toLocaleDateString('en-IN',{timeZone:'Asia/Kolkata',day:'numeric',month:'short',year:'numeric'})}</span></div>
          <div><small>Compute engine</small><strong className={online?'ops-online':''}>{online?'Connected':'Unavailable'}</strong><span>{checked?'Last response '+checked.toLocaleTimeString('en-IN',{timeZone:'Asia/Kolkata',hour12:false}):'Checking connection'}</span></div>
          <div><small>ENVIRONMENTAL INTELLIGENCE</small><a href="#winter">Weather &amp; air quality ↗</a><span>Open weather intelligence</span></div>
          <div><small>Planning workspace</small><strong>Scenario analysis</strong><span>Model-based capacity estimates</span></div>
        </section>
        <details className="ops-method"><summary>Data provenance &amp; methodology</summary><p>Environmental inputs are current model estimates and forecasts from Open-Meteo and CAMS when available. Facility capacities, dependencies and intervention costs are illustrative planning inputs, not live hospital records. Outputs are planning estimates, not clinical validation. {HOSTED?'Hosted workspace: live deterministic analysis, sample PDF and session-only archive. Live Strands inference is available in the local edition.':PUBLIC_DEMO?'Public workspace: sample PDF and session-only archive; live guided AI review is rate limited.':'Local workspace: use non-identifiable inputs only.'}</p></details>
        {error && <div className="error" role="alert">{error}</div>}


          <div className="section-heading"><div><h2>Quick access</h2><p>Open a dedicated workspace</p></div></div>
          <section className="quick-links">{groups.slice(1).map(g=><a className="quick-link" key={g.title} href={'#'+g.items[0].id}><g.icon size={22}/><div><strong>{g.title}</strong><small>{g.items.length} tools</small></div><ArrowUpRight size={16}/></a>)}</section>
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


        </>}
        {route!=='overview'&&error&&<div className="error" role="alert">{error}</div>}
        {route==='modules'&&<section className="module-directory">{groups.slice(1).map(g=><div key={g.title}><h2>{g.title}</h2><div className="modules">{g.items.map(t=><a href={'#'+t.id} className="module" key={t.id}><div className="module-top"><g.icon size={23}/><ArrowUpRight size={15}/></div><h3>{t.label}</h3><p>{t.description}</p></a>)}</div></div>)}</section>}
        {route==='live-monitor'&&<LiveMonitorPanel api={API}/>}
        {route==='predictive-alerts'&&<LiveMonitorPanel api={API} alertsOnly/>}
        {route==='winter'&&<WinterPanel api={API}/>}
        {route==='winter-impact'&&<WinterImpactPanel api={API}/>}
        {route==='geo-intelligence'&&<GeographyPanel api={API}/>}
        {route==='regional-network'&&<RegionalNetworkPanel api={API}/>}
        {route==='winter-demo'&&<AdvancedPanel api={API}/>}
        {route==='hospital-operations'&&<HospitalOperations api={API}/>}
        {route==='shared-fate'&&<TwinPanel api={API}/>}
        {route==='independence'&&<IndependencePanel api={API}/>}
        {route==='simulation'&&<SimulationPanel api={API}/>}
        {route==='monte-carlo'&&<MonteCarloPanel api={API}/>}
        {route==='decision-intelligence'&&<DecisionPanel api={API}/>}
        {route==='budget-optimizer'&&<OptimizerPanel api={API}/>}
        {route==='strands-intelligence'&&<AgentPanel api={API}/>}
        {route==='winter-war-room'&&<WarRoomPanel api={API}/>}
        {route==='patient-impact'&&<PatientImpactPanel api={API}/>}
        {route==='plan-ingestion'&&<PlanIngestionPanel api={API}/>}
        {route==='assessment-archive'&&<ArchivePanel api={API}/>}
        {route==='historical-archive-data'&&<HistoricalArchivePanel api={API}/>}
        {route==='scientific-evaluation'&&<ScientificEvaluationPanel api={API}/>}
        {route==='science-centre'&&<ScienceCentre api={API}/>}
        {route==='historical-intelligence'&&<HistoricalPanel api={API}/>}
        {route==='executive-report'&&<ExecutiveReportPanel api={API}/>}
        {route==='assurance-validation'&&<AssurancePanel api={API}/>}
        {route==='judge-demo'&&<JudgeDemoPanel api={API}/>}
        {route==='perspectives'&&<PerspectivePanel api={API}/>}
        </div>
        <footer>Himweft · Research prototype · Observed evidence and modeled scenarios · Not a hospital safety certification.</footer>
      </main>
    </div>
  )
}
export default App
