import argparse
import json
from pathlib import Path

import networkx as nx
import numpy as np
import rasterio
from scipy.ndimage import distance_transform_edt
from skimage.morphology import remove_small_objects, skeletonize


SCL_WATER_CLASS = 6


def water_mask_from_scl(scl: np.ndarray) -> np.ndarray:
    return (scl == SCL_WATER_CLASS).astype(np.uint8)


def calculate_width(mask: np.ndarray, pixel_size_m: float = 10.0) -> np.ndarray:
    if pixel_size_m <= 0:
        raise ValueError("pixel_size_m must be positive")
    distance = distance_transform_edt(mask) * pixel_size_m
    return distance * 2.0


def build_skeleton(mask: np.ndarray) -> np.ndarray:
    cleaned = remove_small_objects(mask.astype(bool), max_size=3)
    return skeletonize(cleaned)


def build_skeleton_graph(skeleton: np.ndarray) -> nx.Graph:
    graph = nx.Graph()
    rows, cols = np.nonzero(skeleton)
    for row, col in zip(rows, cols):
        node = (int(row), int(col))
        graph.add_node(node)
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == dc == 0:
                    continue
                neighbor = (int(row + dr), int(col + dc))
                if 0 <= neighbor[0] < skeleton.shape[0] and 0 <= neighbor[1] < skeleton.shape[1]:
                    if skeleton[neighbor]:
                        graph.add_edge(node, neighbor)
    return graph


def analyze_channel_mask(
    mask: np.ndarray,
    pixel_size_m: float = 10.0,
    minimum_visible_width_m: float = 20.0,
) -> dict:
    if mask.ndim != 2:
        raise ValueError("Channel mask must be a two-dimensional array")
    if not np.any(mask):
        return {
            "channel_area_pixels": 0,
            "channel_area_m2": 0.0,
            "total_length_m": 0.0,
            "mean_width_m": 0.0,
            "connected_components": 0,
            "segments": [],
            "skeleton": np.zeros_like(mask, dtype=bool),
            "width": np.zeros_like(mask, dtype=np.float32),
        }

    binary = mask.astype(bool)
    width = calculate_width(binary, pixel_size_m)
    skeleton = build_skeleton(binary)
    graph = build_skeleton_graph(skeleton)
    components = list(nx.connected_components(graph))

    segments = []
    skeleton_widths = []
    for component_index, component in enumerate(components, start=1):
        subgraph = graph.subgraph(component)
        pixel_count = subgraph.number_of_nodes()
        length_m = pixel_count * pixel_size_m
        local_widths = [
            float(width[row, col])
            for row, col in component
        ]
        mean_width = float(np.mean(local_widths)) if local_widths else 0.0
        if mean_width >= minimum_visible_width_m:
            visible = True
            segments.append({
                "segment_id": component_index,
                "node_count": pixel_count,
                "length_m": round(length_m, 2),
                "mean_width_m": round(mean_width, 2),
                "connected": subgraph.number_of_nodes() > 0,
                "visible": visible,
                "reliable": mean_width >= minimum_visible_width_m,
            })
            skeleton_widths.extend(local_widths)

    overall_width = float(np.mean(skeleton_widths)) if skeleton_widths else 0.0
    total_length = float(sum(segment["length_m"] for segment in segments))
    return {
        "channel_area_pixels": int(np.count_nonzero(binary)),
        "channel_area_m2": float(np.count_nonzero(binary) * pixel_size_m * pixel_size_m),
        "total_length_m": round(total_length, 2),
        "mean_width_m": round(overall_width, 2),
        "connected_components": len(segments),
        "segments": segments,
        "skeleton": skeleton,
        "width": width,
    }


def analyze_raster(raster_path: Path) -> dict:
    with rasterio.open(raster_path) as source:
        descriptions = [description or "" for description in source.descriptions]
        if "SCL" not in descriptions:
            raise ValueError("GeoTIFF has no SCL band description")
        scl_index = descriptions.index("SCL") + 1
        scl = source.read(scl_index)
        transform = source.transform
        pixel_size_m = abs(transform.a)
    mask = water_mask_from_scl(scl)
    return analyze_channel_mask(mask, pixel_size_m=pixel_size_m)
