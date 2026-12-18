import { useEffect, useState } from 'react'

export default function AlertsPage() {
  const [data, setData] = useState({ items: [], data_mode: 'demo' })
  const [error, setError] = useState('')

  useEffect(() => {
    fetch('/api/alerts')
      .then((response) => {
        if (!response.ok) throw new Error(`Alerts API returned ${response.status}`)
        return response.json()
      })
      .then(setData)
      .catch((caught) => setError(caught.message))
  }, [])

  return (
    <main className="page-wrap">
      <section className="page-heading">
        <div>
          <div className="eyebrow">KORANGI CREEK · KARACHI</div>
          <h1>Inspection alerts</h1>
          <p>Possible changes for review, never confirmed diagnoses.</p>
        </div>
        <span className="data-badge">{String(data.data_mode).toUpperCase()}</span>
      </section>
      {error && <div className="notice error">{error}</div>}
      <div className="alert-grid">
        {data.items.map((alert, index) => (
          <article className="alert-card" key={index}>
            <span className={`priority priority-${String(alert.priority).toLowerCase()}`}>
              {alert.priority}
            </span>
            <h2>{alert.reason_text || 'Possible change requiring review'}</h2>
            <p>{alert.evidence?.relationship?.explanation || 'No real evidence is currently processed.'}</p>
            <small>Confidence: {alert.confidence == null ? 'Unavailable' : `${Math.round(alert.confidence * 100)}%`}</small>
          </article>
        ))}
        {data.items.length === 0 && <p>No processed alerts are available.</p>}
      </div>
    </main>
  )
}
