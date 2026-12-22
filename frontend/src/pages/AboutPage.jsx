export default function AboutPage() {
  return (
    <main className="page-wrap">
      <section className="page-heading">
        <div>
          <div className="eyebrow">PROJECT INFORMATION</div>
          <h1>About Halophyte</h1>
          <p>
            A decision-support pilot for mangrove and visible tidal-channel monitoring in Korangi Creek,
            Karachi, Pakistan.
          </p>
        </div>
      </section>

      <section className="content-grid">
        <article className="content-card">
          <h2>Purpose</h2>
          <p>
            Combine Sentinel-2 land-cover mapping, tide awareness, and persistent change detection to
            help researchers prioritize field visits — rather than manually scanning raw satellite images.
          </p>
        </article>
        <article className="content-card">
          <h2>Scope</h2>
          <p>
            Covers only the fixed Korangi Creek study boundary (AOI). It is a research pilot operating
            on archived mosaics, not a real-time monitoring or enforcement service.
          </p>
        </article>
        <article className="content-card">
          <h2>Interpretation</h2>
          <p>
            Satellite classifications and alerts highlight possible changes that warrant inspection. They
            do not confirm environmental damage, land ownership, or causal relationships.
          </p>
        </article>
      </section>

      <section className="content-card">
        <h2>How the pages fit together</h2>
        <div className="guide-list">
          <div className="guide-row">
            <strong>Overview</strong>
            <span>Snapshot of latest mapped mangrove area, scene quality, trend chart, and why alerts may be empty.</span>
          </div>
          <div className="guide-row">
            <strong>Map layers</strong>
            <span>Interactive Leaflet viewer showing Korangi Creek, mangrove overlays, and tide compatibility between two dates.</span>
          </div>
          <div className="guide-row">
            <strong>Change alerts</strong>
            <span>Review queue for persistent flags, with status updates, evidence, and field notes (protected by admin key).</span>
          </div>
          <div className="guide-row">
            <strong>Scene archive</strong>
            <span>Complete table of Sentinel-2 mosaics with cloud cover, quality score, and estimated tide height.</span>
          </div>
          <div className="guide-row">
            <strong>Methodology</strong>
            <span>Human-readable Random Forest validation scores, spatial split counts, and documented limitations.</span>
          </div>
          <div className="guide-row">
            <strong>Experimental</strong>
            <span>Sandbox tool to compare two local GeoTIFF files without modifying the monitoring database.</span>
          </div>
        </div>
      </section>
    </main>
  )
}
