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

function SectionLayout({ children }) {
  const links = [
    ['Overview', '/'],
    ['Change alerts', '/alerts'],
    ['Map layers', '/map'],
    ['Scene archive', '/scenes'],
    ['Methodology', '/methodology'],
    ['Export', '/export'],
    ['About', '/about'],
    ['Experimental', '/experimental'],
  ]
  return (
    <div className="section-shell">
      <aside className="section-sidebar">
        <NavLink className="section-brand" to="/" aria-label="Halophyte overview">
          halophyte<span>.</span>
        </NavLink>
        <div className="section-workspace">
          <strong>Korangi Creek</strong>
          <small>Karachi, Pakistan</small>
        </div>
        <nav aria-label="Primary sections">
          {links.map(([label, href]) => (
            <NavLink
              key={href}
              to={href}
              end={href === '/'}
              className={({ isActive }) => `section-nav-link ${isActive ? 'active' : ''}`}
            >
              {label}
            </NavLink>
          ))}
        </nav>
        <button className="sidebar-guide" type="button" onClick={() => window.dispatchEvent(new CustomEvent('open-field-guide'))}>
          Field guide
        </button>
      </aside>
      <main className="section-main">{children}</main>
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
      <header className="global-header" aria-label="Application status">
        {health.loading ? (
          <span className="data-badge">Checking data status</span>
        ) : health.error ? (
          <span className="data-badge error-badge">API unavailable</span>
        ) : (
          <DataModeBadge mode={health.data?.data_mode} />
        )}
        <span className="fixed-aoi-label">Korangi Creek, fixed AOI</span>
      </header>
      <Routes>
        <Route path="/" element={<Overview />} />
        <Route path="/map" element={<SectionLayout><MapPage /></SectionLayout>} />
        <Route path="/alerts" element={<SectionLayout><AlertsPage /></SectionLayout>} />
        <Route path="/alerts/:id" element={<SectionLayout><AlertDetailPage /></SectionLayout>} />
        <Route path="/scenes" element={<SectionLayout><ScenesPage /></SectionLayout>} />
        <Route path="/methodology" element={<SectionLayout><MethodologyPage /></SectionLayout>} />
        <Route path="/export" element={<SectionLayout><ExportPage /></SectionLayout>} />
        <Route path="/about" element={<SectionLayout><AboutPage /></SectionLayout>} />
        <Route path="/experimental" element={<SectionLayout><ExperimentalPage /></SectionLayout>} />
      </Routes>
    </BrowserRouter>
  )
}
