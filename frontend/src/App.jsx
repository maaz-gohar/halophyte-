import { BrowserRouter, NavLink, Route, Routes } from 'react-router-dom'
import Overview from './pages/Overview.jsx'
import MapPage from './pages/MapPage.jsx'
import ScenesPage from './pages/ScenesPage.jsx'
import AlertsPage from './pages/AlertsPage.jsx'
import MethodologyPage from './pages/MethodologyPage.jsx'
import ExportPage from './pages/ExportPage.jsx'
import AboutPage from './pages/AboutPage.jsx'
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
      </aside>
      <main className="section-main">{children}</main>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Overview />} />
        <Route path="/map" element={<SectionLayout><MapPage /></SectionLayout>} />
        <Route path="/alerts" element={<SectionLayout><AlertsPage /></SectionLayout>} />
        <Route path="/scenes" element={<SectionLayout><ScenesPage /></SectionLayout>} />
        <Route path="/methodology" element={<SectionLayout><MethodologyPage /></SectionLayout>} />
        <Route path="/export" element={<SectionLayout><ExportPage /></SectionLayout>} />
        <Route path="/about" element={<SectionLayout><AboutPage /></SectionLayout>} />
      </Routes>
    </BrowserRouter>
  )
}
