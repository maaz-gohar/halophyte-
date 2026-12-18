from pipeline.evaluate.mapping import (
    binary_metrics,
    safe_ratio,
    spatial_block_split,
    threshold_mangrove_mask,
)

import numpy as np


def test_safe_ratio_handles_zero_denominator() -> None:
    result = safe_ratio(np.array([1.0, 2.0]), np.array([0.0, 2.0]))
    assert result.tolist() == [0.0, 1.0]


def test_binary_metrics_reports_transparent_iou() -> None:
    true = np.array([[1, 1], [0, 0]])
    predicted = np.array([[1, 0], [0, 0]])
    metrics = binary_metrics(true, predicted)
    assert metrics["confusion_matrix"] == [[2, 0], [1, 1]]
    assert metrics["iou"] == 0.5


def test_threshold_requires_ndvi_ndwi_and_mangrove_index() -> None:
    indices = {
        "NDVI": np.array([[0.3], [0.3]]),
        "NDWI": np.array([[0.1], [0.3]]),
        "MangroveIndex": np.array([[0.2], [0.2]]),
    }
    mask = threshold_mangrove_mask(indices)
    assert mask.ravel().tolist() == [1, 0]


def test_spatial_split_is_deterministic() -> None:
    features = [
        {"geometry": {"type": "Polygon", "coordinates": [[[67.1, 24.75], [67.11, 24.75], [67.11, 24.76], [67.1, 24.75]]]}},
        {"geometry": {"type": "Polygon", "coordinates": [[[67.15, 24.79], [67.16, 24.79], [67.16, 24.80], [67.15, 24.79]]]}},
    ]
    first = spatial_block_split(features)
    second = spatial_block_split(features)
    assert first == second
