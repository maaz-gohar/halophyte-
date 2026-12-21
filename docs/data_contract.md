# Pipeline data contract

## `scene_summary.csv`
Required columns: `scene_id`, `date_utc`, `aoi_cloud_pct`, `nodata_pct`, `tide_level_m`, `tide_source`, `tide_status`, `usable`, `processed`, `quality_score`, `is_demo`.

## `changes.geojson`
Feature geometry is WGS84. Properties: `type`, `area_ha`, `first_observed`, `last_observed`, `observations_count`, `persistent`, `confidence`, `confidence_components`, `is_demo`.

## `alerts.json`
Rows contain `id`, `site_id`, `priority` (`HIGH|REVIEW|LOW`), `status`, `confidence`, `reason_text`, `evidence`, `is_demo`, `created_at`, `updated_at`.

## Overlay names
Overlays are stored under `data/processed/overlays/{scene_id}/` with: `mangrove.{png|geojson}`, `channels.{png|geojson}`, `changes.{png|geojson}`, and `bounds.json`. No demo rows may use `is_demo=false`.
