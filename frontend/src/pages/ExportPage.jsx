import { apiFetch } from '../api/client.js'

export default function ExportPage() {
  const download = async (what, format) => {
    const response = await apiFetch(`/api/export?what=${what}&format=${format}`)
    const blob = await response.blob()
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `halophyte-${what}.${format === 'geojson' ? 'geojson' : 'csv'}`
    link.click()
    URL.revokeObjectURL(url)
  }
  const report = async () => {
    const id = window.prompt('Alert ID')
    if (!id) return
    const response = await apiFetch(`/api/export/report.pdf?alert_id=${encodeURIComponent(id)}`)
    const blob = await response.blob()
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `halophyte-alert-${id}.pdf`
    link.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="standalone-page">
      <header className="standalone-heading"><div><div className="eyebrow">DATA DOWNLOAD</div><h1>Export</h1><p>Download available database records.</p></div></header>
      {['scenes', 'alerts', 'changes'].map((what) => (
        <section className="content-card export-card" key={what}>
          <h2>{what[0].toUpperCase() + what.slice(1)}</h2>
          <div className="button-row">
            <button type="button" className="primary-action" onClick={() => download(what, 'csv')}>Download CSV</button>
            <button type="button" className="secondary-action" onClick={() => download(what, 'geojson')}>Download GeoJSON</button>
          </div>
        </section>
      ))}
      <section className="content-card export-card"><h2>Alert PDF report</h2><button type="button" className="primary-action" onClick={report}>Generate report PDF</button></section>
    </div>
  )
}
