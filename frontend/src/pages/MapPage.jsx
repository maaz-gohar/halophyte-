import MapView from '../components/MapView.jsx'
import { DataModeBadge } from '../components/UI.jsx'
import { useApi } from '../api/client.js'

export default function MapPage() {
  const health = useApi('/api/health')
  return (
    <main className="page-wrap">
      <section className="page-heading">
        <div>
          <div className="eyebrow">KORANGI CREEK · KARACHI</div>
          <h1>Map comparison</h1>
          <p>AOI outline and optional processed overlays.</p>
        </div>
        <DataModeBadge mode={health.data?.data_mode} />
      </section>
      <MapView />
    </main>
  )
}
