import { useEffect, useState } from 'react'
import { GeoJSON, ImageOverlay, MapContainer, ScaleControl, TileLayer, useMap } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { useApi } from '../api/client.js'
import { ErrorState, Skeleton } from './UI.jsx'

function FitBounds({ bounds, features }) {
  const map = useMap()
  useEffect(() => {
    try {
      if (bounds?.length === 4) map.fitBounds([[bounds[1], bounds[0]], [bounds[3], bounds[2]]])
      else if (features?.length) {
        const layer = L.geoJSON({ type: 'FeatureCollection', features })
        if (layer.getBounds().isValid()) map.fitBounds(layer.getBounds(), { padding: [20, 20] })
      }
    } catch {
      // Leaflet leaves the default view if no valid bounds are available.
    }
  }, [map, bounds, features])
  return null
}

export default function MapView({ compact = false }) {
  const [basemap, setBasemap] = useState('osm')
  const [selectedDate, setSelectedDate] = useState('')
  const [compareFrom, setCompareFrom] = useState('')
  const [compareTo, setCompareTo] = useState('')
  const [opacities, setOpacities] = useState({})
  const aoi = useApi('/api/aoi')
  const scenes = useApi('/api/scenes?processed=true&page=1&page_size=100')
  const effectiveDate = selectedDate || scenes.data?.items?.[0]?.date_utc || ''
  const layerData = useApi(effectiveDate ? `/api/map/layers?date=${encodeURIComponent(effectiveDate)}` : '/api/map/layers')
  const compare = useApi(compareFrom && compareTo
    ? `/api/compare?from=${encodeURIComponent(compareFrom)}&to=${encodeURIComponent(compareTo)}`
    : null)
  const features = aoi.data?.features || []
  const layers = layerData.data?.layers || []

  if (aoi.loading || scenes.loading || layerData.loading) return <Skeleton height={compact ? 260 : 520} label="Loading map" />
  if (aoi.error) return <ErrorState error={aoi.error} retry={aoi.retry} />

  return (
    <div className={compact ? 'map-view compact-map-view' : 'map-view'}>
      <div className="map-toolbar" aria-label="Map controls">
        <label>Basemap
          <select value={basemap} onChange={(event) => setBasemap(event.target.value)}>
            <option value="osm">OpenStreetMap</option>
            <option value="imagery">Esri World Imagery</option>
          </select>
        </label>
        <label>Date
          <select value={selectedDate} onChange={(event) => setSelectedDate(event.target.value)}>
            <option value="">Latest available</option>
            {scenes.data?.items?.map((scene) => (
              <option key={scene.scene_id} value={scene.date_utc} disabled={!scene.processed}>
                {scene.date_utc || scene.scene_id}{!scene.processed ? ' — not processed' : ''}
              </option>
            ))}
          </select>
        </label>
        <label>Compare from
          <select value={compareFrom} onChange={(event) => setCompareFrom(event.target.value)}>
            <option value="">Select</option>
            {scenes.data?.items?.map((scene) => <option key={`from-${scene.scene_id}`} value={scene.date_utc}>{scene.date_utc || scene.scene_id}</option>)}
          </select>
        </label>
        <label>Compare to
          <select value={compareTo} onChange={(event) => setCompareTo(event.target.value)}>
            <option value="">Select</option>
            {scenes.data?.items?.map((scene) => <option key={`to-${scene.scene_id}`} value={scene.date_utc}>{scene.date_utc || scene.scene_id}</option>)}
          </select>
        </label>
      </div>
      {compare.data && (
        compare.data.compatible
          ? <div className="notice">Comparison is tide-compatible; tide difference: {compare.data.tide_diff_m ?? 'unavailable'} m.</div>
          : <div className="notice error">{compare.data.reason_if_not || 'These scenes are not tide-compatible.'}</div>
      )}
      <div className="leaflet-shell">
        <MapContainer center={[0, 0]} zoom={2} scrollWheelZoom={!compact} keyboard>
          {basemap === 'osm' ? (
            <TileLayer attribution="&copy; OpenStreetMap contributors" url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
          ) : (
            <TileLayer attribution="Tiles &copy; Esri; Sources: Esri, Maxar, Earthstar Geographics" url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}" />
          )}
          {features.map((feature, index) => (
            <GeoJSON key={index} data={feature} pathOptions={{ color: '#1f6f50', fillColor: '#64a67d', fillOpacity: 0.08, weight: 2 }} />
          ))}
          {layers.map((layer) => (
            <div key={layer.id} hidden={!layer.available}>
              {layer.available && layer.kind === 'image' && layer.url && layerData.data?.bounds?.length === 4 && (
                <ImageOverlay url={layer.url} bounds={[[layerData.data.bounds[1], layerData.data.bounds[0]], [layerData.data.bounds[3], layerData.data.bounds[2]]]} opacity={opacities[layer.id] ?? 0.75} />
              )}
              {layer.available && layer.kind === 'geojson' && layer.url && (
                <GeoJSON data={{ type: 'FeatureCollection', features: [] }} />
              )}
            </div>
          ))}
          <FitBounds bounds={layerData.data?.bounds} features={features} />
          <ScaleControl position="bottomleft" />
        </MapContainer>
      </div>
      <aside className="map-layer-panel" aria-label="Map layers">
        {!layers.length && <span>No processed layers have been produced yet.</span>}
        {layers.map((layer) => (
          <label key={layer.id} title={layer.available ? undefined : 'Not produced yet'}>
            <input type="checkbox" checked={Boolean(opacities[layer.id])} disabled={!layer.available} onChange={(event) => setOpacities({ ...opacities, [layer.id]: event.target.checked ? 0.75 : 0 })} />
            {layer.label}
            {!layer.available && <small>not produced yet</small>}
            {layer.available && layer.kind === 'image' && (
              <input aria-label={`${layer.label} opacity`} type="range" min="0" max="1" step="0.05" value={opacities[layer.id] ?? 0.75} onChange={(event) => setOpacities({ ...opacities, [layer.id]: Number(event.target.value) })} />
            )}
          </label>
        ))}
      </aside>
    </div>
  )
}
