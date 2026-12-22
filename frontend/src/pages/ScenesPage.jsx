import { useState } from 'react'
import { useApi } from '../api/client.js'
import {
  formatDate,
  formatHectares,
  formatPercent,
  formatScore,
  formatTide,
  formatTideSource,
} from '../utils/format.js'
import { EmptyState, ErrorState, Skeleton } from '../components/UI.jsx'

export default function ScenesPage() {
  const [processed, setProcessed] = useState('')
  const [usable, setUsable] = useState('')
  const [page, setPage] = useState(1)
  const params = new URLSearchParams({ page: String(page), page_size: '100' })
  if (processed) params.set('processed', processed)
  if (usable) params.set('usable', usable)
  const scenes = useApi(`/api/scenes?${params}`)
  const dashboard = useApi('/api/dashboard')

  const trendByDate = new Map()
  for (const item of dashboard.data?.trend || []) {
    if (item.date) trendByDate.set(String(item.date).slice(0, 10), item)
  }

  return (
    <main className="page-wrap">
      <section className="page-heading">
        <div>
          <div className="eyebrow">IMAGERY INVENTORY · KORANGI CREEK</div>
          <h1>Scene archive</h1>
          <p>
            Processed Sentinel-2 mosaics (10 m resolution), cloud cover, quality scores, and estimated
            astronomical tide heights.
          </p>
        </div>
      </section>

      <div className="filter-bar">
        <label>
          Processing status
          <select value={processed} onChange={(event) => { setProcessed(event.target.value); setPage(1) }}>
            <option value="">All scenes</option>
            <option value="true">Processed only</option>
            <option value="false">Not processed</option>
          </select>
        </label>
        <label>
          Usability
          <select value={usable} onChange={(event) => { setUsable(event.target.value); setPage(1) }}>
            <option value="">All scenes</option>
            <option value="true">Usable only</option>
            <option value="false">Not usable</option>
          </select>
        </label>
      </div>

      {scenes.loading && <Skeleton height={220} />}
      {scenes.error && <ErrorState error={scenes.error} retry={scenes.retry} />}
      {!scenes.loading && !scenes.error && (!scenes.data?.items?.length ? (
        <EmptyState
          title="No scenes available"
          description="The scene inventory will appear after acquisition and processing are run."
        />
      ) : (
        <>
          <div className="content-card table-card">
            <div className="table-shell">
              <table>
                <thead>
                  <tr>
                    <th>Acquisition date</th>
                    <th>Scene ID</th>
                    <th>Mapped mangrove</th>
                    <th>Cloud / Nodata</th>
                    <th>Est. tide</th>
                    <th>Tide model</th>
                    <th>Status</th>
                    <th>Quality</th>
                  </tr>
                </thead>
                <tbody>
                  {scenes.data.items.map((scene) => {
                    const summary = trendByDate.get(String(scene.date_utc || '').slice(0, 10))
                    return (
                      <tr key={scene.scene_id}>
                        <td>
                          <strong>{formatDate(scene.date_utc)}</strong>
                        </td>
                        <td className="mono-cell">{scene.scene_id}</td>
                        <td>
                          {summary?.mangrove_area_ha != null
                            ? formatHectares(summary.mangrove_area_ha, 1)
                            : '—'}
                        </td>
                        <td>
                          {formatPercent(scene.aoi_cloud_pct, 2)} / {formatPercent(scene.nodata_pct, 2)}
                        </td>
                        <td>
                          <strong>{formatTide(scene.tide_level_m, 2)}</strong>
                        </td>
                        <td className="muted-text">{formatTideSource(scene.tide_source)}</td>
                        <td>
                          <span className={`status-pill ${scene.usable ? 'tone-good' : 'tone-warn'}`}>
                            {scene.usable ? 'Usable' : 'Not usable'}
                          </span>
                        </td>
                        <td>
                          <strong>{formatScore(scene.quality_score, 1)}</strong>
                          <span className="muted-text"> / 100</span>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </div>

          <div className="notice info">
            <strong>Reading this table:</strong> Tide values are astronomical predictions fitted from the
            UHSLC harmonic model. Compare mangrove areas only between scenes whose estimated tide levels
            differ by <strong>0.50 m or less</strong>.
          </div>
        </>
      ))}
    </main>
  )
}
