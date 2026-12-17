import { useEffect, useState } from 'react'
import {
  ShieldCheck, TrendingUp, Info, RefreshCw
} from 'lucide-react'
import './IndependencePanel.css'

interface Assessment {
  declared_arrangements: number
  distinct_providers: number
  effective_providers: number
  concentration_index: number
  independence_score: number
  provider_shares: Record<string, number>
  methodology: string
  limitation: string
}

interface IndependenceData {
  baseline: Assessment
  improved: Assessment
  score_improvement: number
}

function Gauge({ score, improved }: {
  score: number
  improved: boolean
}) {
  const [display, setDisplay] = useState(0)
  const color = improved ? '#34d399' : '#fbbf24'

  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setDisplay(score)
      return
    }

    const start = performance.now()
    let frame = 0

    function animate(now: number) {
      const progress = Math.min((now - start) / 900, 1)
      const eased = 1 - Math.pow(1 - progress, 3)

      setDisplay(score * eased)

      if (progress < 1) {
        frame = requestAnimationFrame(animate)
      }
    }

    frame = requestAnimationFrame(animate)

    return () => cancelAnimationFrame(frame)
  }, [score])

  return (
    <svg viewBox="0 0 180 180" className="ind-gauge"
      role="img" aria-label={`Independence Score ${score} out of 100`}>
      <circle cx="90" cy="90" r="73"
        fill="none" stroke="#26364d" strokeWidth="12"/>

      <circle cx="90" cy="90" r="73"
        fill="none"
        stroke={color}
        strokeWidth="12"
        pathLength="100"
        strokeDasharray={`${display} 100`}
        strokeLinecap="round"
        transform="rotate(-90 90 90)"/>

      <text x="90" y="94"
        fill={color}
        textAnchor="middle"
        fontSize="43"
        fontWeight="700">
        {Math.round(display)}
      </text>

      <text x="90" y="115"
        fill="#94a3b8"
        textAnchor="middle"
        fontSize="10">
        OUT OF 100
      </text>
    </svg>
  )
}

function ScoreCard({ title, data, improved }: {
  title: string
  data: Assessment
  improved: boolean
}) {
  const colors = ['#38bdf8', '#818cf8', '#34d399']

  return (
    <article className="ind-card">
      <h3>{title}</h3>

      <Gauge score={data.independence_score}
        improved={improved}/>

      <div className="ind-effective">
        <strong>{data.effective_providers.toFixed(1)}</strong>
        <span>Effective providers</span>
      </div>

      <div className="ind-stats">
        <div>
          <small>Arrangements</small>
          <strong>{data.declared_arrangements}</strong>
        </div>
        <div>
          <small>Distinct providers</small>
          <strong>{data.distinct_providers}</strong>
        </div>
        <div>
          <small>Concentration</small>
          <strong>{data.concentration_index}</strong>
        </div>
      </div>

      <p className="ind-label">Provider commitment distribution</p>

      <div className="ind-distribution">
        {Object.entries(data.provider_shares).map(
          ([provider, share], i) => (
            <div key={provider}
              style={{
                width: `${share}%`,
                background: colors[i % colors.length]
              }}
              title={`${provider}: ${share}%`}/>
          )
        )}
      </div>

      <div className="ind-legend">
        {Object.entries(data.provider_shares).map(
          ([provider, share], i) => (
            <span key={provider}>
              <i style={{ background: colors[i % colors.length] }}/>
              {provider.replaceAll('_', ' ')}: {share}%
            </span>
          )
        )}
      </div>
    </article>
  )
}

export default function IndependencePanel({ api }: {
  api: string
}) {
  const [data, setData] =
    useState<IndependenceData | null>(null)
  const [error, setError] = useState('')
  const [retry, setRetry] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    async function load() {
      try {
        const response = await fetch(
          `${api}/api/independence`,
          { signal: controller.signal }
        )

        if (!response.ok) {
          throw new Error('Assessment unavailable')
        }

        setData(await response.json())
      } catch {
        if (!controller.signal.aborted) {
          setError('Unable to retrieve Independence Score.')
        }
      }
    }

    void load()

    return () => controller.abort()
  }, [api, retry])

  return (
    <section className="ind-panel" id="independence">
      <div className="ind-kicker">
        <ShieldCheck size={17}/>
        SIGNATURE INTELLIGENCE / 02
      </div>

      <h2>Independence Score</h2>
      <p className="ind-subtitle">
        Measure provider diversity, not just redundancy.
      </p>

      {error ? (
        <div role="alert" className="error">
          <p>{error}</p>
          <button onClick={() => {
            setError('')
            setRetry(n => n + 1)
          }}><RefreshCw size={16}/> Retry</button>
        </div>
      ) : !data ? (
        <p>Calculating independence assessment...</p>
      ) : (
        <>
          <div className="ind-grid">
            <ScoreCard title="Original plan"
              data={data.baseline} improved={false}/>

            <ScoreCard title="Improved plan"
              data={data.improved} improved={true}/>
          </div>

          <div className="ind-impact">
            <TrendingUp size={32}/>
            <div>
              <small>Independence Score improvement</small>
              <strong>+{data.score_improvement} points</strong>
            </div>
          </div>

          <details className="ind-methodology">
            <summary>
              <Info size={17}/> How is this score calculated?
            </summary>
            <p>{data.baseline.methodology}</p>
            <p>
              Effective providers = 1 / sum of squared
              provider commitment shares.
            </p>
            <p>
              Score = 100 × effective providers /
              declared arrangements.
            </p>
            <p>{data.baseline.limitation}</p>
          </details>
        </>
      )}
    </section>
  )
}
