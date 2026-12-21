import { useState } from 'react'

export function Skeleton({ height = 80, label = 'Loading' }) {
  return <div className="skeleton" style={{ height }} role="status" aria-label={label} />
}

export function EmptyState({ title = 'No processed data yet', description = 'No database rows are available. Run the pipeline to produce this view.', action }) {
  return (
    <div className="empty-state" role="status">
      <strong>{title}</strong>
      <p>{description}</p>
      {action}
    </div>
  )
}

export function ErrorState({ error, retry }) {
  return (
    <div className="error-state" role="alert">
      <strong>Unable to load data</strong>
      <p>{error?.detail || error?.message || 'An API error occurred.'}</p>
      {retry && <button type="button" onClick={retry}>Retry</button>}
    </div>
  )
}

export function PriorityBadge({ priority }) {
  const value = String(priority || 'Review').toUpperCase()
  return <span className={`priority priority-${value.toLowerCase()}`}><span aria-hidden="true" />{value}</span>
}

export function DataModeBadge({ mode }) {
  if (mode === 'demo') return <><span className="data-badge demo-badge">Demo data</span><div className="demo-banner" role="status">Demo data — rows are synthetic and are not processed observations.</div></>
  if (mode === 'processed') return <span className="data-badge">Processed</span>
  return <span className="data-badge">No processed data yet</span>
}

export function LimitationsNote({ items = [] }) {
  if (!items.length) return null
  return (
    <aside className="limitations-note" aria-label="Limitations">
      <strong>Limitations</strong>
      <ul>{items.map((item) => <li key={item}>{item}</li>)}</ul>
    </aside>
  )
}

export function FieldGuideModal({ onClose }) {
  const [checked, setChecked] = useState({})
  const items = ['Channel obstruction', 'Cut stumps', 'Soil barrier', 'GPS coordinates', 'Photos', 'Date and time', 'Tide level']
  return (
    <div className="analysis-modal-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <section className="analysis-modal" role="dialog" aria-modal="true" aria-labelledby="field-guide-title">
        <div className="analysis-modal-heading">
          <h2 id="field-guide-title">On-site verification checklist</h2>
          <button className="modal-close" type="button" onClick={onClose} aria-label="Close field guide">×</button>
        </div>
        <p className="analysis-modal-description">Record evidence only. Findings remain possible until field verification is complete.</p>
        <div className="analysis-field-grid">
          {items.map((item) => (
            <label key={item}>
              <input type="checkbox" checked={Boolean(checked[item])} onChange={(event) => setChecked({ ...checked, [item]: event.target.checked })} />
              {item}
            </label>
          ))}
        </div>
      </section>
    </div>
  )
}
