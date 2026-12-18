# Reference labels

Place spatially separated GeoJSON label polygons here as `labels.geojson`.
Features must use EPSG:4326 and include:

```json
{"type":"Feature","properties":{"class":"mangrove"},"geometry":{"type":"Polygon","coordinates":[...]}}
```

Allowed classes:

- `mangrove`
- `water`
- `mudflat_bare`
- `other_vegetation`
- `built_up`

Use distinct spatial blocks for training and held-out testing. Random pixel
splits are prohibited because neighbouring Sentinel-2 pixels leak information.
The Phase 3 script assigns features to train, validation, or test area blocks
and must not report accuracy without a held-out test block.