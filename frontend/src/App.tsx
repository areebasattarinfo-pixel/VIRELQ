import { useEffect, useMemo, useState } from 'react'
import {
  Activity,
  Bell,
  ChevronDown,
  CircleHelp,
  CloudSun,
  Cpu,
  Gauge,
  LayoutDashboard,
  Leaf,
  Radio,
  RefreshCw,
  Settings,
  Sun,
  Waves,
  Zap,
  Layers,
  CheckCircle,
  AlertTriangle,
  Server,
} from 'lucide-react'
import './App.css'

type Overview = {
  site_id: string
  energy_consumption_total: number
  solar_generation_total: number | null
  renewable_share: number | null
  peak_demand: number
  batch_status: Record<string, number>
}

type EnergyReading = {
  timestamp: string
  meter_id: string
  consumption_kw: number | null
  grid_import_kw: number | null
  grid_export_kw: number | null
  status: string | null
}

type SolarReading = {
  timestamp: string
  inverter_id: string
  power_kw: number | null
  energy_kwh: number | null
  irradiance_w_m2: number | null
  inverter_status: string | null
}

type WeatherReading = {
  timestamp: string
  temperature_c: number | null
  humidity_pct: number | null
  cloud_cover_pct: number | null
  irradiance_w_m2: number | null
  wind_speed_kmh: number | null
}


type FailedBatch = {
  batch_id: string
  site_id: string
  created_at_utc: string | null
  processed_at: string | null
  status: string
  record_count: number
}

type Pipeline = {
  total_batches: number
  statuses: Record<string, number>
  workers_expected: number
  failed_batches: FailedBatch[]
}


const API = ''

const navigation = [
  { label: 'Overview', icon: LayoutDashboard },
  { label: 'Energy Intelligence', icon: Zap },
  { label: 'Solar Monitoring', icon: Sun },
  { label: 'Pipeline Health', icon: Activity },
  { label: 'Alerts', icon: Bell },
]

const number = (value: number | null | undefined, digits = 1) =>
  value == null || !Number.isFinite(value) ? '—' : value.toFixed(digits)

const timeLabel = (value?: string) => {
  if (!value) return 'No timestamp'
  const date = new Date(value)
  return Number.isNaN(date.getTime())
    ? 'Unknown timestamp'
    : date.toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })
}

function App() {
  const [activePage, setActivePage] = useState('Overview')
  const [overview, setOverview] = useState<Overview | null>(null)
  const [energy, setEnergy] = useState<EnergyReading[]>([])
  const [solar, setSolar] = useState<SolarReading[]>([])
  const [weather, setWeather] = useState<WeatherReading[]>([])
  const [pipeline, setPipeline] = useState<Pipeline | null>(null)
  const [loading, setLoading] = useState(true)
  const [apiError, setApiError] = useState('')

  const refreshData = async () => {
    setApiError('')
    try {
      const [overviewRes, energyRes, solarRes, weatherRes, pipelineRes] = await Promise.all([
        fetch(`${API}/api/overview`),
        fetch(`${API}/api/energy?limit=100`),
        fetch(`${API}/api/solar?limit=100`),
        fetch(`${API}/api/weather?limit=100`),
        fetch(`${API}/api/pipeline`),
      ])

      if (![overviewRes, energyRes, solarRes, weatherRes, pipelineRes].every((res) => res.ok)) {
        throw new Error('One or more API endpoints returned an error.')
      }

      const [overviewData, energyData, solarData, weatherData, pipelineData] = await Promise.all([
        overviewRes.json(),
        energyRes.json(),
        solarRes.json(),
        weatherRes.json(),
        pipelineRes.json(),
      ])

      setOverview(overviewData)
      setEnergy(Array.isArray(energyData) ? energyData : [])
      setSolar(Array.isArray(solarData) ? solarData : [])
      setWeather(Array.isArray(weatherData) ? weatherData : [])
      setPipeline(pipelineData)
    } catch (error) {
      setApiError(error instanceof Error ? error.message : 'Unable to connect to the VIRELQ API.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
  void refreshData()

  // Periodic API refresh
  const interval = window.setInterval(() => {
    void refreshData()
  }, 30000)

  // WebSocket connection
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  const socket = new WebSocket(`${protocol}//${window.location.host}/ws/events`)

  socket.onopen = () => {
    console.log('[VIRELQ] WebSocket connected')
  }

  socket.onmessage = (event) => {
    console.log('[VIRELQ] Batch event received:', event.data)
    void refreshData()
  }

  socket.onerror = (error) => {
    console.error('[VIRELQ] WebSocket error:', error)
  }

  socket.onclose = () => {
    console.log('[VIRELQ] WebSocket disconnected')
  }

  return () => {
    window.clearInterval(interval)
    socket.close()
  }
}, [])

  const latestWeather = weather.length ? weather[weather.length - 1] : undefined
  const latestSolar = solar.length ? solar[solar.length - 1] : undefined
  const latestEnergy = energy.length ? energy[energy.length - 1] : undefined

  const chartPath = useMemo(() => {
    const values = energy.map((item) => item.consumption_kw).filter((v): v is number => v != null)
    if (values.length < 2) return ''
    const min = Math.min(...values)
    const max = Math.max(...values)
    const range = max - min || 1
    return values
      .map((value, index) => {
        const x = (index / (values.length - 1)) * 720
        const y = 165 - ((value - min) / range) * 130
        return `${index === 0 ? 'M' : 'L'}${x.toFixed(1)} ${y.toFixed(1)}`
      })
      .join(' ')
  }, [energy])

  const chartAreaPath = chartPath
    ? `${chartPath} L720 190 L0 190 Z`
    : ''
  const metricCards = [
    {
      label: 'AGGREGATED POWER READINGS',
      value: overview ? number(overview.energy_consumption_total, 1) : '—',
      unit: 'summed kW samples',
      icon: Zap,
    },
    {
      label: 'LATEST SOLAR ENERGY READING',
      value:
        overview?.solar_generation_total != null
          ? number(overview.solar_generation_total, 1)
          : '—',
      unit: 'kWh · latest recorded value',
      icon: Sun,
    },
    {
      label: 'RENEWABLE SHARE',
      value: 'N/A',
      unit: 'Insufficient compatible energy data',
      icon: Leaf,
    },
    {
      label: 'PEAK DEMAND',
      value: overview ? number(overview.peak_demand, 1) : '—',
      unit: 'kW observed',
      icon: Gauge,
    },
  ]

  return (
    <div className="dashboard">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-symbol"><Zap size={23} fill="currentColor" /></div>
          <div>
            <div className="brand-name">VIRELQ<span>.</span></div>
            <div className="brand-subtitle">ENERGY INTELLIGENCE</div>
          </div>
        </div>

        <div className="nav-heading">WORKSPACE</div>
        <nav className="navigation">
          {navigation.map((item) => {
            const Icon = item.icon
            return (
              <a
                href="#"
                key={item.label}
                className={`nav-item ${activePage === item.label ? 'active' : ''}`}
                onClick={(event) => {
                  event.preventDefault()
                  setActivePage(item.label)
                }}
              >
                <Icon size={19} />
                <span>{item.label}</span>
                {item.label === 'Alerts' && <span className="alert-count">{pipeline?.statuses.failed ?? 0}</span>}
              </a>
            )
          })}
        </nav>

        <div className="sidebar-bottom">
          <div className="site-card">
            <div className="site-icon"><Cpu size={19} /></div>
            <div>
              <strong>{overview?.site_id ?? 'FACTORY_01'}</strong>
              <small>Industrial Site</small>
            </div>
            <span className="online-dot" />
          </div>
          <a href="#" className="nav-item" onClick={(e) => e.preventDefault()}><Settings size={18} />Settings</a>
          <a href="#" className="nav-item" onClick={(e) => e.preventDefault()}><CircleHelp size={18} />Help &amp; Support</a>
          <div className="profile">
            <div className="avatar">AI</div>
            <div><strong>Administrator</strong><small>System Operator</small></div>
            <ChevronDown size={16} />
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumb">
            <span>Workspace</span>
            <b>/</b>
            {activePage}
          </div>
          <div className="top-actions">
            <div className="system-status">
              <span className={apiError ? 'status-dot offline' : 'online-dot'} />
              {apiError ? 'API CONNECTION ISSUE' : 'API CONNECTED'}
            </div>
            <button className="icon-button" aria-label="Refresh dashboard" onClick={() => void refreshData()}>
              <RefreshCw size={18} />
            </button>
            <div className="top-avatar">AI</div>
          </div>
        </header>

        <section className="page-content">
          <div className="page-heading">
            <div>
              <div className="eyebrow">ENERGY OPERATIONS / {overview?.site_id ?? 'FACTORY_01'}</div>
              <h1>{activePage}<span>.</span></h1>
              <p>
                {activePage === 'Overview' && 'Monitor stored energy telemetry and operational pipeline data.'}
                {activePage === 'Energy Intelligence' && 'Analyze electricity consumption and demand patterns.'}
                {activePage === 'Solar Monitoring' && 'Monitor solar generation and inverter performance.'}
                {activePage === 'Pipeline Health' && 'Monitor ingestion batches, workers and processing status.'}
                {activePage === 'Alerts' && 'Review failed batches and pipeline issues.'}
              </p>
            </div>
            <div className="date-control">
              <span className="live-dot" />
              AUTO-REFRESH · 30 SEC
              <ChevronDown size={15} />
            </div>
          </div>

          {apiError && <div className="api-warning">Unable to load live API data: {apiError}. Check that FastAPI is running on port 8010.</div>}
          {loading && <div className="api-note">Loading VIRELQ data from PostgreSQL…</div>}
          {activePage === 'Overview' && (
            <>
          <div className="section-heading">
            <div><span className="section-index">01</span><h2>Performance Metrics</h2></div>
            <span className="muted">AGGREGATE OF STORED READINGS</span>
          </div>

          <div className="metric-grid">
            {metricCards.map((metric) => {
              const Icon = metric.icon
              return (
                <article className="metric-card" key={metric.label}>
                  <div className="metric-top">
                    <span>{metric.label}</span>
                    <div className="metric-icon"><Icon size={19} /></div>
                  </div>
                  <div className="metric-value">{metric.value}<small>{metric.unit}</small></div>
                  <div className="metric-footer"><span>Retrieved from backend API</span></div>
                </article>
              )
            })}
          </div>

          <div className="analytics-grid">
            <section className="panel energy-panel">
              <div className="panel-heading">
                <div><div className="panel-kicker">METER TELEMETRY</div><h3>Energy Overview</h3></div>
                <span className="muted">{energy.length} RECORDS</span>
              </div>
              <div className="chart-summary">
                <strong>{latestEnergy ? number(latestEnergy.consumption_kw, 1) : '—'} <small>kW</small></strong>
                <span className="muted">Latest recorded meter reading</span>
              </div>
              <div className="chart">
                <div className="chart-y-labels"><span>Max</span><span>75</span><span>50</span><span>25</span><span>Min</span></div>
                <div className="chart-area">
                  <div className="grid-line line-one" /><div className="grid-line line-two" />
                  <div className="grid-line line-three" /><div className="grid-line line-four" />
                  <svg viewBox="0 0 720 190" preserveAspectRatio="none" className="energy-svg" role="img" aria-label="Energy readings retrieved from the API">
                    <defs>
                      <linearGradient id="energyFill" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor="#641c32" stopOpacity=".24" />
                        <stop offset="100%" stopColor="#641c32" stopOpacity="0" />
                      </linearGradient>
                    </defs>
                    {chartAreaPath && <path d={chartAreaPath} fill="url(#energyFill)" />}
                    {chartPath && <path d={chartPath} fill="none" stroke="#641c32" strokeWidth="2.5" vectorEffect="non-scaling-stroke" />}
                  </svg>
                  <div className="chart-x-labels">
                    {energy.length ? <><span>{timeLabel(energy[0].timestamp)}</span><span>{timeLabel(energy[energy.length - 1].timestamp)}</span></> : <span>No energy readings available</span>}
                  </div>
                </div>
              </div>
              <div className="chart-legend"><span><i className="legend-dot maroon" />Recorded meter consumption</span></div>
            </section>

            <section className="panel solar-panel">
              <div className="panel-heading">
                <div><div className="panel-kicker">SOLAR MONITORING</div><h3>Latest Solar Reading</h3></div>
                <div className="solar-icon"><Sun size={21} /></div>
              </div>
              <div className="solar-total">{overview ? number(overview.solar_generation_total, 1) : '—'} <small>kWh</small></div>
              <div className="solar-caption"><span className="online-dot" />Latest recorded energy reading</div>
              <div className="solar-visual">
                <div className="sun-orbit"><Sun size={36} strokeWidth={1.3} /></div>
                <div className="solar-bar">
                  {solar.slice(-9).map((item, index) => (
                    <span key={`${item.timestamp}-${index}`} style={{ height: `${Math.max(3, Math.min(100, (item.power_kw ?? 0) * 10))}%` }} />
                  ))}
                </div>
              </div>
              <div className="solar-stats">
                <div><small>LAST RECORDED POWER</small><strong>{number(latestSolar?.power_kw, 1)} <span>kW</span></strong></div>
                <div><small>IRRADIANCE</small><strong>{number(latestSolar?.irradiance_w_m2, 0)} <span>W/m²</span></strong></div>
              </div>
              <div className="solar-status">
                <span className="online-dot" />Inverter status
                <span>{latestSolar?.inverter_status ?? 'No data'}</span>
              </div>
            </section>
          </div>

          <div className="lower-grid">
            <section className="panel pipeline-panel">
              <div className="panel-heading">
                <div><div className="panel-kicker">INFRASTRUCTURE</div><h3>Pipeline Health</h3></div>
                <span className="healthy-badge"><i />DATABASE SUMMARY</span>
              </div>
              <div className="pipeline-stats">
                <div><span className="pipeline-icon"><Radio size={18} /></span><small>EXPECTED WORKERS</small><strong>{pipeline?.workers_expected ?? '—'}</strong></div>
                <div><span className="pipeline-icon"><Waves size={18} /></span><small>TOTAL BATCHES</small><strong>{pipeline?.total_batches ?? '—'}</strong></div>
                <div><span className="pipeline-icon"><RefreshCw size={18} /></span><small>COMPLETED</small><strong>{pipeline?.statuses.done ?? 0}</strong></div>
              </div>
              <div className="worker-list">
                <div className="worker-row"><span className="worker-indicator" /><span>Completed batches</span><small>{pipeline?.statuses.done ?? 0}</small><span className="worker-load">DONE</span></div>
                <div className="worker-row"><span className="worker-indicator failed" /><span>Failed batches</span><small>{pipeline?.statuses.failed ?? 0}</small><span className="worker-load">FAILED</span></div>
                <div className="worker-row"><span className="worker-indicator" /><span>Worker replicas configured</span><small>{pipeline?.workers_expected ?? '—'}</small><span className="worker-load">EXPECTED</span></div>
              </div>
            </section>

            <section className="panel environment-panel">
              <div className="panel-heading">
                <div><div className="panel-kicker">SITE CONDITIONS</div><h3>Environment</h3></div>
                <CloudSun size={22} className="environment-icon" />
              </div>
              <div className="weather-main">
                <CloudSun size={42} strokeWidth={1.4} />
                <div><strong>{number(latestWeather?.temperature_c, 1)}° C</strong><span>Latest stored observation</span></div>
              </div>
              <div className="weather-details">
                <div><small>HUMIDITY</small><strong>{number(latestWeather?.humidity_pct, 0)}%</strong></div>
                <div><small>WIND SPEED</small><strong>{number(latestWeather?.wind_speed_kmh, 1)} km/h</strong></div>
                <div><small>IRRADIANCE</small><strong>{number(latestWeather?.irradiance_w_m2, 0)} W/m²</strong></div>
              </div>
              <div className="solar-status"><span className="online-dot" />Last observation<span>{timeLabel(latestWeather?.timestamp)}</span></div>
            </section>
          </div>

          <footer className="dashboard-footer">
            <span>VIRELQ ENERGY INTELLIGENCE PLATFORM</span>
            <span><span className="online-dot" />{apiError ? 'API DISCONNECTED' : 'API CONNECTED'}</span>
            <span>{overview?.site_id ?? 'FACTORY_01'} · LAHORE</span>
          </footer>
        </>
      )}
        
          {activePage === 'Energy Intelligence' && (
            <>
              <div className="section-heading">
                <div>
                  <span className="section-index">01</span>
                  <h2>Energy Analytics</h2>
                </div>
                <span className="muted">STORED METER TELEMETRY</span>
              </div>

              <div className="metric-grid">
                <article className="metric-card">
                  <div className="metric-top">
                    <span>TOTAL CONSUMPTION</span>
                    <div className="metric-icon"><Zap size={19} /></div>
                  </div>
                  <div className="metric-value">
                    {number(energy.reduce((sum, item) => sum + (item.consumption_kw ?? 0), 0))}
                    <small>sum of kW readings</small>
                  </div>
                  <div className="metric-footer">From stored meter records</div>
                </article>

                <article className="metric-card">
                  <div className="metric-top">
                    <span>GRID IMPORT</span>
                    <div className="metric-icon"><Activity size={19} /></div>
                  </div>
                  <div className="metric-value">
                    {number(energy.reduce((sum, item) => sum + (item.grid_import_kw ?? 0), 0))}
                    <small>sum of kW readings</small>
                  </div>
                  <div className="metric-footer">Imported from grid</div>
                </article>

                <article className="metric-card">
                  <div className="metric-top">
                    <span>GRID EXPORT</span>
                    <div className="metric-icon"><Waves size={19} /></div>
                  </div>
                  <div className="metric-value">
                    {number(energy.reduce((sum, item) => sum + (item.grid_export_kw ?? 0), 0))}
                    <small>sum of kW readings</small>
                  </div>
                  <div className="metric-footer">Exported to grid</div>
                </article>

                <article className="metric-card">
                  <div className="metric-top">
                    <span>PEAK DEMAND</span>
                    <div className="metric-icon"><Gauge size={19} /></div>
                  </div>
                  <div className="metric-value">
                    {number(Math.max(0, ...energy.map(item => item.consumption_kw ?? 0)))}
                    <small>kW</small>
                  </div>
                  <div className="metric-footer">Highest recorded reading</div>
                </article>
              </div>

              <section className="panel" style={{ marginTop: '24px', padding: '24px' }}>
                <div className="panel-heading">
                  <div>
                    <div className="panel-kicker">METER TELEMETRY</div>
                    <h3>Energy Readings</h3>
                  </div>
                  <span className="muted">{energy.length} RECORDS</span>
                </div>

                <div className="energy-table-wrap">
                  <table className="energy-table">
                    <thead>
                      <tr>
                        <th>Timestamp</th>
                        <th>Meter ID</th>
                        <th>Consumption (kW)</th>
                        <th>Grid Import (kW)</th>
                        <th>Grid Export (kW)</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {energy.slice().reverse().map((item, index) => (
                        <tr key={`${item.meter_id}-${item.timestamp}-${index}`}>
                          <td>{timeLabel(item.timestamp)}</td>
                          <td>{item.meter_id}</td>
                          <td>{number(item.consumption_kw)}</td>
                          <td>{number(item.grid_import_kw)}</td>
                          <td>{number(item.grid_export_kw)}</td>
                          <td>{item.status ?? 'Unknown'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {!energy.length && (
                    <p className="muted">No energy meter records available.</p>
                  )}
                </div>
              </section>
            </>
          )}
          
          {activePage === 'Solar Monitoring' && (
            <>
              <div className="section-heading">
                <div>
                  <span className="section-index">02</span>
                  <h2>Solar Analytics</h2>
                </div>
                <span className="muted">STORED SOLAR TELEMETRY</span>
              </div>

              <div className="metric-grid">
                <article className="metric-card">
                  <div className="metric-top">
                    <span>SOLAR GENERATION</span>
                    <div className="metric-icon"><Sun size={19} /></div>
                  </div>
                  <div className="metric-value">
                    {number(solar.reduce((sum, item) => sum + (item.energy_kwh ?? 0), 0))}
                    <small>kWh · stored readings</small>
                  </div>
                  <div className="metric-footer">Total recorded solar energy</div>
                </article>

                <article className="metric-card">
                  <div className="metric-top">
                    <span>OUTPUT POWER</span>
                    <div className="metric-icon"><Zap size={19} /></div>
                  </div>
                  <div className="metric-value">
                    {number(latestSolar?.power_kw)}
                    <small>kW</small>
                  </div>
                  <div className="metric-footer">Latest recorded inverter output</div>
                </article>

                <article className="metric-card">
                  <div className="metric-top">
                    <span>SOLAR IRRADIANCE</span>
                    <div className="metric-icon"><Sun size={19} /></div>
                  </div>
                  <div className="metric-value">
                    {number(latestSolar?.irradiance_w_m2, 0)}
                    <small>W/m²</small>
                  </div>
                  <div className="metric-footer">Latest recorded irradiance</div>
                </article>

                <article className="metric-card">
                  <div className="metric-top">
                    <span>INVERTER STATUS</span>
                    <div className="metric-icon"><Activity size={19} /></div>
                  </div>
                  <div className="metric-value">
                    {latestSolar?.inverter_status ?? '—'}
                    <small>Latest status</small>
                  </div>
                  <div className="metric-footer">Stored inverter telemetry</div>
                </article>
              </div>

              <section className="panel" style={{ marginTop: '24px', padding: '24px' }}>
                <div className="panel-heading">
                  <div>
                    <div className="panel-kicker">INVERTER TELEMETRY</div>
                    <h3>Solar Generation Readings</h3>
                  </div>
                  <span className="muted">{solar.length} RECORDS</span>
                </div>

                <div className="solar-table-wrap">
                  <table className="solar-table">
                    <thead>
                      <tr>
                        <th>Timestamp</th>
                        <th>Inverter ID</th>
                        <th>Power (kW)</th>
                        <th>Energy (kWh)</th>
                        <th>Irradiance (W/m²)</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {solar.slice().reverse().map((item, index) => (
                        <tr key={`${item.inverter_id}-${item.timestamp}-${index}`}>
                          <td>{timeLabel(item.timestamp)}</td>
                          <td>{item.inverter_id}</td>
                          <td>{number(item.power_kw)}</td>
                          <td>{number(item.energy_kwh)}</td>
                          <td>{number(item.irradiance_w_m2, 0)}</td>
                          <td>{item.inverter_status ?? 'Unknown'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>

                  {!solar.length && (
                    <p className="muted">No solar readings available.</p>
                  )}
                </div>
              </section>

              <section className="panel environment-panel" style={{ marginTop: '24px' }}>
                <div className="panel-heading">
                  <div>
                    <div className="panel-kicker">SITE CONDITIONS</div>
                    <h3>Weather Context</h3>
                  </div>
                  <CloudSun size={22} className="environment-icon" />
                </div>

                <div className="weather-main">
                  <CloudSun size={42} strokeWidth={1.4} />
                  <div>
                    <strong>{number(latestWeather?.temperature_c, 1)}° C</strong>
                    <span>Latest stored observation</span>
                  </div>
                </div>

                <div className="weather-details">
                  <div>
                    <small>HUMIDITY</small>
                    <strong>{number(latestWeather?.humidity_pct, 0)}%</strong>
                  </div>
                  <div>
                    <small>CLOUD COVER</small>
                    <strong>{number(latestWeather?.cloud_cover_pct, 0)}%</strong>
                  </div>
                  <div>
                    <small>WIND SPEED</small>
                    <strong>{number(latestWeather?.wind_speed_kmh, 1)} km/h</strong>
                  </div>
                </div>

                <div className="solar-status">
                  <span className="online-dot" />
                  Last observation
                  <span>{timeLabel(latestWeather?.timestamp)}</span>
                </div>
              </section>
            </>
          )}

          {activePage === 'Pipeline Health' && (
            <>
              <div className="section-heading">
                <div>
                  <span className="section-index">03</span>
                  <h2>Pipeline Operations</h2>
                </div>
                <span className="muted">INGESTION & PROCESSING</span>
              </div>

              <div className="metric-grid">
                <article className="metric-card">
                  <div className="metric-top">
                    <span>TOTAL BATCHES</span>
                    <div className="metric-icon"><Layers size={19} /></div>
                  </div>
                  <div className="metric-value">
                    {pipeline?.total_batches ?? 0}
                    <small>registered batches</small>
                  </div>
                  <div className="metric-footer">All tracked ingestion batches</div>
                </article>

                <article className="metric-card">
                  <div className="metric-top">
                    <span>COMPLETED BATCHES</span>
                    <div className="metric-icon"><CheckCircle size={19} /></div>
                  </div>
                  <div className="metric-value">
                    {pipeline?.statuses.done ?? 0}
                    <small>successful</small>
                  </div>
                  <div className="metric-footer">Successfully processed</div>
                </article>

                <article className="metric-card">
                  <div className="metric-top">
                    <span>FAILED BATCHES</span>
                    <div className="metric-icon"><AlertTriangle size={19} /></div>
                  </div>
                  <div className="metric-value">
                    {pipeline?.statuses.failed ?? 0}
                    <small>failed</small>
                  </div>
                  <div className="metric-footer">Require attention</div>
                </article>

                <article className="metric-card">
                  <div className="metric-top">
                    <span>WORKER REPLICAS</span>
                    <div className="metric-icon"><Server size={19} /></div>
                  </div>
                  <div className="metric-value">
                    {pipeline?.workers_expected ?? '—'}
                    <small>configured</small>
                  </div>
                  <div className="metric-footer">Expected worker replicas</div>
                </article>
              </div>

              <section className="panel" style={{ marginTop: '24px', padding: '24px' }}>
                <div className="panel-heading">
                  <div>
                    <div className="panel-kicker">BATCH LIFECYCLE</div>
                    <h3>Processing Status</h3>
                  </div>
                </div>

                <div className="worker-list">
                  <div className="worker-row">
                    <span className="worker-indicator" />
                    <span>Pending batches</span>
                    <small>{pipeline?.statuses.pending ?? 0}</small>
                    <span className="worker-load">PENDING</span>
                  </div>
                  <div className="worker-row">
                    <span className="worker-indicator" />
                    <span>Processing batches</span>
                    <small>{pipeline?.statuses.processing ?? 0}</small>
                    <span className="worker-load">PROCESSING</span>
                  </div>
                  <div className="worker-row">
                    <span className="worker-indicator" />
                    <span>Completed batches</span>
                    <small>{pipeline?.statuses.done ?? 0}</small>
                    <span className="worker-load">DONE</span>
                  </div>
                  <div className="worker-row">
                    <span className="worker-indicator failed" />
                    <span>Failed batches</span>
                    <small>{pipeline?.statuses.failed ?? 0}</small>
                    <span className="worker-load">FAILED</span>
                  </div>
                </div>
              </section>

              <section className="panel" style={{ marginTop: '24px', padding: '24px' }}>
                <div className="panel-heading">
                  <div>
                    <div className="panel-kicker">WORKER CONFIGURATION</div>
                    <h3>Worker Replicas</h3>
                  </div>
                  <span className="muted">
                    {pipeline?.workers_expected ?? '—'} EXPECTED
                  </span>
                </div>

                <div className="worker-list">
                  <div className="worker-row">
                    <span className="worker-indicator" />
                    <span>Configured worker replicas</span>
                    <small>{pipeline?.workers_expected ?? '—'}</small>
                    <span className="worker-load">CONFIGURED</span>
                  </div>
                </div>
                <p className="muted" style={{ marginTop: '16px' }}>
                  Replica count represents the configured worker target, not a live health check of each container.
                </p>
              </section>
            </>
          )}

          {activePage === 'Alerts' && (
            <>
              <div className="section-heading">
                <div>
                  <span className="section-index">04</span>
                  <h2>System Alerts</h2>
                </div>
                <span className="muted">FAILED BATCH MONITORING</span>
              </div>

              <div className="metric-grid">
                <article className="metric-card">
                  <div className="metric-top">
                    <span>TOTAL ALERTS</span>
                    <div className="metric-icon"><Bell size={19} /></div>
                  </div>
                  <div className="metric-value">
                    {pipeline?.failed_batches?.length ?? 0}
                    <small>failed batches</small>
                  </div>
                  <div className="metric-footer">Recorded failure events</div>
                </article>

                <article className="metric-card">
                  <div className="metric-top">
                    <span>COMPLETED BATCHES</span>
                    <div className="metric-icon"><CheckCircle size={19} /></div>
                  </div>
                  <div className="metric-value">
                    {pipeline?.statuses.done ?? 0}
                    <small>successful</small>
                  </div>
                  <div className="metric-footer">Successfully processed batches</div>
                </article>

                <article className="metric-card">
                  <div className="metric-top">
                    <span>FAILED BATCHES</span>
                    <div className="metric-icon"><AlertTriangle size={19} /></div>
                  </div>
                  <div className="metric-value">
                    {pipeline?.statuses.failed ?? 0}
                    <small>failed</small>
                  </div>
                  <div className="metric-footer">Require investigation</div>
                </article>

                <article className="metric-card">
                  <div className="metric-top">
                    <span>TOTAL BATCHES</span>
                    <div className="metric-icon"><Layers size={19} /></div>
                  </div>
                  <div className="metric-value">
                    {pipeline?.total_batches ?? 0}
                    <small>registered</small>
                  </div>
                  <div className="metric-footer">All tracked batches</div>
                </article>
              </div>

              <section className="panel" style={{ marginTop: '24px', padding: '24px' }}>
                <div className="panel-heading">
                  <div>
                    <div className="panel-kicker">ATTENTION REQUIRED</div>
                    <h3>Failed Batch Records</h3>
                  </div>
                  <span className="muted">
                    {pipeline?.failed_batches?.length ?? 0} RECORDS
                  </span>
                </div>

                <div className="solar-table-wrap">
                  <table className="solar-table">
                    <thead>
                      <tr>
                        <th>Batch ID</th>
                        <th>Site ID</th>
                        <th>Created At (UTC)</th>
                        <th>Records</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(pipeline?.failed_batches ?? []).map((batch) => (
                        <tr key={batch.batch_id}>
                          <td>{batch.batch_id}</td>
                          <td>{batch.site_id}</td>
                          <td>
                            {batch.created_at_utc
                              ? timeLabel(batch.created_at_utc)
                              : 'Not available'}
                          </td>
                          <td>{batch.record_count ?? 0}</td>
                          <td>{batch.status.toUpperCase()}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>

                  {!pipeline?.failed_batches?.length && (
                    <p className="muted">No failed batches recorded.</p>
                  )}
                </div>
              </section>

              <section className="panel" style={{ marginTop: '24px', padding: '24px' }}>
                <div className="panel-heading">
                  <div>
                    <div className="panel-kicker">MONITORING INFORMATION</div>
                    <h3>Alert Summary</h3>
                  </div>
                  <AlertTriangle size={22} color="#641c32" />
                </div>

                <div className="worker-list">
                  <div className="worker-row">
                    <span className="worker-indicator failed" />
                    <span>Failed batch records</span>
                    <small>{pipeline?.statuses.failed ?? 0}</small>
                    <span className="worker-load">FAILED</span>
                  </div>
                  <div className="worker-row">
                    <span className="worker-indicator" />
                    <span>Successfully completed</span>
                    <small>{pipeline?.statuses.done ?? 0}</small>
                    <span className="worker-load">DONE</span>
                  </div>
                </div>

                <p className="muted" style={{ marginTop: '16px' }}>
                  Failure reasons are not currently stored in the batch database records.
                </p>
              </section>
            </>
          )}

        </section>
      </main>
    </div>
  )
}

export default App
