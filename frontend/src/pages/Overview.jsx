import { useEffect, useState } from 'react'
import { DEMO_DASHBOARD } from '../data/demoDashboard.js'
import '../App.css'

const iconPaths = {
  overview: <><rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" /><rect x="3" y="14" width="7" height="7" rx="1" /></>,
  alerts: <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" /><path d="M10 21h4" /></>,
  layers: <><path d="m12 3 9 5-9 5-9-5 9-5Z" /><path d="m3 12 9 5 9-5M3 16l9 5 9-5" /></>,
  guide: <><circle cx="12" cy="12" r="9" /><path d="M12 16v-4m0-4h.01" /></>,
  search: <><circle cx="11" cy="11" r="7" /><path d="m20 20-4-4" /></>,
  download: <><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><path d="m7 10 5 5 5-5m-5 5V3" /></>,
  chevron: <path d="m9 18 6-6-6-6" />,
  pin: <><path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z" /><circle cx="12" cy="10" r="2.5" /></>,
  calendar: <><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M16 3v4M8 3v4M3 11h18" /></>,
  check: <path d="m5 12 4 4L19 6" />,
  arrow: <><path d="M7 17 17 7M7 7h10v10" /></>,
}

function Icon({ name, size = 18, className = '' }) {
  return (
    <svg
      aria-hidden="true"
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.7"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {iconPaths[name]}
    </svg>
  )
}

function TrendChart({ values }) {
  const minValue = Math.min(...values)
  const maxValue = Math.max(...values)
  const valueRange = maxValue - minValue || 1
  const pointFor = (value, index) => {
    const x = 8 + (index * 284) / (values.length - 1)
    const y = 27 + ((maxValue - value) / valueRange) * 62
    return { x, y }
  }
  const points = values.map((value, index) => {
    const { x, y } = pointFor(value, index)
    return `${x},${y}`
  }).join(' ')

  return (
    <svg className="trend-chart" viewBox="0 0 300 130" role="img" aria-label="Illustrative mangrove area trend">
      <defs>
        <linearGradient id="trendFill" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor="#3f7d61" stopOpacity=".2" />
          <stop offset="100%" stopColor="#3f7d61" stopOpacity="0" />
        </linearGradient>
      </defs>
      {[24, 54, 84, 114].map((y) => <line key={y} x1="8" x2="292" y1={y} y2={y} className="chart-grid" />)}
      <polygon points={`8,112 ${points} 292,112`} fill="url(#trendFill)" />
      <polyline points={points} className="chart-line" />
      {values.map((value, index) => {
        const { x, y } = pointFor(value, index)
        return <circle key={`${value}-${index}`} cx={x} cy={y} r="3" className="chart-dot" />
      })}
    </svg>
  )
}

function CreekMap({ layers, selectedAlert, analysisGeojson }) {
  const projectCoordinate = ([longitude, latitude]) => {
    const x = ((longitude - 67.05) / 0.20) * 900
    const y = ((24.82 - latitude) / 0.10) * 510
    return `${x},${y}`
  }

  return (
    <div className="map-canvas" role="img" aria-label="Illustrative map of mangrove cover and tidal channels in Korangi Creek">
      <div className="map-grid" />
      <svg className="map-art" viewBox="0 0 900 510" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
        <path className="map-land" d="M0 0h900v125c-82 36-122 17-201 59-70 37-108 32-167 14-83-24-103 10-170 24-61 13-118-6-176 33-74 49-124 42-186 30V0Z" />
        <path className="map-land map-land-two" d="M900 510H0V377c75-27 134-8 191-43 52-32 84-74 149-66 78 9 104 48 169 21 66-28 92-61 165-42 76 20 141 0 226-37v300Z" />
        <path className="map-road" d="M-20 354c123-44 152-29 232-62 72-30 131-92 201-83 70 8 95 39 163 19 82-24 112-66 202-73 59-5 89 7 142-18" />
        <path className="map-road road-two" d="M117-15c-10 91 23 119 11 182-12 60-53 93-47 158 6 57 49 81 39 200" />
        <path className="waterway" d="M-30 240c89 17 112-4 173 9 62 13 77 48 142 47 64-1 75-38 135-39 61-1 82 45 147 44 66-1 78-48 141-51 63-4 92 31 222 3" />
        <path className="waterway waterway-branch" d="M306 289c-10 43-38 58-32 103 6 43 41 59 31 132M590 301c11 48 48 59 40 104-8 43-41 58-26 113" />
        {layers.mangroves && (
          <g className="forest-layer">
            <path d="M40 104c78-39 110-5 157 8 48 13 87-22 136-1 50 21 54 68 13 91-46 26-86-3-128 24-58 38-126 22-165-8-45-35-56-87-13-114Z" />
            <path d="M538 71c59-21 98 18 148 5 52-13 109 1 123 48 14 48-38 71-91 61-48-9-73 34-124 27-66-9-105-110-56-141Z" />
            <path d="M97 398c55-43 112-14 145-29 42-19 76 1 82 36 7 39-35 63-77 56-46-8-70 30-120 12-45-16-66-47-30-75Z" />
            <path d="M630 369c46-29 86-5 123-22 42-19 85 1 85 35 0 37-41 55-79 47-40-8-64 25-104 11-43-15-65-47-25-71Z" />
          </g>
        )}
        {layers.channels && <path className="channel-highlight" d="M277 288c49 4 62-35 120-35 52 0 72 39 119 42" />}
        {layers.alerts && (
          <g className="map-alerts">
            <circle cx="474" cy="294" r={selectedAlert?.id === 'alert-01' ? 23 : 17} className="alert-ring" />
            <circle cx="474" cy="294" r="7" className="alert-point" />
            <circle cx="678" cy="347" r="15" className="alert-ring alert-ring-secondary" />
            <circle cx="678" cy="347" r="5" className="alert-point" />
          </g>
        )}
        {layers.alerts && analysisGeojson?.features?.map((feature, index) => {
          const ring = feature.geometry?.coordinates?.[0]
          if (!ring) return null
          const points = ring.map(projectCoordinate).join(' ')
          const isLoss = feature.properties?.change_type === 'possible_mangrove_loss'
          return (
            <polygon
              key={`${feature.properties?.area_ha}-${index}`}
              points={points}
              className={isLoss ? 'analysis-loss-polygon' : 'analysis-gain-polygon'}
            />
          )
        })}
        <g className="map-labels">
          <text x="88" y="264">KORANGI CREEK</text>
          <text x="623" y="231">MANGROVE BELT</text>
          <text x="345" y="333">TIDAL CHANNEL</text>
          <text x="118" y="77">KARACHI</text>
        </g>
      </svg>
      <div className="map-coordinate coordinate-top">24°47′ N &nbsp; 67°10′ E</div>
      <div className="map-scale"><span /> 2 km</div>
      <div className="map-disclaimer">Illustrative pilot map · not live satellite imagery</div>
    </div>
  )
}

function App() {
  const [dashboard, setDashboard] = useState(DEMO_DASHBOARD)
  const [apiState, setApiState] = useState('connecting')
  const [apiMessage, setApiMessage] = useState('')
  const [selectedAlertId, setSelectedAlertId] = useState(DEMO_DASHBOARD.alerts[0]?.id)
  const [layers, setLayers] = useState({ mangroves: true, channels: true, alerts: true })
  const [activeNav, setActiveNav] = useState('overview')
  const [analysisOpen, setAnalysisOpen] = useState(false)
  const [analysisRunning, setAnalysisRunning] = useState(false)
  const [analysisError, setAnalysisError] = useState('')
  const [analysisGeojson, setAnalysisGeojson] = useState(null)

  useEffect(() => {
    const controller = new AbortController()

    fetch('/api/dashboard', { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error(`Dashboard API returned ${response.status}`)
        return response.json()
      })
      .then((data) => {
        setDashboard(data)
        setSelectedAlertId(data.alerts[0]?.id)
        setApiState('connected')
        setApiMessage('')
      })
      .catch((error) => {
        if (error.name === 'AbortError') return
        setApiState('offline')
        setApiMessage(error.message)
      })

    return () => controller.abort()
  }, [])

  const selectedAlert = dashboard.alerts.find((alert) => alert.id === selectedAlertId) ?? dashboard.alerts[0]
  const toggleLayer = (name) => setLayers((current) => ({ ...current, [name]: !current[name] }))

  const runAnalysis = async (event) => {
    event.preventDefault()
    const form = event.currentTarget
    const formData = new FormData(form)

    setAnalysisRunning(true)
    setAnalysisError('')
    try {
      const response = await fetch('/api/analysis', {
        method: 'POST',
        body: formData,
      })
      const data = await response.json()
      if (!response.ok) {
        throw new Error(data.detail || 'Analysis could not be completed')
      }

      setAnalysisGeojson(data.geojson)
      setSelectedAlertId(data.alerts[0]?.id)
      setDashboard({
        ...DEMO_DASHBOARD,
        metrics: {
          ...DEMO_DASHBOARD.metrics,
          mangroveCover: {
            value: String(Math.max(0, (184.6 - data.loss_area_ha + data.gain_area_ha).toFixed(1))),
            change: 'Experimental raster estimate',
          },
          needsReview: {
            value: String(data.feature_count),
            change: 'Requires manual review',
          },
          latestImage: {
            quality: 'Experimental result',
            date: formData.get('current_date'),
            note: 'local upload',
            score: data.feature_count ? 68 : 82,
          },
        },
        comparison: {
          mangrove: `${data.gain_area_ha} ha gain / ${data.loss_area_ha} ha loss`,
          channels: 'Not classified in MVP',
          flags: `${data.feature_count} polygons`,
        },
        alerts: data.alerts,
      })
      setAnalysisOpen(false)
    } catch (error) {
      setAnalysisError(error.message)
    } finally {
      setAnalysisRunning(false)
    }
  }

  const downloadAnalysisGeojson = () => {
    if (!analysisGeojson) return
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(analysisGeojson, null, 2)], { type: 'application/geo+json' }),
    )
    const link = document.createElement('a')
    link.href = url
    link.download = 'halophyte-change-analysis.geojson'
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  const exportReport = () => {
    if (analysisGeojson) {
      downloadAnalysisGeojson()
      return
    }
    const rows = [
      ['Alert ID', 'Location', 'Priority', 'First observed', 'Evidence', 'Status'],
      ...dashboard.alerts.map((alert) => [
        alert.id,
        alert.location,
        alert.priority,
        alert.firstObserved,
        alert.evidence,
        alert.status,
      ]),
    ]
    const csv = rows.map((row) => row.map((cell) => `"${String(cell).replaceAll('"', '""')}"`).join(',')).join('\n')
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
    const link = document.createElement('a')
    link.href = url
    link.download = 'halophyte-monitoring-sample.csv'
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  const navItems = [
    { id: 'overview', label: 'Overview', icon: 'overview', href: '/' },
    { id: 'alerts', label: 'Change alerts', icon: 'alerts', href: '/alerts', count: dashboard.alerts.length },
    { id: 'layers', label: 'Map layers', icon: 'layers', href: '/map' },
    { id: 'scenes', label: 'Scene archive', icon: 'calendar', href: '/scenes' },
    { id: 'methodology', label: 'Methodology', icon: 'guide', href: '/methodology' },
    { id: 'export', label: 'Export', icon: 'download', href: '/export' },
    { id: 'about', label: 'About', icon: 'guide', href: '/about' },
  ]

  return (
    <div className="app-shell" id="overview">
      <aside className="sidebar">
        <a className="brand" href="#overview" aria-label="Halophyte overview">
          <span className="brand-mark"><span /><span /><span /></span>
          <span className="brand-name">halophyte<span>.</span></span>
        </a>
        <div className="workspace-label">WORKSPACE</div>
        <div className="location-switcher">
          <span className="location-icon"><Icon name="pin" size={17} /></span>
          <span className="location-copy"><strong>Korangi Creek</strong><small>Karachi, Pakistan</small></span>
          <span className="switcher-caret">⌄</span>
        </div>
        <div className="nav-heading">MONITORING</div>
        <nav className="main-nav" aria-label="Main navigation">
          {navItems.map((item) => (
            <a
              key={item.id}
              className={`nav-link ${activeNav === item.id ? 'active' : ''}`}
              href={item.href}
              onClick={() => setActiveNav(item.id)}
            >
              <Icon name={item.icon} size={18} />
              <span>{item.label}</span>
              {item.count !== undefined && <span className="nav-count">{item.count}</span>}
            </a>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-help">
            <span className="help-icon"><Icon name="guide" size={17} /></span>
            <div><strong>Field guide</strong><small>How to read an alert</small></div>
            <Icon name="chevron" size={15} />
          </div>
          <div className="profile">
            <div className="profile-avatar">FW</div>
            <div className="profile-copy"><strong>Research workspace</strong><small>Student pilot</small></div>
            <span className="online-dot" title="Local workspace" />
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div className="breadcrumbs"><span>Monitoring</span><Icon name="chevron" size={14} /><strong>Overview</strong></div>
          <div className="topbar-actions">
            <span className={`connection-status ${apiState}`}>
              <span className="status-dot" />
              {apiState === 'connected' ? 'API connected' : apiState === 'connecting' ? 'Connecting' : 'Sample mode'}
            </span>
            <button type="button" className="icon-button" aria-label="Search is not available in the pilot" disabled><Icon name="search" size={19} /></button>
            <span className="avatar-button" aria-label="Research workspace">FW</span>
          </div>
        </header>

        <div className="page-wrap">
          <section className="page-heading">
            <div>
              <div className="heading-kickers">
                <div className="eyebrow"><span className="eyebrow-dot" /> COASTAL ECOSYSTEM MONITORING</div>
                <span className="demo-pill">ILLUSTRATIVE DATA</span>
              </div>
              <h1>Good morning, researcher <span className="wave">✳</span></h1>
              <p>Here’s the latest monitoring overview for your pilot area.</p>
            </div>
            <div className="heading-actions">
              <span className="date-button"><Icon name="calendar" size={16} /> Jan 15 — Apr 25, 2026</span>
              <button className="analysis-button" type="button" onClick={() => setAnalysisOpen(true)}>Run GeoTIFF analysis</button>
              <button className="export-button" type="button" onClick={exportReport}><Icon name="download" size={16} /> Export report</button>
            </div>
          </section>

          {apiState === 'offline' && (
            <div className="sample-banner" role="status">
              <span className="banner-mark">i</span>
              <p><strong>Backend unavailable — showing illustrative sample data.</strong> Connect the API to load dashboard data. {apiMessage && <span className="error-detail">{apiMessage}</span>}</p>
              <span className="sample-tag">DEMO ONLY</span>
            </div>
          )}

          {analysisOpen && (
            <div className="analysis-modal-backdrop" role="presentation" onMouseDown={(event) => {
              if (event.target === event.currentTarget) setAnalysisOpen(false)
            }}>
              <form className="analysis-modal" onSubmit={runAnalysis}>
                <div className="analysis-modal-heading">
                  <div>
                    <div className="section-kicker">LOCAL GEOTIFF COMPARISON</div>
                    <h2>Run change analysis</h2>
                  </div>
                  <button type="button" className="modal-close" onClick={() => setAnalysisOpen(false)} aria-label="Close">×</button>
                </div>
                <p className="analysis-modal-description">
                  The MVP uses an experimental NDVI/green-vegetation heuristic and does not require trained mangrove labels.
                  The generated baseline and current GeoTIFFs are used by default. You may optionally replace either file.
                </p>
                <div className="analysis-field-grid">
                  <label>
                    Baseline GeoTIFF
                    <input name="baseline" type="file" accept=".tif,.tiff" />
                    <small>Default: generated baseline_2025 GeoTIFF</small>
                  </label>
                  <label>
                    Current GeoTIFF
                    <input name="current" type="file" accept=".tif,.tiff" />
                    <small>Default: generated current_2025 GeoTIFF</small>
                  </label>
                  <label>
                    Baseline date
                    <input name="baseline_date" type="date" defaultValue="2025-01-20" required />
                  </label>
                  <label>
                    Current date
                    <input name="current_date" type="date" defaultValue="2025-12-08" required />
                  </label>
                  <label>
                    Minimum change area (ha)
                    <input name="minimum_change_ha" type="number" min="0.01" step="0.01" defaultValue="0.1" required />
                  </label>
                </div>
                {analysisError && <div className="analysis-error" role="alert">{analysisError}</div>}
                <div className="analysis-modal-actions">
                  <button type="button" className="modal-cancel" onClick={() => setAnalysisOpen(false)}>Cancel</button>
                  <button type="submit" className="modal-run" disabled={analysisRunning}>
                    {analysisRunning ? 'Processing…' : 'Run analysis'}
                  </button>
                </div>
              </form>
            </div>
          )}

          <section className="metric-grid" aria-label="Monitoring summary">
            <article className="metric-card">
              <div className="metric-top"><span className="metric-icon forest-icon">♧</span><span className="metric-label">MANGROVE COVER</span><span className="metric-more">···</span></div>
              <div className="metric-value">{dashboard.metrics.mangroveCover.value}<span> ha</span></div>
              <div className="metric-foot"><span className="metric-change neutral"><span>—</span> {dashboard.metrics.mangroveCover.change}</span><span>vs. baseline</span></div>
              <div className="metric-sparkline spark-green"><svg viewBox="0 0 108 34" aria-hidden="true"><path d="M1 22C13 20 13 8 26 12s16 12 27 3 15-2 24 1 15-8 29-8" /></svg></div>
            </article>
            <article className="metric-card">
              <div className="metric-top"><span className="metric-icon water-icon">≈</span><span className="metric-label">CHANNEL SEGMENTS</span><span className="metric-more">···</span></div>
              <div className="metric-value">{dashboard.metrics.channelSegments.value}<span> mapped</span></div>
              <div className="metric-foot"><span className="metric-change neutral"><span>↗</span> {dashboard.metrics.channelSegments.change}</span><span>in pilot boundary</span></div>
              <div className="metric-sparkline spark-blue"><svg viewBox="0 0 108 34" aria-hidden="true"><path d="M1 26c11 0 13-13 25-9s13 12 25 4 13-14 25-8 14 10 31-5" /></svg></div>
            </article>
            <article className="metric-card">
              <div className="metric-top"><span className="metric-icon alert-icon"><Icon name="alerts" size={16} /></span><span className="metric-label">NEEDS REVIEW</span><span className="metric-more">···</span></div>
              <div className="metric-value">{dashboard.metrics.needsReview.value}<span> sites</span></div>
              <div className="metric-foot"><span className="metric-change warning"><span>!</span> Requires verification</span></div>
              <div className="metric-sparkline spark-orange"><svg viewBox="0 0 108 34" aria-hidden="true"><path d="M1 25c14 0 11-4 23-4s13-10 25-5 14-7 25-1 16-11 33-10" /></svg></div>
            </article>
            <article className="metric-card quality-card">
              <div className="metric-top"><span className="metric-icon quality-icon"><Icon name="check" size={17} /></span><span className="metric-label">LATEST IMAGE</span><span className="metric-more">···</span></div>
              <div className="metric-value quality-value">{dashboard.metrics.latestImage.quality}</div>
              <div className="metric-foot"><span className="quality-indicator"><i /></span><span>{dashboard.metrics.latestImage.date} · {dashboard.metrics.latestImage.note}</span></div>
              <div className="quality-track"><span style={{ width: `${dashboard.metrics.latestImage.score}%` }} /></div>
            </article>
          </section>

          <section className="analysis-grid" id="map">
            <article className="panel map-panel">
              <div className="panel-heading">
                <div><div className="section-kicker">SPATIAL OVERVIEW</div><h2>Monitoring area</h2><p>Korangi Creek, Karachi <span className="muted-separator">·</span> Sentinel-2 sample comparison</p></div>
                <button className="panel-action" type="button" aria-label="Map options are not available in the pilot" disabled>···</button>
              </div>
              <div className="map-toolbar">
                <div className="map-tabs"><span className="map-tab active">Change map</span><button type="button" className="map-tab" title="Satellite imagery is not connected yet" disabled>Satellite</button></div>
                <div className="layer-switches">
                  <button type="button" onClick={() => toggleLayer('mangroves')} className={`layer-chip ${layers.mangroves ? 'selected' : ''}`}><i className="layer-swatch mangrove-swatch" /> Mangroves</button>
                  <button type="button" onClick={() => toggleLayer('channels')} className={`layer-chip ${layers.channels ? 'selected' : ''}`}><i className="layer-swatch channel-swatch" /> Channels</button>
                  <button type="button" onClick={() => toggleLayer('alerts')} className={`layer-chip ${layers.alerts ? 'selected' : ''}`}><i className="layer-swatch alert-swatch" /> Alerts</button>
                </div>
              </div>
              <CreekMap
                layers={layers}
                selectedAlert={selectedAlert}
                analysisGeojson={analysisGeojson}
              />
              <div className="map-footer">
                <span><i className="legend-dot green" /> Mangrove cover</span>
                <span><i className="legend-line" /> Visible channel</span>
                <span><i className="legend-dot amber" /> Needs review</span>
                {analysisGeojson && (
                  <button type="button" className="map-link" onClick={downloadAnalysisGeojson}>Download GeoJSON <Icon name="download" size={14} /></button>
                )}
                <button type="button" className="map-link" onClick={() => document.getElementById('alerts')?.scrollIntoView({ behavior: 'smooth' })}>View alerts <Icon name="arrow" size={14} /></button>
              </div>
            </article>

            <article className="panel detail-panel">
              <div className="panel-heading detail-heading">
                <div><div className="section-kicker">CHANGE SUMMARY</div><h2>Area over time</h2><p>Estimated mangrove cover <span className="muted-separator">·</span> hectares</p></div>
                <span className="period-select">Jan — Apr 2026</span>
              </div>
              <div className="trend-summary"><strong>{dashboard.metrics.mangroveCover.value} <small>ha</small></strong><span className="trend-change">Illustrative observations</span></div>
              <TrendChart values={dashboard.trend.values} />
              <div className="chart-labels">{dashboard.trend.labels.map((label) => <span key={label}>{label}</span>)}</div>
              <div className="detail-divider" />
              <div className="insight-heading"><span className="insight-icon"><Icon name="layers" size={16} /></span><div><strong>What changed?</strong><small>Comparison summary</small></div></div>
              <div className="insight-row"><span><i className="mini-dot green" /> Mangrove cover</span><strong>{dashboard.comparison.mangrove}</strong></div>
              <div className="insight-row"><span><i className="mini-dot blue" /> Channel visibility</span><strong>{dashboard.comparison.channels}</strong></div>
              <div className="insight-row"><span><i className="mini-dot amber" /> Persistent flags</span><strong>{dashboard.comparison.flags}</strong></div>
              <p className="uncertainty-note">Changes are estimates from sample data. Tides, clouds, and image resolution can affect comparisons.</p>
            </article>
          </section>

          <section className="lower-grid" id="alerts">
            <article className="panel alerts-panel">
              <div className="panel-heading alerts-heading">
                <div><div className="section-kicker">FIELD INVESTIGATION QUEUE</div><h2>Sites to review <span className="heading-count">{dashboard.alerts.length}</span></h2></div>
                <a className="text-link" href="#alerts">All alerts <Icon name="arrow" size={14} /></a>
              </div>
              <div className="alert-table-wrap">
                <table className="alert-table">
                  <thead><tr><th>LOCATION</th><th>OBSERVATION</th><th>FIRST SEEN</th><th>PRIORITY</th><th /></tr></thead>
                  <tbody>
                    {dashboard.alerts.map((alert) => (
                      <tr
                        key={alert.id}
                        className={selectedAlert?.id === alert.id ? 'selected-row' : ''}
                        tabIndex={0}
                        onClick={() => setSelectedAlertId(alert.id)}
                        onKeyDown={(event) => {
                          if (event.key === 'Enter' || event.key === ' ') {
                            event.preventDefault()
                            setSelectedAlertId(alert.id)
                          }
                        }}
                      >
                        <td><span className="table-pin"><Icon name="pin" size={15} /></span><span><strong>{alert.location}</strong><small>{alert.coordinates}</small></span></td>
                        <td><span className="observation-title">{alert.observation}</span><small>{alert.evidence}</small></td>
                        <td className="date-cell">{alert.firstObserved}</td>
                        <td><span className={`priority-badge ${alert.priority.toLowerCase()}`}><i />{alert.priority}</span></td>
                        <td><span className="row-action" aria-hidden="true"><Icon name="chevron" size={17} /></span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </article>

            <article className="panel selected-panel">
              <div className="panel-heading selected-heading"><div><div className="section-kicker">SELECTED OBSERVATION</div><h2>Alert details</h2></div><span className={`priority-badge ${selectedAlert?.priority.toLowerCase()}`}><i />{selectedAlert?.priority}</span></div>
              {selectedAlert && (
                <>
                  <div className="selected-location"><span className="selected-pin"><Icon name="pin" size={17} /></span><div><strong>{selectedAlert.location}</strong><small>{selectedAlert.coordinates}</small></div></div>
                  <p className="selected-description">{selectedAlert.description}</p>
                  <div className="event-timeline">
                    <div className="timeline-item"><span className="timeline-marker channel-marker" /><div><small>CHANNEL CHANGE SUSPECTED</small><strong>{selectedAlert.firstObserved}</strong></div><span className="timeline-status">Observed</span></div>
                    <div className="timeline-item"><span className="timeline-marker forest-marker" /><div><small>NEARBY VEGETATION</small><strong>{selectedAlert.nearbyChange}</strong></div><span className="timeline-status">{selectedAlert.status}</span></div>
                  </div>
                  <div className="confidence-box"><span>Image confidence</span><strong>{selectedAlert.confidence}%</strong><div className="confidence-track"><i style={{ width: `${selectedAlert.confidence}%` }} /></div></div>
                  <button className="investigate-button" type="button" onClick={() => window.alert('This is a sample observation. Field verification is not connected yet.')}>Review observation <Icon name="arrow" size={15} /></button>
                </>
              )}
            </article>
          </section>

          <section className="method-note" id="methodology">
            <div className="method-icon"><Icon name="guide" size={18} /></div>
            <div><strong>Decision support, not a confirmed diagnosis</strong><p>Halophyte flags visible changes for review. Satellite observations alone cannot confirm a water blockage, prove what caused vegetation loss, or replace an on-site inspection.</p></div>
            <span className="demo-watermark">ILLUSTRATIVE DATA</span>
          </section>
          <footer className="page-footer"><span>HALOPHYTE <i>·</i> COASTAL MONITORING PILOT</span><span>Korangi Creek <i>·</i> Data shown is illustrative and not a live analysis</span></footer>
        </div>
      </main>
    </div>
  )
}

export default App
