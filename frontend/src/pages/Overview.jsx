import { useNavigate } from 'react-router-dom'
import { useApi } from '../api/client.js'
import {
  formatDate,
  formatDateShort,
  formatHectares,
  formatNumber,
  formatScore,
  formatTide,
} from '../utils/format.js'
import { EmptyState, ErrorState, LimitationsNote, PriorityBadge, Skeleton } from '../components/UI.jsx'
import MapView from '../components/MapView.jsx'

function TrendChart({ trend }) {
  if (!trend?.length) {
    return (
      <EmptyState
        title="No trend yet"
        description="Usable scene summaries will populate this chart after the pipeline runs."
      />
    )
  }
  const usable = trend.filter((row) => row.usable && row.mangrove_area_ha != null)
  if (!usable.length) {
    return (
      <EmptyState
        title="No usable trend points"
        description="Unusable or cloud-covered scenes are omitted from the trend."
      />
    )
  }

  const values = usable.map((row) => Number(row.mangrove_area_ha))
  const rawMin = Math.min(...values)
  const rawMax = Math.max(...values)
  const pad = Math.max((rawMax - rawMin) * 0.12, 100)
  const min = Math.max(0, rawMin - pad)
  const max = rawMax + pad
  const range = max - min || 1

  const width = 520
  const height = 220
  const left = 64
  const right = 24
  const top = 20
  const bottom = 54
  const plotW = width - left - right
  const plotH = height - top - bottom

  const points = usable.map((row, index) => {
    const val = Number(row.mangrove_area_ha)
    const x = usable.length === 1 ? left + plotW / 2 : left + (index * plotW) / (usable.length - 1)
    const y = top + ((max - val) / range) * plotH
    return { x, y, val, row }
  })

  const ticks = [0, 0.5, 1].map((ratio) => {
    const y = top + ratio * plotH
    const value = max - ratio * range
    return { y, label: `${Math.round(value).toLocaleString('en-US')}` }
  })

  const linePath = points.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p.x} ${p.y}`).join(' ')
  const areaPath = `${linePath} L ${points[points.length - 1].x} ${top + plotH} L ${points[0].x} ${top + plotH} Z`

  return (
    <div className="trend-chart-wrap">
      <svg
        className="trend-chart"
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label="Mapped mangrove area trend across usable scenes with tide heights"
      >
        {ticks.map((tick) => (
          <g key={tick.y}>
            <line x1={left} x2={width - right} y1={tick.y} y2={tick.y} className="chart-grid" />
            <text x={left - 10} y={tick.y + 4} textAnchor="end" className="chart-axis-text">
              {tick.label}
            </text>
          </g>
        ))}

        {points.length > 1 && <path d={areaPath} className="chart-area" />}
        {points.length > 1 && <path d={linePath} className="chart-line" />}

        {points.map((point, index) => (
          <g key={index}>
            <circle cx={point.x} cy={point.y} r="5" className="chart-dot">
              <title>
                {formatDate(point.row.date)}: {formatHectares(point.val)} · Tide{' '}
                {formatTide(point.row.tide_level_m)} · Quality {formatScore(point.row.quality_score)}/100
              </title>
            </circle>
            <text
              x={point.x}
              y={point.y - 12}
              textAnchor="middle"
              className="chart-value-label"
            >
              {formatNumber(point.val, 0)} ha
            </text>
            <text
              x={point.x}
              y={top + plotH + 20}
              textAnchor="middle"
              className="chart-date-label"
            >
              {formatDateShort(point.row.date)}
            </text>
            <text
              x={point.x}
              y={top + plotH + 36}
              textAnchor="middle"
              className="chart-tide-label"
            >
              {point.row.tide_level_m != null ? `Tide ${formatTide(point.row.tide_level_m)}` : 'Tide n/a'}
            </text>
          </g>
        ))}
      </svg>
      <p className="chart-caption">
        Values show mapped mangrove area (hectares) for each Sentinel-2 scene. Notice that higher tide
        levels submerge lower vegetation edges — compare only scenes with similar tide heights (≤ 0.50 m difference).
      </p>
    </div>
  )
}

function ComparabilitySummary({ pairs = [] }) {
  if (!pairs.length) return null
  const seen = new Set()
  const uniquePairs = pairs.filter((pair) => {
    const key = [pair.from, pair.to].sort().join('|')
    if (seen.has(key)) return false
    seen.add(key)
    return true
  })

  return (
    <section className="content-card">
      <div className="card-heading">
        <div>
          <h2>Why aren&apos;t there change alerts yet?</h2>
          <p className="card-subtitle">
            Automated alerts require two scenes taken at similar tide heights (≤ 0.50 m apart) so tidal flooding
            isn&apos;t mistaken for mangrove loss.
          </p>
        </div>
      </div>
      <div className="table-shell compact-table">
        <table>
          <thead>
            <tr>
              <th>Scene pair</th>
              <th>Tide difference</th>
              <th>Status</th>
              <th>Reason</th>
            </tr>
          </thead>
          <tbody>
            {uniquePairs.map((pair) => (
              <tr key={`${pair.from}-${pair.to}`}>
                <td>
                  <strong>{formatDate(pair.from)}</strong> → <strong>{formatDate(pair.to)}</strong>
                </td>
                <td>{pair.tide_diff_m == null ? 'Unavailable' : `${formatNumber(pair.tide_diff_m, 2)} m`}</td>
                <td>
                  <span className={`status-pill ${pair.compatible ? 'tone-good' : 'tone-warn'}`}>
                    {pair.compatible ? 'Compatible' : 'Not comparable'}
                  </span>
                </td>
                <td className="muted-text">
                  {pair.compatible
                    ? 'Safe for change comparison'
                    : pair.reason_if_not || 'Tide difference exceeds 0.50 m.'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

export default function Overview() {
  const navigate = useNavigate()
  const dashboard = useApi('/api/dashboard')
  const alerts = useApi('/api/alerts?page=1&page_size=5')
  const data = dashboard.data
  const pairs = data?.comparison_pairs || []
  const compatibleCount = pairs.filter((pair) => pair.compatible).length
  const qualityScore = data?.mangrove?.quality

  return (
    <main className="page-wrap">
      {dashboard.loading && <Skeleton height={420} label="Loading dashboard" />}
      {dashboard.error && <ErrorState error={dashboard.error} retry={dashboard.retry} />}
      {!dashboard.loading && !dashboard.error && data && (
        <>
          <section className="page-heading">
            <div>
              <div className="eyebrow">KORANGI CREEK · KARACHI</div>
              <h1>Monitoring overview</h1>
              <p>
                Decision-support dashboard tracking mapped mangrove cover, satellite image quality,
                tidal comparability, and field-review alerts.
              </p>
            </div>
            <div className="heading-actions">
              <button type="button" className="secondary-action" onClick={() => navigate('/map')}>
                Open map
              </button>
              <button type="button" className="primary-action" onClick={() => navigate('/experimental')}>
                Experimental GeoTIFF tool
              </button>
            </div>
          </section>

          <section className="workflow-strip" aria-label="How Halophyte works">
            <div className="workflow-step">
              <span className="step-num">1</span>
              <div>
                <strong>Map imagery</strong>
                <small>Classifies Sentinel-2 scenes into mangrove, water, mudflat, and built-up cover.</small>
              </div>
            </div>
            <div className="workflow-step">
              <span className="step-num">2</span>
              <div>
                <strong>Match tides</strong>
                <small>Blocks comparisons when tide height differs by more than 0.50 m.</small>
              </div>
            </div>
            <div className="workflow-step">
              <span className="step-num">3</span>
              <div>
                <strong>Prioritize review</strong>
                <small>Flags persistent changes as inspection alerts for field verification.</small>
              </div>
            </div>
          </section>

          <section className="metric-grid" aria-label="Dashboard metrics">
            <article className="metric-card">
              <span className="metric-label">MANGROVE AREA</span>
              <strong className="metric-value">
                {data.mangrove.area_ha == null ? 'Unavailable' : formatHectares(data.mangrove.area_ha, 1)}
              </strong>
              <small>
                {data.mangrove.delta_ha == null
                  ? 'No tide-compatible baseline yet'
                  : `${formatNumber(data.mangrove.delta_ha, 1)} ha over ${data.mangrove.delta_days ?? '—'} days`}
              </small>
            </article>

            <article className="metric-card">
              <span className="metric-label">TIDAL CHANNELS</span>
              <strong className="metric-value">
                {data.channels.reference_segments == null ? 'Pending' : data.channels.reference_segments}
              </strong>
              <small>Requires reference channel skeleton</small>
            </article>

            <article className="metric-card">
              <span className="metric-label">ALERTS TO REVIEW</span>
              <strong className="metric-value">{data.alerts.needs_review}</strong>
              <small>{data.as_of ? `Latest scene: ${formatDate(data.as_of)}` : 'No processed date yet'}</small>
            </article>

            <article className="metric-card">
              <span className="metric-label">IMAGE QUALITY</span>
              <strong className="metric-value">
                {qualityScore == null ? 'Unavailable' : `${formatScore(qualityScore, 1)} / 100`}
              </strong>
              {qualityScore != null && (
                <div className="quality-track" aria-hidden="true">
                  <span style={{ width: `${Math.min(100, Math.max(0, Number(qualityScore)))}%` }} />
                </div>
              )}
              <small>
                {qualityScore == null
                  ? 'No scene quality score'
                  : Number(qualityScore) >= 90
                    ? 'Very clear (minimal cloud)'
                    : 'Moderate clarity'}
              </small>
            </article>
          </section>

          <section className="overview-grid">
            <article className="content-card trend-card">
              <div className="card-heading">
                <div>
                  <h2>Mangrove area trend</h2>
                  <p className="card-subtitle">Mapped area per usable Sentinel-2 mosaic</p>
                </div>
                <button type="button" className="text-action" onClick={() => navigate('/scenes')}>
                  View scenes →
                </button>
              </div>
              <TrendChart trend={data.trend} />
            </article>

            <article className="content-card compact-map-card">
              <div className="card-heading">
                <div>
                  <h2>Study area map</h2>
                  <p className="card-subtitle">Korangi Creek AOI &amp; mangrove overlay</p>
                </div>
                <button type="button" className="text-action" onClick={() => navigate('/map')}>
                  Full map →
                </button>
              </div>
              <MapView compact />
            </article>
          </section>

          <section className="content-card alerts-summary">
            <div className="card-heading">
              <div>
                <h2>Inspection alerts</h2>
                <p className="card-subtitle">Persistent satellite flags awaiting field review</p>
              </div>
              <button type="button" className="text-action" onClick={() => navigate('/alerts')}>
                View all alerts →
              </button>
            </div>
            {alerts.loading && <Skeleton height={80} />}
            {alerts.error && <ErrorState error={alerts.error} retry={alerts.retry} />}
            {!alerts.loading && !alerts.error && (!alerts.data?.items?.length ? (
              <EmptyState
                title="No inspection alerts generated yet"
                description={
                  data.trend?.length >= 2 && compatibleCount === 0
                    ? 'All current scene pairs differ in tide height by more than 0.50 m, so automated change detection has not written alerts. Acquire tide-matched scenes (or test GeoTIFF pairs in the Experimental tool).'
                    : 'No possible changes have been written to the database yet.'
                }
                action={
                  <button
                    type="button"
                    className="secondary-action"
                    onClick={() => navigate('/experimental')}
                  >
                    Try Experimental GeoTIFF tool
                  </button>
                }
              />
            ) : (
              alerts.data.items.map((alert) => (
                <button
                  type="button"
                  className="alert-summary-row"
                  key={alert.id}
                  onClick={() => navigate(`/alerts/${alert.id}`)}
                >
                  <PriorityBadge priority={alert.priority} />
                  <span>{alert.reason_text || 'Possible change requiring review'}</span>
                </button>
              ))
            ))}
          </section>

          {pairs.length > 0 && compatibleCount === 0 && <ComparabilitySummary pairs={pairs} />}

          <LimitationsNote items={data.limitations} />
        </>
      )}
    </main>
  )
}
