import { useApi } from '../api/client.js'
import { formatClassName, formatDate, formatHectares, formatNumber, formatPercent, formatTide } from '../utils/format.js'
import { ErrorState, Skeleton } from '../components/UI.jsx'

function MappingEvaluationCard({ section }) {
  const payload = section.data
  if (!payload) return <p className="muted-text">No mapping metrics available yet.</p>

  const labelVal = payload.label_validation || {}
  const rf = payload.random_forest || {}
  const perClass = rf.per_class || {}
  const baseline = payload.threshold_baseline_mangrove || {}
  const products = payload.products || {}
  const splitCounts = labelVal.split_counts || {}

  return (
    <div className="eval-sections">
      <div className="mini-stat-grid">
        <div className="mini-stat">
          <span>Validated labels</span>
          <strong>{labelVal.label_count ?? '—'}</strong>
          <small>
            Train {splitCounts.train ?? 0} · Val {splitCounts.validation ?? 0} · Test {splitCounts.test ?? 0}
          </small>
        </div>
        <div className="mini-stat">
          <span>Mangrove RF F1</span>
          <strong>{perClass.mangrove?.f1 != null ? formatPercent(perClass.mangrove.f1 * 100, 1) : '—'}</strong>
          <small>IoU: {perClass.mangrove?.iou != null ? formatNumber(perClass.mangrove.iou, 3) : '—'}</small>
        </div>
        <div className="mini-stat">
          <span>Threshold baseline F1</span>
          <strong>{baseline.f1 != null ? formatPercent(baseline.f1 * 100, 1) : '—'}</strong>
          <small>Mangrove vs non-mangrove</small>
        </div>
        <div className="mini-stat">
          <span>Spatial block size</span>
          <strong>{labelVal.block_size_degrees != null ? `${labelVal.block_size_degrees}°` : '—'}</strong>
          <small>Prevents train/test leakage</small>
        </div>
      </div>

      {Object.keys(perClass).length > 0 && (
        <div>
          <h3>Random Forest test-block accuracy</h3>
          <div className="table-shell compact-table">
            <table>
              <thead>
                <tr>
                  <th>Class</th>
                  <th>Precision</th>
                  <th>Recall</th>
                  <th>F1 score</th>
                  <th>IoU</th>
                  <th>Test pixels</th>
                  <th>Note</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(perClass).map(([cls, metrics]) => (
                  <tr key={cls}>
                    <td><strong>{formatClassName(cls)}</strong></td>
                    <td>{formatPercent(metrics.precision * 100, 1)}</td>
                    <td>{formatPercent(metrics.recall * 100, 1)}</td>
                    <td><strong>{formatPercent(metrics.f1 * 100, 1)}</strong></td>
                    <td>{formatNumber(metrics.iou, 3)}</td>
                    <td>{metrics.support}</td>
                    <td>
                      {metrics.weak ? (
                        <span className="status-pill tone-warn">Needs more labels</span>
                      ) : (
                        <span className="status-pill tone-good">OK</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {Object.keys(products).length > 0 && (
        <div>
          <h3>Processed scene summaries</h3>
          <div className="table-shell compact-table">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Mangrove area</th>
                  <th>Water area</th>
                  <th>Cloud %</th>
                  <th>Est. tide</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(products).map(([date, info]) => (
                  <tr key={date}>
                    <td><strong>{formatDate(date)}</strong></td>
                    <td>{formatHectares(info.mangrove_area_ha, 1)}</td>
                    <td>{formatHectares(info.water_area_ha, 1)}</td>
                    <td>{formatPercent(info.aoi_cloud_pct, 2)}</td>
                    <td>{formatTide(info.tide?.tide_level_m, 2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <details className="raw-json-details">
        <summary>Inspect raw evaluation JSON</summary>
        <pre>{JSON.stringify(payload, null, 2)}</pre>
      </details>
    </div>
  )
}

export default function MethodologyPage() {
  const evaluation = useApi('/api/evaluation')
  const mapping = evaluation.data?.mapping_results
  const tideVal = evaluation.data?.tide_validation
  const changesEval = evaluation.data?.changes_eval

  return (
    <main className="page-wrap">
      <section className="page-heading">
        <div>
          <div className="eyebrow">METHODS &amp; ACCURACY</div>
          <h1>Methodology &amp; evaluation</h1>
          <p>
            How Halophyte classifies Sentinel-2 imagery, checks tide comparability, and measures model
            accuracy on held-out spatial blocks.
          </p>
        </div>
      </section>

      {evaluation.loading && <Skeleton height={180} />}
      {evaluation.error && <ErrorState error={evaluation.error} retry={evaluation.retry} />}

      {!evaluation.loading && !evaluation.error && (
        <>
          <section className="content-card">
            <div className="card-heading">
              <div>
                <h2>Land-cover mapping results</h2>
                <p className="card-subtitle">
                  {mapping?.available
                    ? `Model evaluated strictly on held-out spatial test blocks${mapping.generated_at ? ` · Generated ${formatDate(mapping.generated_at)}` : ''}`
                    : 'Mapping evaluation results have not been generated yet.'}
                </p>
              </div>
              <span className={`status-pill ${mapping?.available ? 'tone-good' : 'tone-neutral'}`}>
                {mapping?.available ? 'Real evaluation' : 'Pending'}
              </span>
            </div>
            {mapping?.available ? (
              <MappingEvaluationCard section={mapping} />
            ) : (
              <p className="muted-text">Run `py -m pipeline.milestone1` to generate mapping metrics.</p>
            )}
          </section>

          <section className="content-grid">
            <article className="content-card">
              <div className="card-heading">
                <h2>Tide validation</h2>
                <span className={`status-pill ${tideVal?.available ? 'tone-good' : 'tone-neutral'}`}>
                  {tideVal?.available ? 'Available' : 'Pending'}
                </span>
              </div>
              <p>
                {tideVal?.available
                  ? 'Validation metrics against observed tide gauge records are loaded.'
                  : 'Current tide values come from a UHSLC harmonic astronomical model. Observed gauge validation JSON is not generated yet.'}
              </p>
            </article>

            <article className="content-card">
              <div className="card-heading">
                <h2>Change evaluation</h2>
                <span className={`status-pill ${changesEval?.available ? 'tone-good' : 'tone-neutral'}`}>
                  {changesEval?.available ? 'Available' : 'Pending'}
                </span>
              </div>
              <p>
                {changesEval?.available
                  ? 'Change-detection precision/recall metrics are loaded.'
                  : 'No tide-compatible real change series has been evaluated yet, so no false-alert claim is reported.'}
              </p>
            </article>
          </section>
        </>
      )}

      <section className="content-grid">
        <article className="content-card">
          <h2>Imagery &amp; features</h2>
          <p>
            Uses Sentinel-2 spectral bands (B2, B3, B4, B8, B11, B12) plus NDVI, NDWI, and MNDWI indices
            and 3×3 spatial means at 10 m resolution across the fixed Korangi Creek AOI.
          </p>
        </article>
        <article className="content-card">
          <h2>Tides &amp; clouds</h2>
          <p>
            SCL cloud and shadow masks remove obscured pixels. Because tidal flooding changes exposed
            shoreline and mangrove edges, pairs differing by more than 0.50 m are marked incompatible.
          </p>
        </article>
        <article className="content-card">
          <h2>Channel visibility</h2>
          <p>
            Visible tidal channels depend on 10 m pixel resolution, tide stage, and classification accuracy.
            Channel metrics remain provisional until a reference skeleton is finalized.
          </p>
        </article>
        <article className="content-card">
          <h2>Alert scoring</h2>
          <p>
            When compatible scenes exist, persistence across consecutive observations, image quality,
            tide match, affected area, and temporal order combine into transparent support scores.
          </p>
        </article>
      </section>

      <div className="limitations-note">
        <strong>Decision support, not a verified diagnosis</strong>
        <p>
          Halophyte does not confirm illegal clearing, channel blockages, or causality. Always verify
          flagged locations using the field checklist or local ground truth.
        </p>
      </div>
    </main>
  )
}
