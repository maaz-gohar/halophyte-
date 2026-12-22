import { useState } from 'react'
import { formatStatus } from '../utils/format.js'

export function Skeleton({ height = 80, label = 'Loading' }) {
  return <div className="skeleton" style={{ height }} role="status" aria-label={label} />
}

export function EmptyState({
  title = 'No processed data yet',
  description = 'No database rows are available. Run the pipeline to produce this view.',
  action,
}) {
  return (
    <div className="empty-state" role="status">
      <strong>{title}</strong>
      <p>{description}</p>
      {action && <div className="empty-state-action">{action}</div>}
    </div>
  )
}

export function ErrorState({ error, retry }) {
  return (
    <div className="error-state" role="alert">
      <strong>Unable to load data</strong>
      <p>{error?.detail || error?.message || 'An API error occurred.'}</p>
      {retry && (
        <button type="button" className="primary-action" onClick={retry}>
          Retry
        </button>
      )}
    </div>
  )
}

export function PriorityBadge({ priority }) {
  const value = String(priority || 'Review').toUpperCase()
  return (
    <span className={`priority priority-${value.toLowerCase()}`}>
      <span aria-hidden="true" />
      {value}
    </span>
  )
}

export function StatusPill({ status, tone = 'neutral' }) {
  return <span className={`status-pill tone-${tone}`}>{formatStatus(status)}</span>
}

export function DataModeBadge({ mode, inline = false }) {
  if (mode === 'demo') {
    if (inline) return <span className="data-badge demo-badge">Demo data</span>
    return (
      <>
        <span className="data-badge demo-badge">Demo data</span>
        <div className="demo-banner" role="status">
          Demo data — rows are synthetic and are not processed observations.
        </div>
      </>
    )
  }
  if (mode === 'processed') {
    return <span className="data-badge processed-badge">Processed real data</span>
  }
  return <span className="data-badge empty-badge">No processed data yet</span>
}

export function LimitationsNote({ items = [] }) {
  if (!items.length) return null
  return (
    <aside className="limitations-note" aria-label="Limitations">
      <strong>Important limitations &amp; interpretation</strong>
      <ul>
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </aside>
  )
}

export function FieldGuideModal({ onClose }) {
  const [checked, setChecked] = useState({})
  const items = [
    'Channel obstruction or siltation visible on site',
    'Cut stumps, clearing, or mangrove dieback observed',
    'Soil barrier, embankment, or construction activity',
    'GPS coordinates recorded at site boundaries',
    'Timestamped field photos taken (facing N/E/S/W)',
    'Date and local time recorded',
    'Observed tide state (low / rising / high / falling)',
  ]
  const doneCount = Object.values(checked).filter(Boolean).length

  return (
    <div
      className="modal-backdrop"
      role="presentation"
      onMouseDown={(event) => event.target === event.currentTarget && onClose()}
    >
      <section className="modal-card" role="dialog" aria-modal="true" aria-labelledby="field-guide-title">
        <div className="modal-heading">
          <div>
            <div className="eyebrow">FIELD VERIFICATION</div>
            <h2 id="field-guide-title">On-site verification checklist</h2>
          </div>
          <button className="modal-close" type="button" onClick={onClose} aria-label="Close field guide">
            ×
          </button>
        </div>
        <p className="modal-description">
          Satellite flags only indicate possible changes. Use this checklist when visiting Korangi Creek to record objective field evidence. ({doneCount}/{items.length} checked)
        </p>
        <div className="checklist-grid">
          {items.map((item) => (
            <label key={item} className={`checklist-item ${checked[item] ? 'checked' : ''}`}>
              <input
                type="checkbox"
                checked={Boolean(checked[item])}
                onChange={(event) => setChecked({ ...checked, [item]: event.target.checked })}
              />
              <span>{item}</span>
            </label>
          ))}
        </div>
        <div className="modal-actions">
          <button type="button" className="secondary-action" onClick={() => setChecked({})}>
            Reset
          </button>
          <button type="button" className="primary-action" onClick={onClose}>
            Done
          </button>
        </div>
      </section>
    </div>
  )
}
