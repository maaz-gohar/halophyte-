export default function MethodologyPage() {
  return (
    <div className="standalone-page">
      <header className="standalone-heading">
        <div>
          <div className="eyebrow">METHODS & LIMITATIONS</div>
          <h1>Methodology</h1>
          <p>How Halophyte interprets imagery and why findings are decision support.</p>
        </div>
        <span className="data-badge">DOCUMENTED LIMITATIONS</span>
      </header>
      <section className="content-grid">
        <article className="content-card">
          <h2>Imagery</h2>
          <p>Sentinel-2 visible and infrared bands are used at 10 m resolution. The fixed AOI is Korangi Creek, Karachi.</p>
        </article>
        <article className="content-card">
          <h2>Tides and clouds</h2>
          <p>Tide values are unavailable until a verified table or model is supplied. SCL cloud and shadow classes reduce scene usability.</p>
        </article>
        <article className="content-card">
          <h2>Channel visibility</h2>
          <p>Channels narrower than about two pixels (20 m) are not reliably visible and are excluded from reliable segment summaries.</p>
        </article>
        <article className="content-card">
          <h2>Change interpretation</h2>
          <p>Persistence, image quality, tide match, affected area and temporal order contribute to transparent support scores.</p>
        </article>
      </section>
      <div className="method-note standalone-note">
        <strong>Decision support, not confirmed diagnosis</strong>
        <p>Halophyte does not confirm blockages or prove that one change caused another. Field verification is required.</p>
      </div>
    </div>
  )
}
