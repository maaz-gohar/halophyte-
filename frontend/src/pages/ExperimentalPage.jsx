import { useState } from 'react'
import { apiFetch } from '../api/client.js'
import { formatNumber } from '../utils/format.js'
import { ErrorState } from '../components/UI.jsx'

export default function ExperimentalPage() {
  const [baseline, setBaseline] = useState(null)
  const [current, setCurrent] = useState(null)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [running, setRunning] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    setRunning(true)
    setError(null)
    setResult(null)
    const form = new FormData()
    if (baseline) form.set('baseline', baseline)
    if (current) form.set('current', current)
    form.set('baseline_date', event.currentTarget.elements.baseline_date.value)
    form.set('current_date', event.currentTarget.elements.current_date.value)
    form.set('minimum_change_ha', event.currentTarget.elements.minimum_change_ha.value)
    try {
      setResult(await apiFetch('/api/experimental/analysis', { method: 'POST', body: form }))
    } catch (caught) {
      setError(caught)
    } finally {
      setRunning(false)
    }
  }

  return (
    <main className="page-wrap">
      <section className="page-heading">
        <div>
          <div className="eyebrow">LOCAL SANDBOX TOOL</div>
          <h1>Experimental GeoTIFF analysis</h1>
          <p>
            Compare two multi-band GeoTIFF rasters (`.tif` / `.tiff`) on demand without changing the
            main monitoring database or dashboard figures.
          </p>
        </div>
      </section>

      <div className="notice warning" role="note">
        <strong>Experimental &amp; isolated:</strong> Results are for exploratory testing only. They are
        not saved to the database, do not account for tide differences automatically, and require field
        verification. If you leave file inputs empty, the backend uses its default local GeoTIFFs if present.
      </div>

      {error && <ErrorState error={error} />}

      <form className="content-card experimental-form" onSubmit={submit}>
        <div className="form-grid-2">
          <label className="form-field">
            <span>Baseline GeoTIFF (.tif / .tiff)</span>
            <input
              name="baseline"
              type="file"
              accept=".tif,.tiff"
              onChange={(event) => setBaseline(event.target.files[0] || null)}
            />
            <small className="muted-text">
              {baseline ? `Selected: ${baseline.name}` : 'Optional — falls back to default local baseline raster'}
            </small>
          </label>

          <label className="form-field">
            <span>Current GeoTIFF (.tif / .tiff)</span>
            <input
              name="current"
              type="file"
              accept=".tif,.tiff"
              onChange={(event) => setCurrent(event.target.files[0] || null)}
            />
            <small className="muted-text">
              {current ? `Selected: ${current.name}` : 'Optional — falls back to default local current raster'}
            </small>
          </label>

          <label className="form-field">
            <span>Baseline date</span>
            <input name="baseline_date" type="date" defaultValue="2025-03-08" />
          </label>

          <label className="form-field">
            <span>Current date</span>
            <input name="current_date" type="date" defaultValue="2025-04-27" />
          </label>

          <label className="form-field">
            <span>Minimum change patch (ha)</span>
            <input
              name="minimum_change_ha"
              type="number"
              min="0.001"
              step="0.001"
              defaultValue="0.1"
            />
            <small className="muted-text">Ignores tiny isolated patches below this threshold.</small>
          </label>
        </div>

        <div className="form-actions">
          <button type="submit" className="primary-action" disabled={running}>
            {running ? 'Running analysis…' : 'Run experimental analysis'}
          </button>
        </div>
      </form>

      {result && (
        <section className="content-card">
          <div className="card-heading">
            <h2>Experimental result</h2>
            <span className="status-pill tone-warn">Not saved to DB</span>
          </div>
          {result.summary && (
            <div className="mini-stat-grid">
              {Object.entries(result.summary).map(([key, value]) => (
                <div className="mini-stat" key={key}>
                  <span>{key.replaceAll('_', ' ')}</span>
                  <strong>{typeof value === 'number' ? formatNumber(value, 2) : String(value)}</strong>
                </div>
              ))}
            </div>
          )}
          <details className="raw-json-details" open={!result.summary}>
            <summary>Inspect raw JSON output</summary>
            <pre>{JSON.stringify(result, null, 2)}</pre>
          </details>
        </section>
      )}
    </main>
  )
}
