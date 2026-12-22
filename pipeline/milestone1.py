import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import rasterio
from rasterio.features import geometry_mask, shapes
from rasterio.transform import Affine
from rasterio.warp import transform_geom
from scipy.ndimage import uniform_filter
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, precision_recall_fscore_support

from pipeline.tide.providers import HarmonicTideProvider


CLASSES = ("mangrove", "water", "mudflat_bare", "other_vegetation", "built_up")
BASE_FEATURES = ("B2", "B3", "B4", "B8", "B11", "B12", "NDVI", "NDWI", "MNDWI")
CLOUD_CLASSES = {3, 8, 9, 10}
BLOCK_SIZE = 0.02


def safe_ratio(numerator, denominator):
    return np.divide(
        numerator,
        denominator,
        out=np.zeros_like(numerator, dtype=np.float32),
        where=denominator != 0,
    )


def indices(raster_path):
    with rasterio.open(raster_path) as src:
        names = {name: i + 1 for i, name in enumerate(src.descriptions)}
        missing = [name for name in (*BASE_FEATURES[:6], "SCL") if name not in names]
        if missing:
            raise ValueError(f"Mosaic missing required bands: {missing}")
        bands = {name: src.read(names[name]).astype(np.float32) for name in BASE_FEATURES[:6]}
        scl = src.read(names["SCL"]).astype(np.uint16)
    ndvi = safe_ratio(bands["B8"] - bands["B4"], bands["B8"] + bands["B4"])
    ndwi = safe_ratio(bands["B3"] - bands["B8"], bands["B3"] + bands["B8"])
    mndwi = safe_ratio(bands["B3"] - bands["B11"], bands["B3"] + bands["B11"])
    base = {**bands, "NDVI": ndvi, "NDWI": ndwi, "MNDWI": mndwi}
    return base, scl


def feature_matrix(raster_path):
    base, scl = indices(raster_path)
    arrays = []
    for name in BASE_FEATURES:
        values = base[name]
        arrays.append(values.ravel())
        arrays.append(uniform_filter(values, size=3, mode="nearest").ravel())
    return np.stack(arrays, axis=1).astype(np.float32), base, scl


def polygon_bounds(feature):
    return shape(feature["geometry"]).bounds


def block_key(feature):
    bounds = polygon_bounds(feature)
    center_x = (bounds[0] + bounds[2]) / 2
    center_y = (bounds[1] + bounds[3]) / 2
    return (int(np.floor(center_x / BLOCK_SIZE)), int(np.floor(center_y / BLOCK_SIZE)))


def assign_blocks(features):
    blocks = defaultdict(set)
    for feature in features:
        key = block_key(feature)
        blocks[key].add(feature["properties"]["class"])
    ordered = sorted(blocks)
    seeded = sorted(
        ordered,
        key=lambda key: hashlib.sha256(f"{key[0]},{key[1]}".encode()).digest(),
    )
    split_for_block = {}
    for index, key in enumerate(seeded):
        position = index / max(len(seeded), 1)
        split_for_block[key] = "train" if position < 0.70 else ("validation" if position < 0.85 else "test")
    splits = defaultdict(list)
    for feature in features:
        splits[split_for_block[block_key(feature)]].append(feature)
    return dict(splits), split_for_block, blocks


def load_valid_labels(path, raster_path):
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("type") != "FeatureCollection":
        raise ValueError("Labels must be a GeoJSON FeatureCollection")
    with rasterio.open(raster_path) as src:
        _, scl = indices(raster_path)
        valid_features = []
        rejected = Counter()
        for feature in payload.get("features", []):
            label = feature.get("properties", {}).get("class")
            if label not in CLASSES:
                rejected["unknown_class"] += 1
                continue
            geom = shape(feature["geometry"])
            projected_geom = shape(transform_geom("EPSG:4326", src.crs, geom.__geo_interface__))
            bounds = projected_geom.bounds
            if bounds[0] < src.bounds.left or bounds[2] > src.bounds.right or bounds[1] < src.bounds.bottom or bounds[3] > src.bounds.top:
                rejected["outside_raster"] += 1
                continue
            mask = geometry_mask([mapping(projected_geom)], out_shape=scl.shape, transform=src.transform, invert=True)
            mask &= np.isin(scl, (0, *CLOUD_CLASSES), invert=True)
            if not mask.any():
                rejected["nodata_or_cloud"] += 1
                continue
            valid_features.append(feature)
    return valid_features, rejected


def rasterize_classes(raster_path, features):
    with rasterio.open(raster_path) as src:
        height, width = src.height, src.width
        transform = src.transform
    result = np.full((height, width), -1, dtype=np.int16)
    for class_index, label in enumerate(CLASSES):
        geometries = []
        for feature in features:
            if feature["properties"]["class"] == label:
                geom = shape(feature["geometry"])
                projected = transform_geom("EPSG:4326", src.crs, geom.__geo_interface__)
                geometries.append(projected)
        if geometries:
            mask = geometry_mask(
                geometries,
                out_shape=(height, width),
                transform=transform,
                invert=True,
            )
            result[mask] = class_index
    return result


def extract_samples(raster_path, features, maximum=120000):
    matrix, _, scl = feature_matrix(raster_path)
    labels = rasterize_classes(raster_path, features).ravel()
    _, height_width = matrix.shape
    valid = (labels >= 0) & ~np.isin(scl.ravel(), (0, *CLOUD_CLASSES))
    candidates = np.flatnonzero(valid)
    if candidates.size > maximum:
        rng = np.random.default_rng(42)
        candidates = rng.choice(candidates, maximum, replace=False)
    return matrix[candidates], labels[candidates]


def threshold_mangrove(base):
    return (
        (base["NDVI"] > 0.18)
        & (base["NDWI"] < 0.20)
        & (base["MNDWI"] < 0.35)
    ).astype(np.uint8)


def binary_metrics(y_true, y_pred):
    tn, fp, fn, tp = 0, 0, 0, 0
    tn = int(np.count_nonzero((y_true == 0) & (y_pred == 0)))
    fp = int(np.count_nonzero((y_true == 0) & (y_pred == 1)))
    fn = int(np.count_nonzero((y_true == 1) & (y_pred == 0)))
    tp = int(np.count_nonzero((y_true == 1) & (y_pred == 1)))
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
    iou = tp / (tp + fp + fn) if tp + fp + fn else 0
    return {
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "f1": round(f1, 6),
        "iou": round(iou, 6),
        "confusion_matrix": [[tn, fp], [fn, tp]],
    }


def mask_to_geojson(raster_path, mask, class_name):
    with rasterio.open(raster_path) as src:
        transform = src.transform
    geometries = []
    for geom, value in shapes(mask.astype(np.uint8), mask=mask.astype(np.uint8), transform=transform):
        if value:
            geometries.append(shape(geom))
    if not geometries:
        return {"type": "FeatureCollection", "features": []}
    merged = unary_union(geometries).buffer(0).simplify(0.00008, preserve_topology=True)
    features = []
    polygons = [merged] if merged.geom_type == "Polygon" else list(merged.geoms)
    for polygon in polygons:
        features.append({
            "type": "Feature",
            "properties": {"class": class_name, "is_demo": False},
            "geometry": mapping(polygon),
        })
    return {"type": "FeatureCollection", "features": features}


def transparent_overlay(raster_path, mask, color):
    with rasterio.open(raster_path) as src:
        height, width = src.height, src.width
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[..., 0:3] = np.array(color, dtype=np.uint8)
    rgba[..., 3] = (mask.astype(np.uint8) * 220)
    from PIL import Image
    return Image.fromarray(rgba, mode="RGBA")


def aoi_geometry():
    payload = json.loads(Path("data/aoi.geojson").read_text(encoding="utf-8"))
    geometries = [shape(feature["geometry"]) for feature in payload["features"]]
    return unary_union(geometries)


def write_products(raster_path, date, model, output_root):
    matrix, base, scl = feature_matrix(raster_path)
    flat = model.predict(matrix)
    with rasterio.open(raster_path) as src:
        shape_out = (src.height, src.width)
        valid = ~np.isin(scl, (0, *CLOUD_CLASSES))
        transform = src.transform
    predicted = flat.reshape(shape_out)
    mangrove = (predicted == CLASSES.index("mangrove")) & valid
    water = (predicted == CLASSES.index("water")) & valid
    aoi = aoi_geometry()
    with rasterio.open(raster_path) as src:
        projected_aoi = shape(transform_geom("EPSG:4326", src.crs, aoi.__geo_interface__))
        clipped = geometry_mask([mapping(projected_aoi)], out_shape=shape_out, transform=transform, invert=True)
    mangrove &= clipped
    water &= clipped

    from rasterio.transform import array_bounds
    date_dir = output_root / "overlays" / date
    date_dir.mkdir(parents=True, exist_ok=True)
    with rasterio.open(raster_path) as src:
        profile = src.profile.copy()
    profile.update(dtype=rasterio.uint8, count=1, compress="deflate", nodata=0)
    mask_dir = output_root / date
    mask_dir.mkdir(parents=True, exist_ok=True)
    with rasterio.open(mask_dir / "mangrove_mask.tif", "w", **profile) as dst:
        dst.write(mangrove.astype(rasterio.uint8), 1)
        dst.update_tags(data_status="real", class_name="mangrove")
    with rasterio.open(mask_dir / "water_mask.tif", "w", **profile) as dst:
        dst.write(water.astype(rasterio.uint8), 1)
        dst.update_tags(data_status="real", class_name="water")

    pixel_area_ha = abs(transform.a * transform.e) / 10000
    date_dir = output_root / "overlays" / date
    date_dir.mkdir(parents=True, exist_ok=True)
    overlay_mangrove = transparent_overlay(raster_path, mangrove, (34, 139, 84))
    overlay_mangrove.save(date_dir / "mangrove.png")
    overlay_water = transparent_overlay(raster_path, water, (30, 144, 255))
    overlay_water.save(date_dir / "water.png")

    mangrove_geo = mask_to_geojson(raster_path, mangrove, "mangrove")
    water_geo = mask_to_geojson(raster_path, water, "water")
    (date_dir / "mangrove.geojson").write_text(json.dumps(mangrove_geo), encoding="utf-8")
    (date_dir / "water.geojson").write_text(json.dumps(water_geo), encoding="utf-8")
    (date_dir / "channels.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": []}), encoding="utf-8")
    (date_dir / "changes.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": []}), encoding="utf-8")

    with rasterio.open(raster_path) as src:
        west, south, east, north = rasterio.warp.transform_bounds(src.crs, "EPSG:4326", *src.bounds)
    bounds = [west, south, east, north]
    (date_dir / "bounds.json").write_text(json.dumps({"bounds": bounds}), encoding="utf-8")

    aoi_nodata = np.count_nonzero((~valid) & clipped) / max(np.count_nonzero(clipped), 1) * 100
    with rasterio.open(raster_path) as src:
        scl = src.read((src.descriptions.index("SCL") + 1))
    aoi_cloud = np.count_nonzero(np.isin(scl, (3, 8, 9, 10)) & clipped) / max(np.count_nonzero(clipped), 1) * 100
    quality_score = max(0.0, 100.0 - aoi_cloud - aoi_nodata)
    tide = HarmonicTideProvider("data/tide/harmonic_model.json").tide_level(f"{date}T06:12:00Z")
    return {
        "mangrove_area_ha": round(float(np.count_nonzero(mangrove) * pixel_area_ha), 6),
        "water_area_ha": round(float(np.count_nonzero(water) * pixel_area_ha), 6),
        "aoi_cloud_pct": round(float(aoi_cloud), 6),
        "nodata_pct": round(float(aoi_nodata), 6),
        "quality_score": round(float(quality_score), 6),
        "bounds": bounds,
        "tide": tide,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--labels", default="data/reference/labels_polygons.geojson")
    parser.add_argument("--rasters", nargs="+", default=[
        "data/raw/monthly_mosaics/2025-03-08_mosaic_7band.tif",
        "data/raw/monthly_mosaics/2025-04-02_mosaic_7band.tif",
        "data/raw/monthly_mosaics/2025-04-27_mosaic_7band.tif",
    ])
    parser.add_argument("--output", default="docs/results/mapping_results.json")
    args = parser.parse_args()

    for raster in args.rasters:
        if not Path(raster).exists():
            raise FileNotFoundError(raster)

    train_raster = args.rasters[0]
    features, rejected = load_valid_labels(args.labels, train_raster)
    splits, split_for_block, blocks = assign_blocks(features)

    class_counts = Counter(feature["properties"]["class"] for feature in features)
    block_counts = Counter()
    block_counts_per_class = {name: set() for name in CLASSES}
    for feature in features:
        name = feature["properties"]["class"]
        block_counts_per_class[name].add(block_key(feature))
    class_blocks = {name: len(values) for name, values in block_counts_per_class.items()}

    x_train, y_train = extract_samples(train_raster, splits["train"])
    x_validation, y_validation = extract_samples(train_raster, splits["validation"])
    x_test, y_test = extract_samples(train_raster, splits["test"])
    if not len(x_train) or not len(x_test):
        raise RuntimeError("Insufficient training or test pixels after spatial split")

    rf = RandomForestClassifier(
        n_estimators=300,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    rf.fit(x_train, y_train)

    test_matrix, base, scl = feature_matrix(train_raster)
    test_labels = rasterize_classes(train_raster, splits["test"]).ravel()
    valid = (test_labels >= 0) & ~np.isin(scl.ravel(), (0, *CLOUD_CLASSES))
    y_test_full = test_labels[valid]
    y_rf_full = rf.predict(test_matrix[valid])
    mangrove_index = CLASSES.index("mangrove")
    threshold_full = threshold_mangrove(base).ravel()[valid]
    threshold_true = (y_test_full == mangrove_index).astype(np.uint8)

    precision, recall, f1, support = precision_recall_fscore_support(
        y_test_full,
        y_rf_full,
        labels=list(range(len(CLASSES))),
        zero_division=0,
    )
    iou = []
    cm = confusion_matrix(y_test_full, y_rf_full, labels=list(range(len(CLASSES))))
    for index in range(len(CLASSES)):
        true_positive = cm[index, index]
        union = cm[index, :].sum() + cm[:, index].sum() - true_positive
        iou.append(true_positive / union if union else 0)

    per_class = {}
    for index, name in enumerate(CLASSES):
        test_features = sum(
            feature["properties"]["class"] == name
            for feature in splits["test"]
        )
        test_blocks = len({
            block_key(feature)
            for feature in splits["test"]
            if feature["properties"]["class"] == name
        })
        per_class[name] = {
            "precision": round(float(precision[index]), 6),
            "recall": round(float(recall[index]), 6),
            "f1": round(float(f1[index]), 6),
            "iou": round(float(iou[index]), 6),
            "support": int(support[index]),
            "test_features": int(test_features),
            "test_blocks": int(test_blocks),
            "weak": bool(support[index] < 60 or class_blocks[name] < 8),
        }

    weak = [name for name in CLASSES if per_class[name]["weak"]]
    report = {
        "status": "real",
        "generated_at": None,
        "label_validation": {
            "label_count": len(features),
            "rejected": dict(rejected),
            "class_counts": dict(class_counts),
            "block_size_degrees": BLOCK_SIZE,
            "block_counts": class_blocks,
            "split_counts": {name: len(rows) for name, rows in splits.items()},
            "weak_classes": weak,
        },
        "threshold_baseline_mangrove": binary_metrics(threshold_true, threshold_full),
        "random_forest": {
            "features": [f"{name}" for name in BASE_FEATURES] + [f"{name}_3x3_mean" for name in BASE_FEATURES],
            "parameters": {"n_estimators": 300, "class_weight": "balanced", "random_state": 42},
            "test_blocks_only": True,
            "per_class": per_class,
            "confusion_matrix": cm.tolist(),
            "confusion_matrix_labels": list(CLASSES),
        },
        "products": {},
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")

    markdown = ["# Mapping report", "", "## Label and split validation", ""]
    markdown.append(f"- Valid labels: {len(features)}")
    markdown.append(f"- Rejected: {dict(rejected)}")
    markdown.append("- Test evaluation uses test blocks only; test blocks were not used for tuning.")
    markdown.append("")
    markdown.append("## Random Forest test metrics")
    markdown.append("")
    markdown.append("| Class | Precision | Recall | F1 | IoU | Test pixels | Test features | Test blocks |")
    markdown.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for name in CLASSES:
        metrics = per_class[name]
        markdown.append(
            f"| {name} | {metrics['precision']:.6f} | {metrics['recall']:.6f} | "
            f"{metrics['f1']:.6f} | {metrics['iou']:.6f} | {metrics['support']} | "
            f"{metrics['test_features']} | {metrics['test_blocks']} |"
        )
    markdown.append("")
    markdown.append("## Threshold baseline: mangrove versus non-mangrove")
    markdown.append("")
    baseline = report["threshold_baseline_mangrove"]
    markdown.append(
        f"- Precision: {baseline['precision']:.6f}; Recall: {baseline['recall']:.6f}; "
        f"F1: {baseline['f1']:.6f}; IoU: {baseline['iou']:.6f}"
    )
    markdown.append("")
    markdown.append("## Weak classes and next labels")
    for name in weak:
        markdown.append(f"- {name}: fewer than 8 blocks or 60 test samples; add spatially separated samples.")
    Path("docs/results/mapping_report.md").write_text("\n".join(markdown), encoding="utf-8")

    output_root = Path("data/processed")
    output_root.mkdir(parents=True, exist_ok=True)
    scene_rows = []
    for raster in args.rasters:
        date = Path(raster).name[:10]
        manifest = json.loads(Path("data/raw/monthly_mosaics/manifest.json").read_text(encoding="utf-8"))
        record = next((row for row in manifest["exports"] if row["acquisition_date"] == date), {})
        products = write_products(raster, date, rf, output_root)
        scene_rows.append({
            "scene_id": f"S2_MOSAIC_{date}",
            "date_utc": f"{date}T06:12:00Z",
            "aoi_cloud_pct": products["aoi_cloud_pct"],
            "nodata_pct": products["nodata_pct"],
            "tide_level_m": products["tide"]["tide_level_m"],
            "tide_source": products["tide"]["tide_source"],
            "tide_status": products["tide"]["tide_status"],
            "usable": products["aoi_cloud_pct"] <= 30 and products["nodata_pct"] <= 10,
            "processed": True,
            "quality_score": products["quality_score"],
            "mangrove_area_ha": products["mangrove_area_ha"],
            "water_area_ha": products["water_area_ha"],
            "channel_total_length_m": None,
            "channel_status": "provisional",
            "is_demo": False,
        })
        report["products"][date] = products

    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    summary = output_root / "scene_summary.csv"
    fieldnames = list(scene_rows[0].keys())
    with summary.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(scene_rows)
    print(json.dumps({
        "label_validation": report["label_validation"],
        "random_forest_per_class": per_class,
        "threshold_baseline": baseline,
        "areas": {row["date"] if "date" in row else row["scene_id"]: row for row in scene_rows},
    }, indent=2))


if __name__ == "__main__":
    main()
