import { useEffect, useState } from 'react'
import {
  Snowflake, CloudFog, Wind, Droplets,
  Eye, RefreshCw, MapPin
} from 'lucide-react'
import './WinterPanel.css'

const cities = [
  { id: 'lucknow', name: 'Lucknow' },
  { id: 'delhi', name: 'Delhi' },
  { id: 'shimla', name: 'Shimla' },
  { id: 'mumbai', name: 'Mumbai' }
]

interface WinterData {
  city: string
  scenario: string
  status: string
  weather: {
    temperature_2m?: number
    apparent_temperature?: number
    relative_humidity_2m?: number
    visibility?: number
    time?: string
  } | null
  air_quality: {
    us_aqi?: number
    pm2_5?: number
    pm10?: number
    time?: string
  } | null
  source: string
  limitation: string
}

function format(value: number | undefined, unit = '') {
  return typeof value === 'number' && Number.isFinite(value)
    ? `${value.toLocaleString('en-IN')}${unit}`
    : 'Unavailable'
}

export default function WinterPanel({ api }: { api: string }) {
  const [city, setCity] = useState('lucknow')
  const [data, setData] = useState<WinterData | null>(null)
  const [error, setError] = useState('')
  const [retry, setRetry] = useState(0)
  const [retrieved,setRetrieved]=useState<Date|null>(null)

  useEffect(() => {
    const controller = new AbortController()

    async function load() {
      try {
        const response = await fetch(
          `${api}/api/winter?city=${city}`,
          { signal: controller.signal }
        )
        if (!response.ok) throw new Error()
        setData(await response.json())
        setRetrieved(new Date())
        setError('')
      } catch {
        if (!controller.signal.aborted) {
          setError('Environmental data is unavailable. Retrying automatically.')
          setData(null)
        }
      }
    }

    void load()
    const timer=window.setInterval(()=>void load(),300000)
    return () => {window.clearInterval(timer);controller.abort()}
  }, [api, city, retry])

  function refresh() {
    setData(null)
    setError('')
    setRetry(n => n + 1)
  }

  const weather = data?.weather
  const air = data?.air_quality
  const aqi = air?.us_aqi
  const validAQI = typeof aqi === 'number' &&
    Number.isFinite(aqi) && aqi >= 0

  const metrics = [
    { name: 'Visibility', value: format(weather?.visibility, ' m'), icon: Eye },
    { name: 'Humidity', value: format(weather?.relative_humidity_2m, '%'), icon: Droplets },
    { name: 'PM2.5', value: format(air?.pm2_5, ' µg/m³'), icon: Wind },
    { name: 'PM10', value: format(air?.pm10, ' µg/m³'), icon: Wind }
  ]

  return (
    <section className="winter-panel" id="winter">
      <div className="winter-header">
        <div>
          <div className="winter-kicker">
            <Snowflake size={17}/> SEASONAL INTELLIGENCE / 03
          </div>
          <h2>Winter Intelligence</h2>
          <p>Current environmental estimates and seasonal preparedness · refreshes every 5 minutes.</p>
        </div>

        <div className="winter-controls">
          <select aria-label="Select city"
            value={city}
            onChange={e => {
              setData(null)
              setError('')
              setCity(e.target.value)
            }}>
            {cities.map(c => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
          <button onClick={refresh}
            aria-label="Refresh environmental data">
            <RefreshCw size={17}/>
          </button>
        </div>
      </div>

      {error ? (
        <div className="winter-notice" role="alert">{error}</div>
      ) : !data ? (
        <div className="winter-notice" aria-live="polite">
          Retrieving environmental estimates...
        </div>
      ) : (
        <>
          <div className="winter-hero">
            <div>
              <small>OUTSIDE TEMPERATURE</small>
              <strong className="winter-temperature">
                {format(weather?.temperature_2m, '°C')}
              </strong>
              <p>Feels like {format(weather?.apparent_temperature, '°C')}</p>
              <div className="winter-location">
                <MapPin size={16}/> {data.city}, India
              </div>
            </div>
            <CloudFog size={100} className="winter-cloud"/>
          </div>

          <div className="winter-scenario">
            <Snowflake size={20}/>
            <div>
              <small>SEASONAL PLANNING PRESET</small>
              <strong>{data.scenario}</strong>
            </div>
          </div>

          {data.status !== 'available' && (
            <div className="winter-notice">
              {data.status === 'offline'
                ? 'Offline mode: environmental readings unavailable.'
                : 'Partial data: some environmental readings are unavailable.'}
            </div>
          )}

          <div className="winter-metrics">
            {metrics.map(({ name, value, icon: Icon }) => (
              <article key={name}>
                <Icon size={22}/>
                <small>{name}</small>
                <strong>{value}</strong>
              </article>
            ))}
          </div>

          <div className="winter-aqi">
            <small>US AIR QUALITY INDEX</small>
            <strong>{format(aqi)}</strong>

            {validAQI && (
              <>
                <div className="aqi-track">
                  <span className="aqi-marker"
                    style={{ left: `${Math.min(aqi / 500 * 100, 100)}%` }}/>
                </div>
                <div className="aqi-labels">
                  <span>0</span>
                  <span>100</span>
                  <span>200</span>
                  <span>300</span>
                  <span>500</span>
                </div>
              </>
            )}
          </div>

          <div className="winter-source">
            <p>Source: {data.source}</p>
            <p>Last retrieved: {retrieved?.toLocaleString('en-IN',{timeZone:'Asia/Kolkata'}) ?? 'Unavailable'} (IST) · {data.status==='available'?'Both feeds available':data.status==='partial'?'Partial feed':'Feeds unavailable'}</p>
            <p>Weather timestamp: {weather?.time ?? 'Unavailable'} (IST)</p>
            <p>Air quality timestamp: {air?.time ?? 'Unavailable'} (IST)</p>
            <p>{data.limitation}</p>
          </div>
        </>
      )}
    </section>
  )
}
