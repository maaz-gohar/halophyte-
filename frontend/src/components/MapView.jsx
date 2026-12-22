import { useEffect, useState } from 'react'
import { GeoJSON, ImageOverlay, MapContainer, ScaleControl, TileLayer, useMap } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { useApi } from '../api/client.js'
import { formatDate, formatTide, resolveApiUrl } from '../utils/format.js'
import { ErrorState, Skeleton } from './UI.jsx'

function FitBounds({ bounds, features }) {
  const map = useMap()
  useEffect(() => {
    try {
      if (bounds?.length === 4) {
        map.fitBounds([[bounds[1], bounds[0]], [bounds[3], bounds[2]]], { padding: [16, 16] })
      } else if (features?.length) {
        const layer = L.geoJSON({ type: 'FeatureCollection', features })
        if (layer.getBounds().isValid()) map.fitBounds(layer.getBounds(), { padding: [16, 16] })
      }
    } catch {
      // Leave Leaflet default view if no valid bounds exist.
    }
  }, [map, bounds, features])
  return null
}

function GeoJsonOverlay({ layer, opacity }) {
  const [data, setData] = useState(null)
  const url = resolveApiUrl(layer.url)

  useEffect(() => {
    if (!url || opacity <= 0) return
    const controller = new AbortController()
    fetch(url, { signal: controller.signal })
      .then((res) => (res.ok ? res.json() : null))
      .then((json) => {
        if (json?.type === 'FeatureCollection') setData(json)
      })
      .catch(() => {})
    return () => controller.abort()
  }, [url, opacity])

  if (!data?.features?.length || opacity <= 0) return null

  const colors = {
    mangrove_geojson: { color: '#1b5e3c', fillColor: '#2d8a57', fillOpacity: opacity * 0.45, weight: 1 },
    channels: { color: '#1e6f9f', fillColor: '#3aa0d8', fillOpacity: opacity * 0.35, weight: 2 },
    changes: { color: '#b45309', fillColor: '#f59e0b', fillOpacity: opacity * 0.5, weight: 2 },
  }
  const style = colors[layer.id] || { color: '#315e46', fillOpacity: opacity * 0.4, weight: 1.5 }

  return <GeoJSON key={`${layer.id}-${opacity}`} data={data} pathOptions={style} />
}

export default function MapView({ compact = false }) {
  const [basemap, setBasemap] = useState('osm')
  const [selectedDate, setSelectedDate] = useState('')
  const [compareFrom, setCompareFrom] = useState('')
  const [compareTo, setCompareTo] = useState('')
  const [opacities, setOpacities] = useState({ mangrove: 0.75 })
  const aoi = useApi('/api/aoi')
  const scenes = useApi('/api/scenes?processed=true&page=1&page_size=100')
  const sceneItems = scenes.data?.items || []
  const effectiveDate = selectedDate || sceneItems[0]?.date_utc || ''
  const layerData = useApi(
    effectiveDate ? `/api/map/layers?date=${encodeURIComponent(effectiveDate)}` : '/api/map/layers',
  )
  const sameCompareDate = Boolean(compareFrom && compareTo && compareFrom.slice(0, 10) === compareTo.slice(0, 10))
  const compare = useApi(
    compareFrom && compareTo && !sameCompareDate
      ? `/api/compare?from=${encodeURIComponent(compareFrom)}&to=${encodeURIComponent(compareTo)}`
      : null,
  )
  const features = aoi.data?.features || []
  const layers = layerData.data?.layers || []
  const hasLayers = layers.some((layer) => layer.available)

  if (aoi.loading || scenes.loading) {
    return <Skeleton height={compact ? 260 : 480} label="Loading map" />
  }
  if (aoi.error) return <ErrorState error={aoi.error} retry={aoi.retry} />

  const formatSceneOption = (scene) => {
    const label = formatDate(scene.date_utc || scene.scene_id)
    const tide = scene.tide_level_m != null ? ` · Tide ${formatTide(scene.tide_level_m)}` : ''
    return `${label}${tide}${!scene.processed ? ' — not processed' : ''}`
  }

  return (
    <div className={compact ? 'map-view compact-map-view' : 'map-view'}>
      <div className="map-toolbar" aria-label="Map controls">
        <label>
          Basemap
          <select value={basemap} onChange={(event) => setBasemap(event.target.value)}>
            <option value="osm">Street map</option>
            <option value="imagery">Satellite imagery</option>
          </select>
        </label>
        <label>
          Scene date
          <select value={selectedDate} onChange={(event) => setSelectedDate(event.target.value)}>
            <option value="">Latest available</option>
            {sceneItems.map((scene) => (
              <option key={scene.scene_id} value={scene.date_utc} disabled={!scene.processed}>
                {formatSceneOption(scene)}
              </option>
            ))}
          </select>
        </label>
        {!compact && (
          <>
            <label>
              Compare from
              <select value={compareFrom} onChange={(event) => setCompareFrom(event.target.value)}>
                <option value="">Select baseline…</option>
                {sceneItems.map((scene) => (
                  <option key={`from-${scene.scene_id}`} value={scene.date_utc}>
                    {formatSceneOption(scene)}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Compare to
              <select value={compareTo} onChange={(event) => setCompareTo(event.target.value)}>
                <option value="">Select current…</option>
                {sceneItems.map((scene) => (
                  <option key={`to-${scene.scene_id}`} value={scene.date_utc}>
                    {formatSceneOption(scene)}
                  </option>
                ))}
              </select>
            </label>
          </>
        )}
      </div>

      {sameCompareDate && (
        <div className="notice warning">Select two different scene dates to check tide compatibility.</div>
      )}
      {compare.data && (
        compare.data.compatible ? (
          <div className="notice success">
            <strong>Tide-compatible pair:</strong> tide difference is{' '}
            {compare.data.tide_diff_m == null ? 'unavailable' : `${Math.abs(compare.data.tide_diff_m).toFixed(2)} m`} (within the 0.50 m threshold).
          </div>
        ) : (
          <div className="notice warning">
            <strong>Not tide-compatible:</strong>{' '}
            {compare.data.reason_if_not || 'These scenes differ by more than 0.50 m of tide.'}
          </div>
        )
      )}

      <div className="leaflet-shell">
        <MapContainer center={[24.77, 67.15]} zoom={12} scrollWheelZoom={!compact} keyboard>
          {basemap === 'osm' ? (
            <TileLayer
              attribution="&copy; OpenStreetMap contributors"
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
          ) : (
            <TileLayer
              attribution="Tiles &copy; Esri; Sources: Esri, Maxar, Earthstar Geographics"
              url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
            />
          )}
          {features.map((feature, index) => (
            <GeoJSON
              key={`aoi-${index}`}
              data={feature}
              pathOptions={{ color: '#1f6f50', fillColor: '#64a67d', fillOpacity: 0.06, weight: 2, dashArray: '5 4' }}
            />
          ))}
          {layers.map((layer) => {
            if (!layer.available || !layer.url) return null
            const opacity = opacities[layer.id] ?? 0
            if (opacity <= 0) return null
            if (layer.kind === 'image' && layerData.data?.bounds?.length === 4) {
              return (
                <ImageOverlay
                  key={`${layer.id}-${effectiveDate}`}
                  url={resolveApiUrl(layer.url)}
                  bounds={[
                    [layerData.data.bounds[1], layerData.data.bounds[0]],
                    [layerData.data.bounds[3], layerData.data.bounds[2]],
                  ]}
                  opacity={opacity}
                />
              )
            }
            if (layer.kind === 'geojson') {
              return <GeoJsonOverlay key={`${layer.id}-${effectiveDate}`} layer={layer} opacity={opacity} />
            }
            return null
          })}
          <FitBounds bounds={layerData.data?.bounds} features={features} />
          <ScaleControl position="bottomleft" />
        </MapContainer>
      </div>

      <div className="map-footer-panel" aria-label="Map layers and legend">
        {!layers.length && !layerData.loading && (
          <span className="muted-text">No processed overlays found for this date. Showing the Korangi Creek AOI boundary only.</span>
        )}
        {hasLayers && (
          <div className="layer-toggle-row">
            {layers.map((layer) => {
              const value = opacities[layer.id] ?? 0
              const enabled = value > 0
              return (
                <div className={`layer-chip ${enabled ? 'active' : ''}`} key={layer.id}>
                  <label className="layer-chip-check">
                    <input
                      type="checkbox"
                      checked={enabled}
                      disabled={!layer.available}
                      onChange={(event) =>
                        setOpacities({ ...opacities, [layer.id]: event.target.checked ? 0.75 : 0 })
                      }
                    />
                    <span>{layer.label}</span>
                    {!layer.available && <small>not available</small>}
                  </label>
                  {layer.available && enabled && !compact && (
                    <input
                      aria-label={`${layer.label} opacity`}
                      type="range"
                      min="0.1"
                      max="1"
                      step="0.05"
                      value={value}
                      onChange={(event) =>
                        setOpacities({ ...opacities, [layer.id]: Number(event.target.value) })
                      }
                    />
                  )}
                </div>
              )
            })}
          </div>
        )}
        <div className="map-legend-inline">
          <span><i className="legend-swatch swatch-aoi" />Study area (AOI)</span>
          <span><i className="legend-swatch swatch-mangrove" />Mapped mangrove cover</span>
          {!compact && <span><i className="legend-swatch swatch-channel" />Tidal channels</span>}
          {!compact && <span><i className="legend-swatch swatch-change" />Persistent changes</span>}
        </div>
      </div>
    </div>
  )
}
