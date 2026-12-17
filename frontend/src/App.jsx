import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Overview from './pages/Overview.jsx'
import './App.css'

function PlaceholderPage({ title, description }) {
  return (
    <main className="page-wrap">
      <section className="page-heading">
        <div>
          <div className="eyebrow">KORANGI CREEK · KARACHI</div>
          <h1>{title}</h1>
          <p>{description}</p>
        </div>
      </section>
    </main>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Overview />} />
        <Route path="/map" element={<PlaceholderPage title="Map" description="Leaflet map comparison is planned for the next implementation phase." />} />
        <Route path="/alerts" element={<PlaceholderPage title="Alerts" description="The alert workflow is preserved in the overview while the dedicated page is implemented." />} />
        <Route path="/scenes" element={<PlaceholderPage title="Scene archive" description="Sentinel-2 inventory and scene selection will be added in Phase 1." />} />
        <Route path="/methodology" element={<PlaceholderPage title="Methodology" description="Decision support, 10 m resolution limits, tides, clouds, and validation methods." />} />
      </Routes>
    </BrowserRouter>
  )
}
