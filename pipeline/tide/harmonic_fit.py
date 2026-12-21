import argparse
import csv
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np


CONSTITUENTS = {
    "M2": 12.4206012,
    "S2": 12.0,
    "K1": 23.93447213,
    "O1": 25.81933871,
    "N2": 12.65834751,
    "P1": 24.06588766,
    "K2": 11.96723606,
    "M4": 6.2103006,
    "MS4": 6.103339,
    "M6": 4.1402004,
    "M8": 3.1051503,
}
ANNUAL_CONSTITUENTS = {
    "Sa": 365.2422 * 24.0,
    "Ssa": 182.6211 * 24.0,
}


def read_level_csv(path: Path):
    timestamps = []
    levels = []
    with path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        for row in reader:
            if len(row) != 5:
                continue
            try:
                year, month, day, hour, value = map(int, row)
            except ValueError:
                continue
            if value in (-32767, 9999, -9999):
                continue
            timestamps.append(
                datetime(year, month, day, hour, tzinfo=timezone.utc)
            )
            levels.append(value / 1000.0)
    ordered = sorted(zip(timestamps, levels), key=lambda pair: pair[0])
    timestamps = [timestamp for timestamp, _ in ordered]
    levels = np.asarray([level for _, level in ordered], dtype=np.float64)
    return timestamps, np.asarray(levels, dtype=np.float64)


def design_matrix(timestamps, epoch, constituents):
    hours = np.asarray(
        [(timestamp - epoch).total_seconds() / 3600.0 for timestamp in timestamps],
        dtype=np.float64,
    )
    columns = [np.ones_like(hours), hours]
    names = ["constant", "trend"]
    for name, period_hours in constituents.items():
        omega = 2.0 * math.pi / period_hours
        columns.extend((np.cos(omega * hours), np.sin(omega * hours)))
        names.extend((f"{name}_cos", f"{name}_sin"))
    return np.column_stack(columns), names


def fit_and_evaluate(timestamps, levels):
    epoch = min(timestamps)
    split_index = int(len(timestamps) * 0.80)
    train_times = timestamps[:split_index]
    train_levels = levels[:split_index]
    held_times = timestamps[split_index:]
    held_levels = levels[split_index:]

    base_matrix, base_names = design_matrix(
        train_times,
        epoch,
        CONSTITUENTS,
    )
    base_fit = np.linalg.lstsq(base_matrix, train_levels, rcond=None)[0]
    base_held_matrix, _ = design_matrix(
        held_times,
        epoch,
        CONSTITUENTS,
    )
    base_rmse = float(np.sqrt(np.mean(
        (held_levels - base_held_matrix @ base_fit) ** 2
    )))

    with_annual = {**CONSTITUENTS, **ANNUAL_CONSTITUENTS}
    annual_matrix, annual_names = design_matrix(
        train_times,
        epoch,
        with_annual,
    )
    annual_fit = np.linalg.lstsq(
        annual_matrix,
        train_levels,
        rcond=None,
    )[0]
    annual_held_matrix, _ = design_matrix(
        held_times,
        epoch,
        with_annual,
    )
    annual_rmse = float(np.sqrt(np.mean(
        (held_levels - annual_held_matrix @ annual_fit) ** 2
    )))

    model_components = []
    for index, name in enumerate(annual_names):
        if name.endswith("_cos"):
            constituent = name[:-4]
            sine_name = f"{constituent}_sin"
            sine_index = annual_names.index(sine_name)
            model_components.append({
                "name": constituent,
                "period_hours": with_annual[constituent],
                "cos": float(annual_fit[index]),
                "sin": float(annual_fit[sine_index]),
            })

    model = {
        "status": "real",
        "source": "UHSLC JASL 147B",
        "quality": "Fast Delivery h147b and level-1 quality metadata",
        "time_reference": "UTC (GMT)",
        "units": "metres above local chart datum",
        "datum_note": "No datum shift applied between 2016 and 2018 segments.",
        "surge": "Not modelled",
        "epoch": epoch.isoformat(),
        "constant": float(annual_fit[0]),
        "trend_per_hour": float(annual_fit[1]),
        "components": model_components,
        "held_out": {
            "method": "chronological final 20%",
            "baseline_rmse_m": base_rmse,
            "with_sa_ssa_rmse_m": annual_rmse,
            "rmse_improvement_m": base_rmse - annual_rmse,
            "improved": annual_rmse < base_rmse,
        },
    }
    return model


def main():
    parser = argparse.ArgumentParser(
        description="Fit a real astronomical harmonic tide model to UHSLC data"
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("C:/Users/Muhammad Maaz/Downloads/h147b.csv"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/tide/harmonic_model.json"),
    )
    args = parser.parse_args()

    timestamps, levels = read_level_csv(args.input)
    if len(timestamps) < 100:
        raise RuntimeError("Tide input has too few valid readings")

    model = fit_and_evaluate(timestamps, levels)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(model, indent=2), encoding="utf-8")
    held = model["held_out"]
    print(f"Valid observations: {len(timestamps)}")
    print(f"Baseline held-out RMSE: {held['baseline_rmse_m']:.4f} m")
    print(f"With Sa/Ssa held-out RMSE: {held['with_sa_ssa_rmse_m']:.4f} m")
    print(f"RMSE improvement: {held['rmse_improvement_m']:.4f} m")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
