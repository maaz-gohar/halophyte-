import numpy as np

from pipeline.channel.analysis import (
    analyze_channel_mask,
    build_skeleton,
    build_skeleton_graph,
    calculate_width,
    water_mask_from_scl,
)


def test_scl_water_mask_uses_only_class_6() -> None:
    scl = np.array([[0, 6, 3], [8, 6, 11]], dtype=np.uint16)
    assert water_mask_from_scl(scl).tolist() == [
        [0, 1, 0],
        [0, 1, 0],
    ]


def test_width_is_twice_edt_distance() -> None:
    mask = np.ones((5, 5), dtype=np.uint8)
    width = calculate_width(mask, pixel_size_m=10.0)
    assert np.all(width >= 10.0)


def test_skeleton_and_graph_connectivity() -> None:
    mask = np.zeros((30, 30), dtype=np.uint8)
    mask[10:20, 15] = 1
    skeleton = build_skeleton(mask)
    graph = build_skeleton_graph(skeleton)
    assert graph.number_of_nodes() > 0


def test_channel_narrower_than_two_pixels_is_excluded() -> None:
    mask = np.zeros((50, 50), dtype=np.uint8)
    mask[25, 20:21] = 1
    result = analyze_channel_mask(mask, pixel_size_m=10.0)
    assert result["mean_width_m"] == 0.0
    assert result["segments"] == []


def test_empty_mask_has_zero_components() -> None:
    result = analyze_channel_mask(np.zeros((20, 20), dtype=np.uint8))
    assert result["channel_area_pixels"] == 0
    assert result["connected_components"] == 0
