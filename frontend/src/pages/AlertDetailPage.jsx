import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { apiFetch, useApi } from '../api/client.js'
import MapView from '../components/MapView.jsx'
import { ErrorState, PriorityBadge, Skeleton } from '../components/UI.jsx'

export default function AlertDetailPage() {
  const { id } = useParams()
  const detail = useApi(`/api/alerts/${id}`)
  const [key, setKey] = useState(() => sessionStorage.getItem('HALOPHYTE_ADMIN_KEY') || '')
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [notice, setNotice] = useState('')
  const [noteText, setNoteText] = useState('')

  const saveKey = (event) => {
    event.preventDefault()
    sessionStorage.setItem('HALOPHYTE_ADMIN_KEY', key)
    setSettingsOpen(false)
  }

  const write = async (method, path, body) => {
    setNotice('')
    try {
      await apiFetch(path, { method, headers: { 'Content-Type': 'application/json', 'X-API-Key': key }, body: JSON.stringify(body) })
      detail.retry()
      setNotice('Update saved')
    } catch (error) {
      if (error.status === 401) setNotice('Enter a valid admin key in Settings.')
      else if (error.status === 403) setNotice('Writes are disabled because READ_ONLY is enabled.')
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
        <div className="analysis-modal-backdrop">
          <form className="analysis-modal" onSubmit={saveKey}>
            <h2>Admin key</h2>
            <p>Stored in sessionStorage only for this browser session.</p>
            <input type="password" value={key} onChange={(event) => setKey(event.target.value)} aria-label="Admin API key" />
            <button type="submit" className="primary-action">Save</button>
            <button type="button" className="secondary-action" onClick={() => setSettingsOpen(false)}>Cancel</button>
          </form>
        </div>
      )}
      <section className="page-heading">
        <div><div className="eyebrow">Alert {alert.id}</div><h1>{alert.reason_text || 'Possible change'}</h1></div>
        <button type="button" className="secondary-action" onClick={() => setSettingsOpen(true)}>Settings</button>
      </section>
      {notice && <div className="notice" role="status">{notice}</div>}
      <div className="detail-grid">
        <article className="content-card">
          <PriorityBadge priority={alert.priority} />
          <p>Status: {alert.status}</p>
          <p>Confidence: {alert.confidence == null ? 'Unavailable' : `${alert.confidence}%`}</p>
          <h2>Confidence breakdown</h2>
          {Object.entries(breakdown).length ? Object.entries(breakdown).map(([name, value]) => (
            <label className="confidence-row" key={name}>{name}<meter min="0" max="100" value={Number(value) || 0} /></label>
          )) : <p>No confidence components are available.</p>}
        </article>
        <article className="content-card">
          <h2>Evidence</h2>
          {Array.isArray(alert.evidence) && alert.evidence.length ? (
            <table><tbody>{alert.evidence.map((item, index) => <tr key={index}><td>{typeof item === 'object' ? JSON.stringify(item) : item}</td></tr>)}</tbody></table>
          ) : <p>No evidence records are available.</p>}
        </article>
        <article className="content-card detail-wide">
          <h2>Timeline</h2>
          {alert.timeline?.length ? <ol>{alert.timeline.map((event, index) => <li key={index}>{event.date}: {event.event}</li>)}</ol> : <p>No timeline events are available.</p>}
        </article>
        <article className="content-card detail-wide"><h2>Location</h2><MapView compact /></article>
      </div>
      <section className="content-card">
        <h2>Status</h2>
        {!key && <p className="notice">Admin key required. Open Settings to configure it.</p>}
        <div className="button-row">{['needs_review', 'confirmed', 'dismissed', 'monitoring'].map((status) => (
          <button type="button" key={status} disabled={!key} onClick={() => write('PATCH', `/api/alerts/${id}`, { status })}>{status}</button>
        ))}</div>
      </section>
      <section className="content-card">
        <h2>Notes</h2>
        {alert.notes?.length ? alert.notes.map((note) => <p key={note.id}><strong>{note.author || 'Unknown'}:</strong> {note.note}</p>) : <p>No notes.</p>}
        <form onSubmit={(event) => { event.prevent(); write('POST', `/api/alerts/${id}/notes`, { text: noteText, author: 'browser user' }); setNoteText('') }}>
          <textarea value={noteText} onChange={(event) => setNoteText(event.target.value)} disabled={!key} aria-label="Note text" />
          <button type="submit" disabled={!key || !noteText.trim()} className="primary-action">Add note</button>
        </form>
      </section>
    </main>
  )
}
