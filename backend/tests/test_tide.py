import csv
from pathlib import Path

import pytest

from pipeline.tide.providers import ManualCsvTideProvider
from pipeline.tide.pairing import tide_match_pairs


def test_manual_csv_interpolates_between_tide_observations(tmp_path: Path) -> None:
    csv_path = tmp_path / "tides.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["datetime_utc", "tide_level_m", "tide_source"],
        )
        writer.writeheader()
        writer.writerow({
            "datetime_utc": "2025-01-01T00:00:00Z",
            "tide_level_m": "1.0",
            "tide_source": "test_table",
        })
        writer.writerow({
            "datetime_utc": "2025-01-02T00:00:00Z",
            "tide_level_m": "3.0",
            "tide_source": "test_table",
        })

    provider = ManualCsvTideProvider(csv_path)
    result = provider.tide_level("2025-01-01T12:00:00Z")

    assert result["tide_level_m"] == pytest.approx(2.0)
    assert result["tide_source"] == "test_table"
    assert result["tide_status"] == "interpolated"


def test_manual_csv_outside_coverage_is_unavailable(tmp_path: Path) -> None:
    csv_path = tmp_path / "tides.csv"
    csv_path.write_text(
        "datetime_utc,tide_level_m,tide_source\n"
        "2025-01-01T00:00:00Z,1.0,test_table\n",
        encoding="utf-8",
    )

    provider = ManualCsvTideProvider(csv_path)
    result = provider.tide_level("2024-12-31T12:00:00Z")

    assert result["tide_level_m"] is None
    assert result["tide_status"] == "outside_coverage"


def test_pairing_groups_only_scenes_within_tolerance() -> None:
    scenes = [
        {"scene_id": "a", "acquired_at_utc": "2025-01-01", "tide_level_m": 1.0},
        {"scene_id": "b", "acquired_at_utc": "2025-01-02", "tide_level_m": 1.2},
        {"scene_id": "c", "acquired_at_utc": "2025-01-03", "tide_level_m": 2.0},
    ]

    pairs = tide_match_pairs(scenes, tolerance_m=0.25)

    assert len(pairs) == 1
    assert pairs[0]["from_scene"] == "a"
    assert pairs[0]["to_scene"] == "b"
    assert pairs[0]["tide_difference_m"] == pytest.approx(0.2)


def test_pairing_rejects_negative_tolerance() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        tide_match_pairs([], tolerance_m=-0.1)
