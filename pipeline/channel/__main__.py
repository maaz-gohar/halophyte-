import argparse
import json
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from skimage.draw import line

from pipeline.channel.analysis import analyze_channel_mask, analyze_raster


def synthetic_scene(channel_width: int, branch: bool = False) -> np.ndarray:
    mask = np.zeros((100, 100), dtype=np.uint8)
    center = 50
    rr, cc = line(10, center, 90, center)
    for rr_i, cc_i in zip(rr, cc):
        half = channel_width // 2
        mask[max(0, rr_i - half):min(100, rr_i + half + 1),
             max(0, cc_i - half):min(100, cc_i + half + 1)] = 1
    if branch:
        rr, cc = line(50, 50, 75, 80)
        for rr_i, cc_i in zip(rr, cc):
            mask[max(0, rr_i - 2):min(100, rr_i + 3),
                 max(0, cc_i - 2):min(100, cc_i + 3)] = 1
    return mask


def serializable(result: dict) -> dict:
    return {
        key: value
        for key, value in result.items()
        if key not in {"skeleton", "width"}
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 4 synthetic channel analysis")
    parser.add_argument("--output", type=Path, default=Path("docs/results/channel_samples.json"))
    parser.add_argument("--figure", type=Path, default=Path("docs/results/channel_samples.png"))
    parser.add_argument("--pixel-size-m", type=float, default=10.0)
    parser.add_argument("--raster", type=Path)
    args = parser.parse_args()

    if args.raster:
        if not args.raster.exists():
            raise FileNotFoundError(args.raster)
        analysis = analyze_raster(args.raster)
        report = {
            "status": "real",
            "raster": str(args.raster),
            "data_status": "real",
            **serializable(analysis),
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return

    scenes = [
        {"sample": "wide", "mask": synthetic_scene(12, False)},
        {"sample": "narrow", "mask": synthetic_scene(4, False)},
        {"sample": "disconnected", "mask": synthetic_scene(7, True)},
    ]
    report = {"status": "demo", "samples": []}
    for scene in scenes:
        analysis = analyze_channel_mask(
            scene["mask"],
            pixel_size_m=args.pixel_size_m,
        )
        report["samples"].append({
            "name": scene["sample"],
            "data_status": "demo",
            **serializable(analysis),
        })

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    fig, axes = plt.subplots(3, 3, figsize=(12, 10))
    for row, scene in enumerate(scenes):
        result = analyze_channel_mask(scene["mask"], pixel_size_m=args.pixel_size_m)
        axes[row, 0].imshow(scene["mask"], cmap="Blues")
        axes[row, 0].set_title(f"{scene['sample']} mask")
        axes[row, 1].imshow(result["skeleton"], cmap="gray")
        axes[row, 1].set_title("Skeleton")
        axes[row, 2].imshow(result["width"], cmap="viridis")
        axes[row, 2].set_title("Width (m)")
        for axis in axes[row]:
            axis.set_axis_off()
    fig.suptitle("Phase 4 DEMO synthetic channel analysis")
    fig.tight_layout()
    args.figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.figure, dpi=150)
    plt.close(fig)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
