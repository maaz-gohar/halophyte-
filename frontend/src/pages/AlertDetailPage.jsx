import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { apiFetch, useApi } from '../api/client.js'
import { formatStatus } from '../utils/format.js'
import MapView from '../components/MapView.jsx'
import { ErrorState, PriorityBadge, Skeleton } from '../components/UI.jsx'

export default function AlertDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const detail = useApi(`/api/alerts/${id}`)
  const [key, setKey] = useState(() => sessionStorage.getItem('HALOPHYTE_ADMIN_KEY') || '')
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [notice, setNotice] = useState('')
  const [noticeTone, setNoticeTone] = useState('info')
  const [noteText, setNoteText] = useState('')

  const saveKey = (event) => {
    event.preventDefault()
    sessionStorage.setItem('HALOPHYTE_ADMIN_KEY', key)
    setSettingsOpen(false)
  }

  const write = async (method, path, body) => {
    setNotice('')
    try {
      await apiFetch(path, {
        method,
        headers: { 'Content-Type': 'application/json', 'X-API-Key': key },
        body: JSON.stringify(body),
      })
      detail.retry()
      setNoticeTone('success')
      setNotice('Update saved.')
    } catch (error) {
      setNoticeTone('error')
      if (error.status === 401) setNotice('Enter a valid admin key in Settings.')
      else if (error.status === 403) setNotice('Writes are disabled because READ_ONLY is enabled on the API.')
      else setNotice(error.detail || error.message)
    }
  }

  if (detail.loading) return <main className="page-wrap"><Skeleton height={300} /></main>
  if (detail.error) return <main className="page-wrap"><ErrorState error={detail.error} retry={detail.retry} /></main>

  const alert = detail.data
  const breakdown = alert.confidence_breakdown || {}

  return (
    <main className="page-wrap">
      {settingsOpen && (
        <div
          className="modal-backdrop"
          role="presentation"
          onMouseDown={(event) => event.target === event.currentTarget && setSettingsOpen(false)}
        >
          <form className="modal-card" onSubmit={saveKey}>
            <div className="modal-heading">
              <div>
                <div className="eyebrow">ACCESS</div>
                <h2>Admin API key</h2>
              </div>
              <button type="button" className="modal-close" onClick={() => setSettingsOpen(false)}>×</button>
            </div>
            <p className="modal-description">
              Required to change alert status or post field notes. Stored in `sessionStorage` for this browser tab only.
            </p>
            <input
              className="text-input"
              type="password"
              value={key}
              onChange={(event) => setKey(event.target.value)}
              aria-label="Admin API key"
              placeholder="Enter ADMIN_API_KEY…"
            />
            <div className="modal-actions">
              <button type="button" className="secondary-action" onClick={() => setSettingsOpen(false)}>Cancel</button>
              <button type="submit" className="primary-action">Save key</button>
            </div>
          </form>
        </div>
      )}

      <section className="page-heading">
        <div>
          <button type="button" className="text-action back-link" onClick={() => navigate('/alerts')}>
            ← Back to alerts
          </button>
          <div className="eyebrow">ALERT {alert.site_id || alert.id}</div>
          <h1>{alert.reason_text || 'Possible change requiring review'}</h1>
        </div>
        <button type="button" className="secondary-action" onClick={() => setSettingsOpen(true)}>
          {key ? 'Admin key set' : 'Set admin key'}
        </button>
      </section>

      {notice && <div className={`notice ${noticeTone}`} role="status">{notice}</div>}

      <div className="detail-grid">
        <article className="content-card">
          <div className="alert-card-top">
            <PriorityBadge priority={alert.priority} />
            <span className="status-pill tone-neutral">{formatStatus(alert.status)}</span>
          </div>
          <p className="detail-meta">
            Confidence: <strong>{alert.confidence == null ? 'Unavailable' : `${alert.confidence}%`}</strong>
          </p>
          <h2>Confidence breakdown</h2>
          {Object.entries(breakdown).length ? (
            Object.entries(breakdown).map(([name, value]) => (
              <div className="confidence-row" key={name}>
                <span>{name.replaceAll('_', ' ')}: <strong>{value}%</strong></span>
                <meter min="0" max="100" value={Number(value) || 0} />
              </div>
            ))
          ) : (
            <p className="muted-text">No component breakdown is stored for this alert.</p>
          )}
        </article>

        <article className="content-card">
          <h2>Supporting evidence</h2>
          {Array.isArray(alert.evidence) && alert.evidence.length ? (
            <ul className="evidence-list">
              {alert.evidence.map((item, index) => (
                <li key={index}>{typeof item === 'object' ? JSON.stringify(item) : String(item)}</li>
              ))}
            </ul>
          ) : (
            <p className="muted-text">No evidence records are attached to this alert.</p>
          )}
        </article>

        <article className="content-card detail-wide">
          <h2>Timeline</h2>
          {alert.timeline?.length ? (
            <ol className="timeline-list">
              {alert.timeline.map((event, index) => (
                <li key={index}><strong>{event.date}:</strong> {event.event}</li>
              ))}
            </ol>
          ) : (
            <p className="muted-text">No timeline events are recorded yet.</p>
          )}
        </article>

        <article className="content-card detail-wide">
          <h2>Study area location</h2>
          <MapView compact />
        </article>
      </div>

      <section className="content-card">
        <h2>Update review status</h2>
        {!key && <p className="notice info">Set an admin key first to modify statuses or add field notes.</p>}
        <div className="button-row">
          {['needs_review', 'monitoring', 'confirmed', 'dismissed'].map((status) => (
            <button
              type="button"
              key={status}
              className={alert.status === status ? 'primary-action' : 'secondary-action'}
              disabled={!key}
              onClick={() => write('PATCH', `/api/alerts/${id}`, { status })}
            >
              {formatStatus(status)}
            </button>
          ))}
        </div>
      </section>

      <section className="content-card">
        <h2>Field notes</h2>
        {alert.notes?.length ? (
          <div className="notes-list">
            {alert.notes.map((note) => (
              <p key={note.id} className="note-item">
                <strong>{note.author || 'Researcher'}:</strong> {note.note}
              </p>
            ))}
          </div>
        ) : (
          <p className="muted-text">No notes recorded yet.</p>
        )}
        <form
          className="note-form"
          onSubmit={(event) => {
            event.preventDefault()
            write('POST', `/api/alerts/${id}/notes`, { text: noteText, author: 'browser user' })
            setNoteText('')
          }}
        >
          <textarea
            value={noteText}
            onChange={(event) => setNoteText(event.target.value)}
            disabled={!key}
            aria-label="Note text"
            placeholder="Record field observations, GPS points, or tide state…"
            rows={3}
          />
          <button type="submit" disabled={!key || !noteText.trim()} className="primary-action">
            Add note
          </button>
        </form>
      </section>
    </main>
  )
}
