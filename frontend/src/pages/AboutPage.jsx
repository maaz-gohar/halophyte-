export default function AboutPage() {
  return (
    <div className="standalone-page">
      <header className="standalone-heading">
        <div>
          <div className="eyebrow">PROJECT INFORMATION</div>
          <h1>About Halophyte</h1>
          <p>A final-year decision-support pilot for Korangi Creek.</p>
        </div>
        <span className="data-badge">KORANGI CREEK ONLY</span>
      </header>
      <section className="content-grid">
        <article className="content-card">
          <h2>Purpose</h2>
          <p>Combine mangrove mapping, visible channel mapping and persistent change detection to prioritize field review.</p>
        </article>
        <article className="content-card">
          <h2>Scope</h2>
          <p>This pilot covers only the fixed Korangi Creek AOI and is not a real-time monitoring service.</p>
        </article>
        <article className="content-card">
          <h2>Interpretation</h2>
          <p>Alerts describe possible relationships or suspected changes, not verified damage or causal findings.</p>
        </article>
      </section>
    </div>
  )
}
