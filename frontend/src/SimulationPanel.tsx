import { useEffect, useState } from 'react'
import {
  Clock, Play, Pause, RotateCcw,
  Snowflake, TrendingUp, Activity
} from 'lucide-react'
import './SimulationPanel.css'

interface TimelineRow {
  hour: number
  cumulative_demand: number
  cumulative_baseline: number
  cumulative_improved: number
}

interface SimulationData {
  label: string
  city: string
  duration_hours: number
  timeline: TimelineRow[]
  summary: {
    total_demand: number
    baseline_covered: number
    improved_covered: number
    baseline_coverage: number
    improved_coverage: number
    additional_slots_covered: number
  }
  limitation: string
}

const scenarios = [
  { id: 'cold_fog', label: 'Lucknow — Cold and fog' },
  { id: 'air_pollution', label: 'Delhi — Air pollution' },
  { id: 'mountain_winter', label: 'Shimla — Mountain winter' },
  { id: 'festive', label: 'Mumbai — Festive season' }
]

export default function SimulationPanel({ api }: {
  api: string
}) {
  const [scenario, setScenario] = useState('cold_fog')
  const [data, setData] = useState<SimulationData | null>(null)
  const [hour, setHour] = useState(72)
  const [playing, setPlaying] = useState(false)
  const [error, setError] = useState('')
  const [retry, setRetry] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    async function load() {
      try {
        const response = await fetch(
          `${api}/api/simulation?scenario=${scenario}`,
          { signal: controller.signal }
        )
        if (!response.ok) throw new Error()
        const result: SimulationData = await response.json()
        if (result.timeline.length !== 72) throw new Error()
        setData(result)
      } catch {
        if (!controller.signal.aborted) {
          setError('Simulation unavailable. Check the backend.')
        }
      }
    }

    void load()
    return () => controller.abort()
  }, [api, scenario, retry])

  useEffect(() => {
    if (!playing || !data || hour >= 72) return
    const timer = window.setTimeout(() => {
      setHour(h => Math.min(h + 1, 72))
    }, 140)
    return () => window.clearTimeout(timer)
  }, [playing, hour, data])

  const isPlaying = playing && hour < 72

  function changeScenario(value: string) {
    setPlaying(false)
    setHour(72)
    setData(null)
    setError('')
    setScenario(value)
  }

  const row = hour > 0 ? data?.timeline[hour - 1] : null

  const demand = row?.cumulative_demand ?? 0
  const baseline = row?.cumulative_baseline ?? 0
  const improved = row?.cumulative_improved ?? 0
  const additional = improved - baseline

  const maxY = Math.max(1, data?.summary.total_demand ?? 1)
  const chartX = (h: number) => 55 + h / 72 * 680
  const chartY = (n: number) => 245 - n / maxY * 220

  function pathFor(key: Exclude<keyof TimelineRow, 'hour'>) {
    return 'M55 245 ' + (data?.timeline ?? [])
      .slice(0, hour)
      .map((r, i) =>
        `L${chartX(i + 1)} ${chartY(r[key])}`
      ).join(' ')
  }

  return (
    <section className="sim-panel" id="simulation">
      <div className="sim-header">
        <div>
          <div className="sim-kicker">
            <Clock size={16}/> SIMULATION INTELLIGENCE / 04
          </div>
          <h2>72-Hour Winter Simulator</h2>
          <p>Compare seasonal service coverage over time.</p>
        </div>

        <select aria-label="Winter scenario"
          value={scenario}
          onChange={e => changeScenario(e.target.value)}>
          {scenarios.map(s => (
            <option key={s.id} value={s.id}>{s.label}</option>
          ))}
        </select>
      </div>

      {error ? (
        <div className="error" role="alert">
          <p>{error}</p>
          <button onClick={() => {
            setError('')
            setRetry(n => n + 1)
          }}>Retry simulation</button>
        </div>
      ) : !data ? (
        <p className="sim-note">Loading simulation...</p>
      ) : (
        <>
          <div className="sim-clock">
            <div>
              <small>ELAPSED SIMULATION TIME</small>
              <strong>T + {hour}h</strong>
              <span>{data.city} · {data.label}</span>
            </div>
            <Snowflake size={70}/>
          </div>

          <div className="sim-controls">
            <button onClick={() => {
              if (isPlaying) {
                setPlaying(false)
              } else {
                if (hour >= 72) setHour(0)
                setPlaying(true)
              }
            }}>
              {isPlaying ? <Pause size={17}/> : <Play size={17}/>}
              {isPlaying ? 'Pause' : 'Play simulation'}
            </button>

            <button onClick={() => {
              setPlaying(false)
              setHour(0)
            }}>
              <RotateCcw size={17}/> Reset
            </button>
          </div>

          <input className="sim-slider"
            aria-label="Elapsed simulation hours"
            type="range" min="0" max="72" step="1"
            value={hour}
            onChange={e => {
              setPlaying(false)
              setHour(Number(e.target.value))
            }}/>

          <div className="sim-ticks">
            <span>0h</span><span>24h</span>
            <span>48h</span><span>72h</span>
          </div>

          <div className="sim-metrics">
            {[
              { name: 'Requested slots', value: demand, color: '#e2e8f0' },
              { name: 'Original plan', value: baseline, color: '#fbbf24' },
              { name: 'Improved plan', value: improved, color: '#34d399' },
              { name: 'Additional slots covered', value: additional, color: '#67e8f9' }
            ].map(m => (
              <article key={m.name}>
                <small>{m.name}</small>
                <strong style={{ color: m.color }}>
                  {m.value.toFixed(1)}
                </strong>
              </article>
            ))}
          </div>

          <div className="sim-chart">
            <h3><Activity size={18}/> Cumulative service coverage</h3>

            <svg viewBox="0 0 760 280" role="img"
              aria-label="Cumulative appointment demand and coverage over 72 hours">
              {[0, 0.25, 0.5, 0.75, 1].map(f => (
                <g key={f}>
                  <line x1="55" x2="735"
                    y1={chartY(maxY * f)}
                    y2={chartY(maxY * f)}
                    stroke="#26364d" strokeDasharray="4 5"/>
                  <text x="45" y={chartY(maxY * f) + 4}
                    fill="#94a3b8" fontSize="11" textAnchor="end">
                    {Math.round(maxY * f)}
                  </text>
                </g>
              ))}

              {[
                { key: 'cumulative_demand' as const, color: '#94a3b8' },
                { key: 'cumulative_baseline' as const, color: '#fbbf24' },
                { key: 'cumulative_improved' as const, color: '#34d399' }
              ].map(s => (
                <path key={s.key} d={pathFor(s.key)}
                  stroke={s.color} strokeWidth="3"
                  fill="none" strokeLinejoin="round"/>
              ))}

              <line x1={chartX(hour)} x2={chartX(hour)}
                y1="20" y2="245"
                stroke="#67e8f9" strokeDasharray="4 4"/>

              {[0, 24, 48, 72].map(h => (
                <text key={h} x={chartX(h)} y="267"
                  textAnchor="middle" fontSize="12" fill="#94a3b8">
                  {h}h
                </text>
              ))}
            </svg>

            <div className="sim-legend">
              <span style={{color:'#94a3b8'}}>● Demand</span>
              <span style={{color:'#fbbf24'}}>● Original plan</span>
              <span style={{color:'#34d399'}}>● Improved plan</span>
            </div>
          </div>

          <div className="sim-comparison">
            <h3>Coverage comparison at T + {hour}h</h3>
            {[
              { name: 'Original plan', value: baseline, color: '#fbbf24' },
              { name: 'Improved plan', value: improved, color: '#34d399' }
            ].map(m => {
              const percent = demand > 0
                ? m.value / demand * 100 : 0

              return (
                <div className="sim-bar-row" key={m.name}>
                  <div>
                    <span>{m.name}</span>
                    <strong>{demand > 0
                      ? `${percent.toFixed(1)}%`
                      : 'No demand yet'}</strong>
                  </div>
                  <div className="sim-bar">
                    <div style={{
                      width: `${percent}%`,
                      background: m.color
                    }}/>
                  </div>
                </div>
              )
            })}
          </div>

          <div className="sim-impact">
            <TrendingUp size={32}/>
            <div>
              <small>Full 72-hour modeled improvement</small>
              <strong>+{data.summary.additional_slots_covered} appointment slots</strong>
            </div>
          </div>

          <p className="sim-note">{data.limitation}</p>
        </>
      )}
    </section>
  )
}
