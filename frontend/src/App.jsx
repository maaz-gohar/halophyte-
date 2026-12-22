import { useEffect, useState } from 'react'
import { BrowserRouter, NavLink, Route, Routes } from 'react-router-dom'
import Overview from './pages/Overview.jsx'
import MapPage from './pages/MapPage.jsx'
import ScenesPage from './pages/ScenesPage.jsx'
import AlertsPage from './pages/AlertsPage.jsx'
import MethodologyPage from './pages/MethodologyPage.jsx'
import ExportPage from './pages/ExportPage.jsx'
import AboutPage from './pages/AboutPage.jsx'
import ExperimentalPage from './pages/ExperimentalPage.jsx'
import AlertDetailPage from './pages/AlertDetailPage.jsx'
import { useApi } from './api/client.js'
import { DataModeBadge, FieldGuideModal } from './components/UI.jsx'
import './App.css'
import './pages.css'

function AppShell({ children, health }) {
  const links = [
    { label: 'Overview', href: '/', desc: 'Summary & trend' },
    { label: 'Map layers', href: '/map', desc: 'Satellite overlays' },
    { label: 'Change alerts', href: '/alerts', desc: 'Review queue' },
    { label: 'Scene archive', href: '/scenes', desc: 'Imagery & tides' },
    { label: 'Methodology', href: '/methodology', desc: 'Accuracy & limits' },
    { label: 'Experimental', href: '/experimental', desc: 'Local GeoTIFF tool' },
    { label: 'Export', href: '/export', desc: 'CSV, GeoJSON & PDF' },
    { label: 'About', href: '/about', desc: 'Project scope' },
  ]
  const mode = health.data?.data_mode
  return (
    <div className="app-shell">
      <aside className="app-sidebar">
        <NavLink className="app-brand" to="/" aria-label="Halophyte overview">
          <span className="brand-mark" aria-hidden="true">
            <span /><span /><span />
          </span>
          <span className="brand-name">halophyte<span>.</span></span>
        </NavLink>

        <div className="app-workspace">
          <span className="workspace-kicker">STUDY AREA</span>
          <strong>Korangi Creek</strong>
          <small>Karachi, Pakistan · Fixed AOI</small>
        </div>

        <nav className="app-nav" aria-label="Primary sections">
          {links.map((item) => (
            <NavLink
              key={item.href}
              to={item.href}
              end={item.href === '/'}
              className={({ isActive }) => `app-nav-link ${isActive ? 'active' : ''}`}
            >
              <span className="nav-label">{item.label}</span>
              <span className="nav-desc">{item.desc}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <button
            className="sidebar-guide-btn"
            type="button"
            onClick={() => window.dispatchEvent(new CustomEvent('open-field-guide'))}
          >
            Field verification checklist
          </button>
          <p className="sidebar-disclaimer">
            Research decision-support pilot. Verify satellite flags in the field.
          </p>
        </div>
      </aside>

      <div className="app-body">
        <header className="app-topbar" aria-label="Application status">
          <div className="topbar-left">
            <span className="topbar-aoi">Korangi Creek · Sentinel-2 (10 m)</span>
          </div>
          <div className="topbar-right">
            {health.loading ? (
              <span className="data-badge">Checking API…</span>
            ) : health.error ? (
              <span className="data-badge error-badge">API unavailable</span>
            ) : (
              <DataModeBadge mode={mode} inline />
            )}
          </div>
        </header>

        {mode === 'demo' && (
          <div className="demo-banner top-demo-banner" role="status">
            Demo data active — rows are synthetic and not processed satellite observations.
          </div>
        )}

        <div className="app-content">{children}</div>
      </div>
    </div>
  )
}

export default function App() {
  const [guideOpen, setGuideOpen] = useState(false)
  const health = useApi('/api/health')

  useEffect(() => {
    const open = () => setGuideOpen(true)
    window.addEventListener('open-field-guide', open)
    return () => window.removeEventListener('open-field-guide', open)
  }, [])

  return (
    <BrowserRouter>
      {guideOpen && <FieldGuideModal onClose={() => setGuideOpen(false)} />}
      <AppShell health={health}>
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/map" element={<MapPage />} />
          <Route path="/alerts" element={<AlertsPage />} />
          <Route path="/alerts/:id" element={<AlertDetailPage />} />
          <Route path="/scenes" element={<ScenesPage />} />
          <Route path="/methodology" element={<MethodologyPage />} />
          <Route path="/export" element={<ExportPage />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="/experimental" element={<ExperimentalPage />} />
        </Routes>
      </AppShell>
    </BrowserRouter>
  )
}
