import { useApi } from '../api/client.js'
import { ErrorState, Skeleton } from '../components/UI.jsx'

export default function MethodologyPage() {
  const evaluation = useApi('/api/evaluation')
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
      {evaluation.loading && <Skeleton height={180} />}
      {evaluation.error && <ErrorState error={evaluation.error} retry={evaluation.retry} />}
      {!evaluation.loading && !evaluation.error && <section className="content-grid">
        {Object.entries(evaluation.data || {}).map(([name, section]) => (
          <article className="content-card" key={name}>
            <h2>{name.replaceAll('_', ' ')}</h2>
            {section.available ? (
              <><p>Generated: {section.generated_at || 'Unavailable'}</p><pre>{JSON.stringify(section.data, null, 2)}</pre></>
            ) : <p>Not available yet.</p>}
          </article>
        ))}
      </section>}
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
          <p>Channel visibility depends on image resolution, tide state and classification quality.</p>
        </article>
        <article className="content-card">
          <h2>Change interpretation</h2>
          <p>Persistence, image quality, tide match, affected area and temporal order contribute to transparent support scores.</p>
        </article>
      </section>
      <div className="method-note standalone-note">
        <strong>Decision support, not a verified diagnosis</strong>
        <p>Halophyte does not confirm blockages or prove that one change caused another. Field verification is required.</p>
      </div>
    </div>
  )
}
