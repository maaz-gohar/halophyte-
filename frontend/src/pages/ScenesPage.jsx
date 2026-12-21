import { useEffect, useState } from 'react'

export default function ScenesPage() {
  const [data, setData] = useState({ items: [], data_mode: 'demo', total: 0 })
  const [error, setError] = useState('')

  useEffect(() => {
    fetch('/api/scenes?page=1&page_size=100')
      .then((response) => {
        if (!response.ok) throw new Error(`Scenes API returned ${response.status}`)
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
          <h1>Scene archive</h1>
          <p>Sentinel-2 inventory, quality and tide status.</p>
        </div>
        <span className="data-badge">{String(data.data_mode).toUpperCase()}</span>
      </section>
      {error && <div className="notice error">{error}</div>}
      <div className="table-shell">
        <table>
          <thead><tr><th>Scene</th><th>Acquired UTC</th><th>Cloud</th><th>Usable</th><th>Tide</th></tr></thead>
          <tbody>
            {data.items.map((scene) => (
              <tr key={scene.scene_id}>
                <td>{scene.scene_id}</td>
                <td>{scene.acquired_at_utc}</td>
                <td>{scene.tile_cloud_pct == null ? '—' : `${scene.tile_cloud_pct}%`}</td>
                <td>{scene.usable ? 'Yes' : 'No'}</td>
                <td>{scene.tide_level_m == null ? 'Unavailable' : `${scene.tide_level_m} m`}</td>
              </tr>
            ))}
            {data.items.length === 0 && <tr><td colSpan="5">No scenes available.</td></tr>}
          </tbody>
        </table>
      </div>
    </main>
  )
}
