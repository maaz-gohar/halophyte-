import { useState } from 'react'
import { apiFetch } from '../api/client.js'

export default function ExportPage() {
  const [alertId, setAlertId] = useState('')
  const [status, setStatus] = useState('')
  const [error, setError] = useState('')

  const download = async (what, format) => {
    setError('')
    setStatus(`Downloading ${what} (${format.toUpperCase()})…`)
    try {
      const response = await apiFetch(`/api/export?what=${what}&format=${format}`)
      const isResponse = response && typeof response.blob === 'function'
      const blob = isResponse
        ? await response.blob()
        : new Blob([JSON.stringify(response, null, 2)], { type: 'application/geo+json' })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `halophyte-${what}.${format === 'geojson' ? 'geojson' : 'csv'}`
      link.click()
      URL.revokeObjectURL(url)
      setStatus(`Downloaded halophyte-${what}.${format === 'geojson' ? 'geojson' : 'csv'}.`)
    } catch (caught) {
      setStatus('')
      setError(caught?.detail || caught?.message || 'Export failed.')
    }
  }

  const report = async (event) => {
    event.preventDefault()
    if (!alertId.trim()) return
    setError('')
    setStatus('Generating alert PDF report…')
    try {
      const response = await apiFetch(`/api/export/report.pdf?alert_id=${encodeURIComponent(alertId.trim())}`)
      const blob = await response.blob()
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `halophyte-alert-${alertId.trim()}.pdf`
      link.click()
      URL.revokeObjectURL(url)
      setStatus(`Downloaded PDF report for alert ${alertId.trim()}.`)
    } catch (caught) {
      setStatus('')
      setError(caught?.detail || caught?.message || 'PDF report generation failed.')
    }
  }

  const datasets = [
    {
      what: 'scenes',
      title: 'Scene archive',
      desc: 'Acquisition dates, cloud cover, quality scores, and estimated tide heights.',
    },
    {
      what: 'alerts',
      title: 'Inspection alerts',
      desc: 'Priority flags, confidence scores, review statuses, and evidence summaries.',
    },
    {
      what: 'changes',
      title: 'Persistent changes',
      desc: 'Detected change polygons with observation counts and persistence metadata.',
    },
  ]

  return (
    <main className="page-wrap">
      <section className="page-heading">
        <div>
          <div className="eyebrow">DATA DOWNLOAD</div>
          <h1>Export records</h1>
          <p>Download current database tables as CSV spreadsheets, GeoJSON map layers, or PDF alert briefs.</p>
        </div>
      </section>

      {status && <div className="notice success" role="status">{status}</div>}
      {error && <div className="notice error" role="alert">{error}</div>}

      <section className="content-grid">
        {datasets.map((item) => (
          <article className="content-card export-item-card" key={item.what}>
            <h2>{item.title}</h2>
            <p>{item.desc}</p>
            <div className="button-row">
              <button type="button" className="primary-action" onClick={() => download(item.what, 'csv')}>
                CSV
              </button>
              <button type="button" className="secondary-action" onClick={() => download(item.what, 'geojson')}>
                GeoJSON
              </button>
            </div>
          </article>
        ))}
      </section>

      <section className="content-card">
        <h2>Single alert PDF report</h2>
        <p className="card-subtitle">Enter an alert UUID from the Change alerts page to generate a printable field brief.</p>
        <form className="inline-form" onSubmit={report}>
          <input
            type="text"
            value={alertId}
            onChange={(event) => setAlertId(event.target.value)}
            placeholder="Paste alert ID…"
            aria-label="Alert ID"
          />
          <button type="submit" className="primary-action" disabled={!alertId.trim()}>
            Generate PDF
          </button>
        </form>
      </section>
    </main>
  )
}
