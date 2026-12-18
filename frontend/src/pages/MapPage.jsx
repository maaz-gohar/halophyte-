import { useState } from 'react'
import { MapContainer, TileLayer, Polygon, ScaleControl } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'

const AOI = [
  [24.72, 67.05],
  [24.72, 67.25],
  [24.82, 67.25],
  [24.82, 67.05],
]

export default function MapPage() {
  const [layers, setLayers] = useState({
    mangroves: false,
    channels: false,
    alerts: false,
  })
  return (
    <main className="page-wrap">
      <section className="page-heading">
        <div>
          <div className="eyebrow">KORANGI CREEK · KARACHI</div>
          <h1>Map comparison</h1>
          <p>AOI outline and optional processed overlays.</p>
        </div>
        <span className="data-badge">DEMO / NO PROCESSED OVERLAY</span>
      </section>
      <div className="map-tools" aria-label="Map layer controls">
        {Object.keys(layers).map((name) => (
          <label key={name}>
            <input
              type="checkbox"
              checked={layers[name]}
              onChange={() => setLayers((current) => ({ ...current, [name]: !current[name] }))}
            />
            {name}
          </label>
        ))}
      </div>
      <div className="leaflet-shell">
        <MapContainer center={[24.77, 67.15]} zoom={11} scrollWheelZoom>
          <TileLayer
            attribution='&copy; OpenStreetMap contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <Polygon positions={AOI} pathOptions={{ color: '#1f6f50', fillOpacity: 0.05 }} />
          <ScaleControl position="bottomleft" />
        </MapContainer>
      </div>
    </main>
  )
}
