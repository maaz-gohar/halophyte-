import { useState } from 'react'
import { apiFetch } from '../api/client.js'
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
      <section className="page-heading"><div><div className="eyebrow">LOCAL TOOL</div><h1>Experimental GeoTIFF analysis</h1></div></section>
      <div className="experimental-banner" role="alert">
        Experimental analysis only. It does not write to the database or change dashboard figures. Field verification is recommended.
      </div>
      {error && <ErrorState error={error} />}
      <form className="content-card analysis-field-grid" onSubmit={submit}>
        <label>Baseline GeoTIFF<input name="baseline" type="file" accept=".tif,.tiff" onChange={(event) => setBaseline(event.target.files[0] || null)} /></label>
        <label>Current GeoTIFF<input name="current" type="file" accept=".tif,.tiff" onChange={(event) => setCurrent(event.target.files[0] || null)} /></label>
        <label>Baseline date<input name="baseline_date" type="date" defaultValue="2025-01-20" /></label>
        <label>Current date<input name="current_date" type="date" defaultValue="2025-12-08" /></label>
        <label>Minimum change (ha)<input name="minimum_change_ha" type="number" min="0.001" step="0.001" defaultValue="0.1" /></label>
        <button type="submit" className="primary-action" disabled={running}>{running ? 'Running…' : 'Run experimental analysis'}</button>
      </form>
      {result && <section className="content-card"><h2>Result</h2><pre>{JSON.stringify(result, null, 2)}</pre></section>}
    </main>
  )
}
