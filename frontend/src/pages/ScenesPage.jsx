import { useState } from 'react'
import { useApi } from '../api/client.js'
import { EmptyState, ErrorState, Skeleton } from '../components/UI.jsx'

export default function ScenesPage() {
  const [processed, setProcessed] = useState('')
  const [usable, setUsable] = useState('')
  const [page, setPage] = useState(1)
  const params = new URLSearchParams({ page: String(page), page_size: '100' })
  if (processed) params.set('processed', processed)
  if (usable) params.set('usable', usable)
  const scenes = useApi(`/api/scenes?${params}`)

  return (
    <main className="page-wrap">
      <section className="page-heading">
        <div><div className="eyebrow">KORANGI CREEK · KARACHI</div><h1>Scene archive</h1><p>Sentinel-2 inventory, quality and tide status.</p></div>
      </section>
      <div className="filter-bar">
        <label>Processed<select value={processed} onChange={(event) => { setProcessed(event.target.value); setPage(1) }}><option value="">All</option><option value="true">Processed</option><option value="false">Not processed</option></select></label>
        <label>Usable<select value={usable} onChange={(event) => { setUsable(event.target.value); setPage(1) }}><option value="">All</option><option value="true">Usable</option><option value="false">Not usable</option></select></label>
      </div>
      {scenes.loading && <Skeleton height={220} />}
      {scenes.error && <ErrorState error={scenes.error} retry={scenes.retry} />}
      {!scenes.loading && !scenes.error && (!scenes.data?.items?.length
        ? <EmptyState title="No scenes available" description="The scene inventory will appear after acquisition and processing are run." />
        : <div className="table-shell"><table>
            <thead><tr><th>Scene</th><th>Date UTC</th><th>Cloud %</th><th>Nodata %</th><th>Tide</th><th>Tide source</th><th>Status</th><th>Quality</th></tr></thead>
            <tbody>{scenes.data.items.map((scene) => (
              <tr key={scene.scene_id}>
                <td>{scene.scene_id}</td><td>{scene.date_utc || 'Unavailable'}</td>
                <td>{scene.aoi_cloud_pct == null ? 'Unavailable' : scene.aoi_cloud_pct}</td>
                <td>{scene.nodata_pct == null ? 'Unavailable' : scene.nodata_pct}</td>
                <td>{scene.tide_level_m == null ? 'Unavailable' : `${scene.tide_level_m} m`}</td>
                <td>{scene.tide_source || 'Unavailable'}</td>
                <td>{scene.usable ? 'Usable' : 'Not usable'}{scene.tide_status ? ` · ${scene.tide_status}` : ''}</td>
                <td>{scene.quality_score == null ? 'Unavailable' : scene.quality_score}</td>
              </tr>
            ))}</tbody>
          </table></div>
      )}
    </main>
  )
}
