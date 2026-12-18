export default function ExportPage() {
  const downloadCsv = async () => {
    const response = await fetch('/api/export?format=csv')
    if (!response.ok) return
    const blob = await response.blob()
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'halophyte-scenes.csv'
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="standalone-page">
      <header className="standalone-heading">
        <div>
          <div className="eyebrow">DATA DOWNLOAD</div>
          <h1>Export</h1>
          <p>Download scene inventory and available monitoring records.</p>
        </div>
        <span className="data-badge">DEMO / PARTIAL</span>
      </header>
      <section className="content-card export-card">
        <h2>Scene inventory CSV</h2>
        <p>Includes scene IDs, acquisition times, AOI cloud values, usability and tide status when available.</p>
        <button type="button" className="primary-action" onClick={downloadCsv}>Download CSV</button>
      </section>
    </div>
  )
}
