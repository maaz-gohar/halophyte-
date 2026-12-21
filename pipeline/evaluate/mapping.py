import argparse
import json
from pathlib import Path

import numpy as np
import rasterio
from shapely.geometry import shape


CLASSES = ("mangrove", "water", "mudflat_bare", "other_vegetation", "built_up")


def safe_ratio(numerator: np.ndarray, denominator: np.ndarray) -> np.ndarray:
    denominator = denominator.astype(np.float32)
    return np.divide(
        numerator,
        denominator,
        out=np.zeros_like(numerator, dtype=np.float32),
        where=denominator != 0,
    )


def spectral_indices(raster_path: str | Path) -> dict[str, np.ndarray]:
    with rasterio.open(raster_path) as source:
        descriptions = [description or "" for description in source.descriptions]
        index = {description: i for i, description in enumerate(descriptions)}
        missing = [band for band in ("B2", "B3", "B4", "B8", "B11", "B12", "SCL") if band not in index]
        if missing:
            raise ValueError(f"Missing required bands: {missing}")
        tags = source.tags()
        if tags.get("reflectance_normalized") != "true":
            raise ValueError(
                "Reflectance is not normalized. Re-export or normalize L2A bands "
                "before computing spectral indices."
            )
        blue = source.read(index["B2"] + 1).astype(np.float32)
        green = source.read(index["B3"] + 1).astype(np.float32)
        red = source.read(index["B4"] + 1).astype(np.float32)
        nir = source.read(index["B8"] + 1).astype(np.float32)
        swir1 = source.read(index["B11"] + 1).astype(np.float32)
        swir2 = source.read(index["B12"] + 1).astype(np.float32)
        scl = source.read(index["SCL"] + 1).astype(np.uint16)

    ndvi = safe_ratio(nir - red, nir + red)
    ndwi = safe_ratio(green - nir, green + nir)
    mndwi = safe_ratio(green - swir1, green + swir1)
    mangrove_index = safe_ratio(nir - swir1, nir + swir1)
    return {
        "B2": blue,
        "B3": green,
        "B4": red,
        "B8": nir,
        "B11": swir1,
        "B12": swir2,
        "NDVI": ndvi,
        "NDWI": ndwi,
        "MNDWI": mndwi,
        # Mangrove-specific spectral contrast adapted from published vegetation/SWIR indices.
        "MangroveIndex": mangrove_index,
        "SCL": scl,
    }


def load_labels(path: str | Path) -> list[dict]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("type") != "FeatureCollection":
        raise ValueError("Labels must be a GeoJSON FeatureCollection")
    valid = []
    for feature in payload.get("features", []):
        label = feature.get("properties", {}).get("class")
        if label not in CLASSES:
            raise ValueError(f"Invalid or missing label class: {label}")
        valid.append(feature)
    return valid


def spatial_block_split(
    labels: list[dict],
    block_width_deg: float = 0.02,
    block_height_deg: float = 0.02,
) -> dict[str, list[dict]]:
    if block_width_deg <= 0 or block_height_deg <= 0:
        raise ValueError("Spatial block sizes must be positive")
    splits = {"train": [], "validation": [], "test": []}
    split_names = ("train", "validation", "test")
    for feature in labels:
        bounds = shape(feature["geometry"]).bounds
        center_x = (bounds[0] + bounds[2]) / 2.0
        center_y = (bounds[1] + bounds[3]) / 2.0
        block_x = int(center_x / block_width_deg)
        block_y = int(center_y / block_height_deg)
        split = split_names[(block_x * 3 + block_y) % 3]
        splits[split].append(feature)
    return splits


def rasterize_label_mask(
    raster_path: str | Path,
    features: list[dict],
    label: str,
) -> np.ndarray:
    with rasterio.open(raster_path) as source:
        shapes = [
            (feature["geometry"], 1)
            for feature in features
            if feature["properties"].get("class") == label
        ]
        if not shapes:
            return np.zeros((source.height, source.width), dtype=np.uint8)
        return rasterio.features.geometry_mask(
            shapes,
            out_shape=(source.height, source.width),
            transform=source.transform,
            invert=True,
        ).astype(np.uint8)


def threshold_mangrove_mask(indices: dict[str, np.ndarray]) -> np.ndarray:
    return (
        (indices["NDVI"] > 0.18)
        & (indices["NDWI"] < 0.20)
        & (indices["MangroveIndex"] > 0.10)
    ).astype(np.uint8)


def binary_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    y_true = y_true.ravel().astype(np.uint8)
    y_pred = y_pred.ravel().astype(np.uint8)
    tn = int(np.count_nonzero((y_true == 0) & (y_pred == 0)))
    fp = int(np.count_nonzero((y_true == 0) & (y_pred == 1)))
    fn = int(np.count_nonzero((y_true == 1) & (y_pred == 0)))
    tp = int(np.count_nonzero((y_true == 1) & (y_pred == 1)))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0
    )
    matrix = np.array([[tn, fp], [fn, tp]])
    return {
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "f1": round(f1, 6),
        "iou": round(
            tp / (tp + fp + fn)
            if (tp + fp + fn)
            else 0.0,
            6,
        ),
        "confusion_matrix": matrix.tolist(),
    }


def rf_feature_matrix(indices: dict[str, np.ndarray]) -> np.ndarray:
    names = ("B2", "B3", "B4", "B8", "B11", "B12", "NDVI", "NDWI", "MNDWI", "MangroveIndex")
    return np.stack([indices[name].ravel() for name in names], axis=1)


def labelled_pixels_for_split(
    raster_path: str | Path,
    features: list[dict],
    maximum_per_raster: int = 50000,
) -> tuple[np.ndarray, np.ndarray]:
    indices = spectral_indices(raster_path)
    feature_matrix = rf_feature_matrix(indices)
    with rasterio.open(raster_path) as source:
        scl = indices["SCL"].astype(np.int16)
        valid = ~np.isin(scl, (3, 8, 9, 10)).ravel()

    label_matrix = np.full(feature_matrix.shape[0], -1, dtype=np.int8)
    for class_index, class_name in enumerate(CLASSES):
        mask = rasterize_label_mask(raster_path, features, class_name).ravel()
        label_matrix[mask == 1] = class_index

    candidates = np.flatnonzero(valid & (label_matrix >= 0))
    if candidates.size > maximum_per_raster:
        rng = np.random.default_rng(42)
        candidates = rng.choice(candidates, maximum_per_raster, replace=False)
    return feature_matrix[candidates], label_matrix[candidates]


def binary_rf_prediction(
    model,
    indices: dict[str, np.ndarray],
) -> np.ndarray:
    features = rf_feature_matrix(indices)
    prediction = model.predict(features)
    return (prediction == CLASSES.index("mangrove")).astype(np.uint8).reshape(indices["NDVI"].shape)


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 3 mapping evaluation")
    subparsers = parser.add_subparsers(dest="command", required=True)
    mapping = subparsers.add_parser("mapping")
    mapping.add_argument("--labels", type=Path, default=Path("data/reference/labels.geojson"))
    mapping.add_argument("--rasters", nargs="+", type=Path)
    mapping.add_argument("--output", type=Path, default=Path("docs/results/mapping_results.json"))
    args = parser.parse_args()

    if args.command == "mapping":
        if not args.labels.exists():
            report = {
                "status": "unavailable",
                "reason": "No labelled reference polygons supplied",
                "results": {},
                "models": ["threshold", "random_forest"],
                "note": "No accuracy numbers are fabricated.",
            }
        else:
            features = load_labels(args.labels)
            splits = spatial_block_split(features)
            report = {
                "status": "configured",
                "label_count": len(features),
                "spatial_splits": {
                    name: len(split)
                    for name, split in splits.items()
                },
                "results": {},
                "note": "Run with georeferenced rasters to calculate metrics.",
            }
            if args.rasters:
                threshold_metrics = []
                rf_metrics = []
                train_features = []
                train_labels = []
                for raster_path in args.rasters:
                    features, labels = labelled_pixels_for_split(
                        raster_path,
                        splits["train"],
                    )
                    if features.size:
                        train_features.append(features)
                        train_labels.append(labels)
                if train_features:
                    try:
                        from sklearn.ensemble import RandomForestClassifier
                    except ImportError as exc:
                        raise RuntimeError(
                            "scikit-learn is not loadable in this environment"
                        ) from exc
                    try:
                        model = RandomForestClassifier(
                            n_estimators=200,
                            random_state=42,
                            class_weight="balanced",
                            n_jobs=-1,
                        )
                        model.fit(
                            np.concatenate(train_features),
                            np.concatenate(train_labels),
                        )
                    except (OSError, ImportError) as exc:
                        raise RuntimeError(
                            "Random Forest native runtime is blocked; threshold evaluation can still run"
                        ) from exc
                else:
                    model = None

                for raster_path in args.rasters:
                    indices = spectral_indices(raster_path)
                    threshold = threshold_mangrove_mask(indices)
                    mangrove = rasterize_label_mask(raster_path, splits["test"], "mangrove")
                    threshold_metrics.append(binary_metrics(mangrove, threshold))
                    if model is not None:
                        rf_prediction = binary_rf_prediction(model, indices)
                        rf_metrics.append(binary_metrics(mangrove, rf_prediction))
                report["results"]["threshold"] = threshold_metrics
                report["results"]["random_forest"] = rf_metrics

        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
