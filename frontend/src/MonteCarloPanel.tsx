import { useEffect, useState } from 'react'
import {
  Activity, Play, Info, TrendingUp
} from 'lucide-react'
import './MonteCarloPanel.css'

interface Statistics {
  mean: number
  median: number
  p5: number
  p95: number
}

interface Bin {
  start: number
  end: number
  count: number
}

interface MonteCarloData {
  trials: number
  seed: number
  city: string
  label: string
  baseline: Statistics
  improved: Statistics
  additional_slots: Statistics
  baseline_histogram: Bin[]
  improved_histogram: Bin[]
  improved_outperformance_percent: number
  coverage_target: number
  baseline_target_met_percent: number
  improved_target_met_percent: number
  limitation: string
}

function Interval({ title, data, color }: {
  title: string
  data: Statistics
  color: string
}) {
  return (
    <div className="mc-interval">
      <div className="mc-row">
        <span>{title}</span>
        <strong style={{ color }}>
          {data.p5.toFixed(1)}–{data.p95.toFixed(1)}%
        </strong>
      </div>
      <div className="mc-track">
        <div className="mc-range" style={{
          left: `${data.p5}%`,
          width: `${data.p95 - data.p5}%`,
          background: color
        }}/>
        <div className="mc-median" style={{
          left: `${data.median}%`,
          background: color
        }}/>
      </div>
      <small>Median: {data.median.toFixed(1)}%</small>
    </div>
  )
}

export default function MonteCarloPanel({ api }: {
  api: string
}) {
  const [scenario, setScenario] = useState('cold_fog')
  const [trials, setTrials] = useState(2000)
  const [seed, setSeed] = useState(42)
  const [request, setRequest] = useState({
    scenario: 'cold_fog',
    trials: 2000,
    seed: 42
  })

  const [data, setData] = useState<MonteCarloData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    async function run() {
      setLoading(true)
      setError('')
      setData(null)

      try {
        const url = `${api}/api/monte-carlo?scenario=${request.scenario}&trials=${request.trials}&seed=${request.seed}`

        const response = await fetch(url, {
          signal: controller.signal
        })

        if (!response.ok) throw new Error()

        const result: MonteCarloData = await response.json()

        if (!controller.signal.aborted) setData(result)
      } catch {
        if (!controller.signal.aborted) {
          setError('Simulation failed. Check the backend and retry.')
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    void run()
    return () => controller.abort()
  }, [api, request])

  const maximum = Math.max(
    1,
    ...(data?.baseline_histogram ?? []).map(b => b.count),
    ...(data?.improved_histogram ?? []).map(b => b.count)
  )

  return (
    <section className="mc-panel" id="monte-carlo">
      <div className="mc-kicker">
        <Activity size={17}/>
        PROBABILISTIC INTELLIGENCE / 05
      </div>

      <h2>Resilience under uncertainty</h2>
      <p className="mc-subtitle">
        Compare plans across thousands of simulated winter conditions.
      </p>

      <div className="mc-controls">
        <label>
          Winter scenario
          <select value={scenario}
            onChange={e => setScenario(e.target.value)}>
            <option value="cold_fog">Lucknow — Cold and fog</option>
            <option value="air_pollution">Delhi — Air pollution</option>
            <option value="mountain_winter">Shimla — Mountain winter</option>
            <option value="festive">Mumbai — Festive season</option>
          </select>
        </label>

        <label>
          Simulation trials
          <select value={trials}
            onChange={e => setTrials(Number(e.target.value))}>
            {[500, 1000, 2000, 5000, 10000].map(n =>
              <option key={n} value={n}>
                {n.toLocaleString()}
              </option>
            )}
          </select>
        </label>

        <label>
          Random seed
          <input type="number" min="0" max="2147483647"
            step="1" value={seed}
            onChange={e => setSeed(Number(e.target.value))}/>
        </label>

        <button disabled={
          loading || !Number.isInteger(seed) ||
          seed < 0 || seed > 2147483647
        } onClick={() => setRequest({
          scenario, trials, seed
        })}>
          <Play size={17}/>
          {loading ? 'Simulating...' : 'Run simulation'}
        </button>
      </div>

      {error && <div className="error" role="alert">{error}</div>}

      {loading && (
        <div className="mc-loading" aria-live="polite">
          Evaluating winter scenarios...
        </div>
      )}

      {data && (
        <>
          <p className="mc-note">
            {data.city} · {data.label} · Seed {data.seed}
          </p>

          <div className="mc-metrics">
            {[
              { name: 'Completed trials', value: data.trials.toLocaleString(), color: '#67e8f9' },
              { name: 'Uncertainty interval', value: '90%', color: '#e2e8f0' },
              { name: 'Original median', value: `${data.baseline.median}%`, color: '#fbbf24' },
              { name: 'Improved median', value: `${data.improved.median}%`, color: '#34d399' }
            ].map(m => (
              <article key={m.name}>
                <small>{m.name}</small>
                <strong style={{ color: m.color }}>
                  {m.value}
                </strong>
              </article>
            ))}
          </div>

          <div className="mc-chart">
            <h3>Service coverage distribution</h3>

            <svg viewBox="0 0 760 280" role="img"
              aria-label="Histogram of simulated service coverage">
              {[0, .25, .5, .75, 1].map(f => (
                <g key={f}>
                  <line x1="55" x2="735"
                    y1={245 - f * 215}
                    y2={245 - f * 215}
                    stroke="#26364d"
                    strokeDasharray="4 5"/>
                  <text x="45" y={249 - f * 215}
                    textAnchor="end"
                    fontSize="11" fill="#94a3b8">
                    {Math.round(maximum * f)}
                  </text>
                </g>
              ))}

              {[
                { bins: data.baseline_histogram, color: '#fbbf24' },
                { bins: data.improved_histogram, color: '#34d399' }
              ].map(series =>
                series.bins.map(bin => {
                  const height = bin.count / maximum * 215
                  return (
                    <rect
                      key={`${series.color}-${bin.start}`}
                      x={55 + bin.start * 6.8}
                      y={245 - height}
                      width={(bin.end - bin.start) * 6.8 - 2}
                      height={height}
                      rx="3"
                      fill={series.color}
                      fillOpacity=".65">
                      <title>
                        {bin.start}–{bin.end}%: {bin.count} trials
                      </title>
                    </rect>
                  )
                })
              )}

              {[0, 25, 50, 75, 100].map(n => (
                <text key={n} x={55 + n * 6.8}
                  y="267" fill="#94a3b8"
                  fontSize="12" textAnchor="middle">
                  {n}%
                </text>
              ))}
            </svg>

            <div className="mc-legend">
              <span style={{color:'#fbbf24'}}>● Original plan</span>
              <span style={{color:'#34d399'}}>● Improved plan</span>
            </div>
          </div>

          <div className="mc-chart">
            <h3>90% simulated outcome intervals</h3>
            <Interval title="Original plan"
              data={data.baseline} color="#fbbf24"/>
            <Interval title="Improved plan"
              data={data.improved} color="#34d399"/>
          </div>

          <div className="mc-chart">
            <h3>
              Frequency of achieving {data.coverage_target}% coverage
            </h3>

            {[
              { name: 'Original plan', value: data.baseline_target_met_percent, color: '#fbbf24' },
              { name: 'Improved plan', value: data.improved_target_met_percent, color: '#34d399' }
            ].map(m => (
              <div className="mc-interval" key={m.name}>
                <div className="mc-row">
                  <span>{m.name}</span>
                  <strong>{m.value}% of trials</strong>
                </div>

                <div className="mc-track">
                  <div className="mc-range" style={{
                    left: 0,
                    width: `${m.value}%`,
                    background: m.color
                  }}/>
                </div>
              </div>
            ))}
          </div>

          <div className="mc-impact">
            <TrendingUp size={32}/>
            <div>
              <small>Improved plan outperformed original in</small>
              <strong>
                {data.improved_outperformance_percent}% of trials
              </strong>
              <p>
                Median additional appointment coverage:
                {' '}{data.additional_slots.median} slots
              </p>
            </div>
          </div>

          <details className="mc-method">
            <summary><Info size={16}/> Scientific methodology</summary>
            <p>
              Both plans are evaluated using identical randomized
              seasonal conditions, with shared and provider-specific
              availability variations.
            </p>
            <p>
              The outcome interval spans the 5th to 95th percentiles.
              Random seeds make the simulation reproducible.
            </p>
            <p>{data.limitation}</p>
          </details>
        </>
      )}
    </section>
  )
}
