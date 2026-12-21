CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS scenes (
    id UUID PRIMARY KEY,
    scene_id TEXT NOT NULL UNIQUE,
    acquired_at_utc TIMESTAMPTZ NOT NULL,
    tile TEXT,
    tile_cloud_pct DOUBLE PRECISION,
    scl_aoi_cloud_pct DOUBLE PRECISION,
    usable BOOLEAN NOT NULL DEFAULT FALSE,
    quality_score DOUBLE PRECISION,
    tide_level_m DOUBLE PRECISION,
    tide_source TEXT,
    raster_path TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE scenes ADD COLUMN IF NOT EXISTS scl_aoi_cloud_pct DOUBLE PRECISION;
ALTER TABLE scenes ADD COLUMN IF NOT EXISTS nodata_pct DOUBLE PRECISION;
ALTER TABLE scenes ADD COLUMN IF NOT EXISTS tide_status TEXT;
ALTER TABLE scenes ADD COLUMN IF NOT EXISTS processed BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE scenes ADD COLUMN IF NOT EXISTS is_demo BOOLEAN NOT NULL DEFAULT FALSE;

CREATE TABLE IF NOT EXISTS mangrove_maps (
    id UUID PRIMARY KEY,
    scene_id UUID NOT NULL REFERENCES scenes(id) ON DELETE CASCADE,
    area_ha DOUBLE PRECISION,
    geom GEOMETRY(MultiPolygon, 4326),
    model_version TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS channel_maps (
    id UUID PRIMARY KEY,
    scene_id UUID NOT NULL REFERENCES scenes(id) ON DELETE CASCADE,
    geom GEOMETRY(MultiLineString, 4326),
    total_length_m DOUBLE PRECISION,
    mean_width_m DOUBLE PRECISION,
    connected_components INTEGER,
    model_version TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS channel_segments (
    id UUID PRIMARY KEY,
    scene_id UUID NOT NULL REFERENCES scenes(id) ON DELETE CASCADE,
    geom GEOMETRY(LineString, 4326),
    width_m DOUBLE PRECISION,
    connected BOOLEAN,
    model_version TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS changes (
    id UUID PRIMARY KEY,
    type TEXT NOT NULL CHECK (type IN (
        'mangrove_loss', 'mangrove_gain',
        'channel_narrowing', 'channel_disconnection'
    )),
    geom GEOMETRY(Geometry, 4326),
    area_ha DOUBLE PRECISION,
    first_observed TIMESTAMPTZ,
    last_observed TIMESTAMPTZ,
    observations_count INTEGER NOT NULL DEFAULT 0,
    persistent BOOLEAN NOT NULL DEFAULT FALSE,
    confidence DOUBLE PRECISION,
    confidence_breakdown JSONB,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    from_scene UUID REFERENCES scenes(id),
    to_scene UUID REFERENCES scenes(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS relationships (
    id UUID PRIMARY KEY,
    channel_change_id UUID NOT NULL REFERENCES changes(id) ON DELETE CASCADE,
    mangrove_change_id UUID NOT NULL REFERENCES changes(id) ON DELETE CASCADE,
    channel_first_observed TIMESTAMPTZ,
    vegetation_decline_first_observed TIMESTAMPTZ,
    order_ok BOOLEAN,
    distance_m DOUBLE PRECISION,
    support_score DOUBLE PRECISION,
    explanation TEXT,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS alerts (
    id UUID PRIMARY KEY,
    site_id TEXT,
    priority TEXT NOT NULL CHECK (priority IN ('LOW', 'REVIEW', 'HIGH')),
    status TEXT NOT NULL DEFAULT 'needs_review' CHECK (status IN (
        'needs_review', 'confirmed', 'dismissed', 'monitoring'
    )),
    confidence DOUBLE PRECISION,
    reason_text TEXT,
    evidence JSONB,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS alert_notes (
    id UUID PRIMARY KEY,
    alert_id UUID NOT NULL REFERENCES alerts(id) ON DELETE CASCADE,
    author TEXT,
    note TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS model_runs (
    id UUID PRIMARY KEY,
    model_name TEXT NOT NULL,
    version TEXT,
    params JSONB,
    metrics JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS pipeline_runs (
    id UUID PRIMARY KEY,
    status TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    details JSONB
);

CREATE TABLE IF NOT EXISTS scene_products (
    id UUID PRIMARY KEY,
    scene_id TEXT NOT NULL UNIQUE,
    date_utc TIMESTAMPTZ,
    mangrove_area_ha DOUBLE PRECISION,
    water_area_ha DOUBLE PRECISION,
    channel_total_length_m DOUBLE PRECISION,
    mean_width_m DOUBLE PRECISION,
    connected_components INTEGER,
    quality_score DOUBLE PRECISION,
    overlay_urls JSONB,
    bounds JSONB,
    model_version TEXT,
    is_demo BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS schema_migrations (
    filename TEXT PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE alerts ADD COLUMN IF NOT EXISTS is_demo BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE changes ADD COLUMN IF NOT EXISTS is_demo BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE relationships ADD COLUMN IF NOT EXISTS is_demo BOOLEAN NOT NULL DEFAULT FALSE;
