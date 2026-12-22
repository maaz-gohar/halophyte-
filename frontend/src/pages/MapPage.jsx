import MapView from '../components/MapView.jsx'

export default function MapPage() {
  return (
    <main className="page-wrap">
      <section className="page-heading">
        <div>
          <div className="eyebrow">SPATIAL VIEWER · KORANGI CREEK</div>
          <h1>Map layers &amp; tide comparison</h1>
          <p>
            Inspect mapped mangrove overlays inside the fixed Korangi Creek study area. Choose two dates
            to verify whether their tide levels are close enough (≤ 0.50 m difference) for a valid comparison.
          </p>
        </div>
      </section>
      <section className="content-card map-page-card">
        <MapView />
      </section>
    </main>
  )
}
