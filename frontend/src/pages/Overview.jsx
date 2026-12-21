import { useNavigate } from 'react-router-dom'
import { useApi } from '../api/client.js'
import { EmptyState, ErrorState, LimitationsNote, Skeleton, PriorityBadge } from '../components/UI.jsx'
import MapView from '../components/MapView.jsx'

function TrendChart({ trend }) {
  if (!trend?.length) return <EmptyState title="No trend yet" description="Usable scene summaries will create this trend." />
  const usable = trend.filter((row) => row.usable && row.mangrove_area_ha != null)
  if (!usable.length) return <EmptyState title="No usable trend points" description="Unusable or incomplete scenes are omitted." />
  const values = usable.map((row) => row.mangrove_area_ha)
  const min = Math.min(...values)
  const max = Math.max(...values)
  const range = max - min || 1
  const points = values.map((value, index) => {
    const x = 8 + (index * 284) / Math.max(usable.length - 1, 1)
    const y = 27 + ((max - value) / range) * 62
    return { x, y, value, row: usable[index] }
  })
  return (
    <svg className="trend-chart" viewBox="0 0 300 130" role="img" aria-label="Mangrove area trend">
      {[24, 54, 84, 114].map((y) => <line key={y} x1="8" x2="292" y1={y} y2={y} className="chart-grid" />)}
      <polyline points={points.map((point) => `${point.x},${point.y}`).join(' ')} className="chart-line" />
      {points.map((point, index) => (
        <circle key={index} cx={point.x} cy={point.y} r="3" className="chart-dot">
          <title>{point.row.date}: {point.value} ha; tide {point.row.tide_level_m ?? 'unavailable'} m; quality {point.row.quality_score ?? 'unavailable'}</title>
        </circle>
      ))}
    </svg>
  )
}

export default function Overview() {
  const navigate = useNavigate()
  const dashboard = useApi('/api/dashboard')
  const alerts = useApi('/api/alerts?page=1&page_size=3')
  const data = dashboard.data

  return (
    <main className="overview-shell">
      {dashboard.loading && <Skeleton height={420} label="Loading dashboard" />}
      {dashboard.error && <ErrorState error={dashboard.error} retry={dashboard.retry} />}
      {!dashboard.loading && !dashboard.error && data && (
        <>
          {data.data_mode === 'demo' && <div className="demo-banner">Demo data — these rows are synthetic and not processed observations.</div>}
          <div className="overview-heading">
            <div>
              <div className="eyebrow">KORANGI CREEK · KARACHI</div>
              <h1>Monitoring overview</h1>
            </div>
            <button type="button" className="secondary-action" onClick={() => navigate('/experimental')}>Experimental analysis</button>
          </div>

          <section className="metric-grid" aria-label="Dashboard metrics">
            <article className="metric-card">
              <span>Mangrove area</span>
              <strong>{data.mangrove.area_ha == null ? 'Unavailable' : `${data.mangrove.area_ha} ha`}</strong>
              <small>{data.mangrove.delta_ha == null ? 'No verified baseline' : `${data.mangrove.delta_ha} ha / ${data.mangrove.delta_days ?? '—'} days`}</small>
            </article>
            <article className="metric-card">
              <span>Mapped segments</span>
              <strong>{data.channels.reference_segments == null ? 'Unavailable' : data.channels.reference_segments}</strong>
              <small>Reference segments</small>
            </article>
            <article className="metric-card">
              <span>Needs review</span>
              <strong>{data.alerts.needs_review}</strong>
              <small>{data.as_of ? `As of ${data.as_of}` : 'No processed date'}</small>
            </article>
            <article className="metric-card">
              <span>Image quality</span>
              <strong>{data.mangrove.quality == null ? 'Unavailable' : data.mangrove.quality}</strong>
              <small>Latest scene quality</small>
            </article>
          </section>

          <section className="overview-grid">
            <article className="content-card trend-card">
              <h2>Mangrove area trend</h2>
              <TrendChart trend={data.trend} />
            </article>
            <article className="content-card compact-map-card">
              <h2>Map</h2>
              <MapView compact />
            </article>
          </section>

          <section className="content-card alerts-summary">
            <div className="card-heading">
              <h2>Inspection alerts</h2>
              <button type="button" className="text-action" onClick={() => navigate('/alerts')}>View all</button>
            </div>
            {alerts.loading && <Skeleton height={80} />}
            {alerts.error && <ErrorState error={alerts.error} retry={alerts.retry} />}
            {!alerts.loading && !alerts.error && (!alerts.data?.items?.length
              ? <EmptyState title="No alerts yet" description="No possible changes have been written to the database." />
              : alerts.data.items.map((alert) => (
                  <button type="button" className="alert-summary-row" key={alert.id} onClick={() => navigate(`/alerts/${alert.id}`)}>
                    <PriorityBadge priority={alert.priority} />
                    <span>{alert.reason_text || 'Possible change requiring review'}</span>
                  </button>
                ))
            )}
          </section>
          <LimitationsNote items={data.limitations} />
        </>
      )}
    </main>
  )
}
