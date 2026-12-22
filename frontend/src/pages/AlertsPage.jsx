import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useApi } from '../api/client.js'
import { formatStatus } from '../utils/format.js'
import { EmptyState, ErrorState, PriorityBadge, Skeleton } from '../components/UI.jsx'

export default function AlertsPage() {
  const navigate = useNavigate()
  const [priority, setPriority] = useState('')
  const [status, setStatus] = useState('')
  const [from, setFrom] = useState('')
  const [to, setTo] = useState('')
  const [q, setQ] = useState('')
  const [page, setPage] = useState(1)
  const [sort, setSort] = useState('confidence')

  const params = new URLSearchParams({ page: String(page), page_size: '20' })
  if (priority) params.set('priority', priority)
  if (status) params.set('status', status)
  if (from) params.set('from', from)
  if (to) params.set('to', to)
  if (q) params.set('q', q)
  const alerts = useApi(`/api/alerts?${params}`)
  const hasFilters = Boolean(priority || status || from || to || q)

  const items = useMemo(() => {
    const copy = [...(alerts.data?.items || [])]
    if (sort === 'confidence') copy.sort((a, b) => (b.confidence ?? -1) - (a.confidence ?? -1))
    if (sort === 'newest') copy.sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)))
    return copy
  }, [alerts.data, sort])

  const clearFilters = () => {
    setPriority('')
    setStatus('')
    setFrom('')
    setTo('')
    setQ('')
    setPage(1)
  }

  return (
    <main className="page-wrap">
      <section className="page-heading">
        <div>
          <div className="eyebrow">FIELD-REVIEW QUEUE · KORANGI CREEK</div>
          <h1>Inspection alerts</h1>
          <p>
            Possible mangrove or channel changes detected persistently across tide-compatible satellite
            scenes. Click any alert to view evidence, update status, or add field notes.
          </p>
        </div>
      </section>

      <div className="filter-bar">
        <label>
          Priority
          <select value={priority} onChange={(event) => { setPriority(event.target.value); setPage(1) }}>
            <option value="">All priorities</option>
            <option value="HIGH">High</option>
            <option value="REVIEW">Review</option>
            <option value="LOW">Low</option>
          </select>
        </label>
        <label>
          Status
          <select value={status} onChange={(event) => { setStatus(event.target.value); setPage(1) }}>
            <option value="">All statuses</option>
            <option value="needs_review">Needs review</option>
            <option value="monitoring">Monitoring</option>
            <option value="confirmed">Confirmed</option>
            <option value="dismissed">Dismissed</option>
          </select>
        </label>
        <label>
          From
          <input type="date" value={from} onChange={(event) => setFrom(event.target.value)} />
        </label>
        <label>
          To
          <input type="date" value={to} onChange={(event) => setTo(event.target.value)} />
        </label>
        <label className="filter-search">
          Search
          <input
            type="search"
            value={q}
            onChange={(event) => { setQ(event.target.value); setPage(1) }}
            placeholder="Reason or site ID…"
          />
        </label>
        <label>
          Sort by
          <select value={sort} onChange={(event) => setSort(event.target.value)}>
            <option value="confidence">Highest confidence</option>
            <option value="newest">Newest first</option>
          </select>
        </label>
        {hasFilters && (
          <button type="button" className="secondary-action filter-reset" onClick={clearFilters}>
            Reset
          </button>
        )}
      </div>

      {alerts.loading && <Skeleton height={180} />}
      {alerts.error && <ErrorState error={alerts.error} retry={alerts.retry} />}
      {!alerts.loading && !alerts.error && (!items.length ? (
        <EmptyState
          title={hasFilters ? 'No alerts match your filters' : 'No inspection alerts yet'}
          description={
            hasFilters
              ? 'Try clearing your filters to view all alerts in the database.'
              : 'No change alerts have been generated yet. Automated alerts are intentionally withheld when available scenes differ in tide height by more than 0.50 m, to avoid false alarms. To run a local test comparison right now, use the Experimental GeoTIFF tool.'
          }
          action={
            <div className="button-row">
              {hasFilters && (
                <button type="button" className="secondary-action" onClick={clearFilters}>
                  Clear filters
                </button>
              )}
              <button type="button" className="primary-action" onClick={() => navigate('/experimental')}>
                Open Experimental tool
              </button>
              <button type="button" className="secondary-action" onClick={() => navigate('/scenes')}>
                Check scene tide levels
              </button>
            </div>
          }
        />
      ) : (
        <div className="alert-grid">
          {items.map((alert) => (
            <button
              type="button"
              className="alert-card alert-card-button"
              key={alert.id}
              onClick={() => navigate(`/alerts/${alert.id}`)}
            >
              <div className="alert-card-top">
                <PriorityBadge priority={alert.priority} />
                <span className="status-pill tone-neutral">{formatStatus(alert.status)}</span>
              </div>
              <h2>{alert.reason_text || 'Possible change requiring review'}</h2>
              <p className="muted-text">
                Site: <strong>{alert.site_id || 'Unknown'}</strong> · Confidence:{' '}
                <strong>{alert.confidence == null ? 'Unavailable' : `${alert.confidence}%`}</strong>
              </p>
            </button>
          ))}
        </div>
      ))}

      {!alerts.loading && alerts.data?.total > 20 && (
        <div className="pagination">
          <button type="button" className="secondary-action" disabled={page === 1} onClick={() => setPage(page - 1)}>
            Previous
          </button>
          <span>Page {page}</span>
          <button
            type="button"
            className="secondary-action"
            disabled={page * 20 >= alerts.data.total}
            onClick={() => setPage(page + 1)}
          >
            Next
          </button>
        </div>
      )}
    </main>
  )
}
