import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useApi } from '../api/client.js'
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

  const items = useMemo(() => {
    const copy = [...(alerts.data?.items || [])]
    if (sort === 'confidence') copy.sort((a, b) => (b.confidence ?? -1) - (a.confidence ?? -1))
    if (sort === 'newest') copy.sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)))
    return copy
  }, [alerts.data, sort])

  return (
    <main className="page-wrap">
      <section className="page-heading">
        <div><div className="eyebrow">KORANGI CREEK · KARACHI</div><h1>Inspection alerts</h1><p>Possible changes for field review.</p></div>
      </section>
      <div className="filter-bar">
        <label>Priority<select value={priority} onChange={(event) => { setPriority(event.target.value); setPage(1) }}><option value="">All</option><option>HIGH</option><option>REVIEW</option><option>LOW</option></select></label>
        <label>Status<select value={status} onChange={(event) => { setStatus(event.target.value); setPage(1) }}><option value="">All</option><option>needs_review</option><option>confirmed</option><option>dismissed</option><option>monitoring</option></select></label>
        <label>From<input type="date" value={from} onChange={(event) => setFrom(event.target.value)} /></label>
        <label>To<input type="date" value={to} onChange={(event) => setTo(event.target.value)} /></label>
        <label>Search<input type="search" value={q} onChange={(event) => { setQ(event.target.value); setPage(1) }} placeholder="Reason or site" /></label>
        <label>Sort<select value={sort} onChange={(event) => setSort(event.target.value)}><option value="confidence">Confidence</option><option value="newest">Newest</option></select></label>
      </div>
      {alerts.loading && <Skeleton height={180} />}
      {alerts.error && <ErrorState error={alerts.error} retry={alerts.retry} />}
      {!alerts.loading && !alerts.error && (!items.length
        ? <EmptyState title="No alerts match" description="No database alerts match these filters. The pipeline may not have produced changes yet." />
        : <div className="alert-grid">{items.map((alert) => (
            <button type="button" className="alert-card alert-card-button" key={alert.id} onClick={() => navigate(`/alerts/${alert.id}`)}>
              <PriorityBadge priority={alert.priority} />
              <h2>{alert.reason_text || 'Possible change requiring review'}</h2>
              <p>Confidence: {alert.confidence == null ? 'Unavailable' : `${alert.confidence}%`}</p>
              <small>Status: {alert.status}</small>
            </button>
          ))}</div>
      )}
      {!alerts.loading && alerts.data?.total > 20 && (
        <div className="pagination">
          <button type="button" disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</button>
          <span>Page {page}</span>
          <button type="button" disabled={page * 20 >= alerts.data.total} onClick={() => setPage(page + 1)}>Next</button>
        </div>
      )}
    </main>
  )
}
