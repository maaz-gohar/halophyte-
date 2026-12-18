import json
from pathlib import Path

from pipeline.change_detection import detect_persistent_changes
from pipeline.priority import generate_alert
from pipeline.relationships import relationship_support
from pipeline.change_detection import compare_change_alert_rates


def main() -> None:
    channel_observations = [
        {"scene_id": "demo-c1", "acquired_at_utc": "2026-01-01T00:00:00Z", "changed": True, "valid": True, "area_m2": 1500.0, "quality_score": 0.8, "tide_match_score": 0.7},
        {"scene_id": "demo-c2", "acquired_at_utc": "2026-02-01T00:00:00Z", "changed": True, "valid": True, "area_m2": 1700.0, "quality_score": 0.8, "tide_match_score": 0.7},
    ]
    vegetation_observations = [
        {"scene_id": "demo-v1", "acquired_at_utc": "2026-02-15T00:00:00Z", "changed": True, "valid": True, "area_m2": 900.0, "quality_score": 0.8, "tide_match_score": 0.7},
        {"scene_id": "demo-v2", "acquired_at_utc": "2026-03-15T00:00:00Z", "changed": True, "valid": True, "area_m2": 1000.0, "quality_score": 0.8, "tide_match_score": 0.7},
    ]
    channel_changes = detect_persistent_changes(
        channel_observations,
        "channel_narrowing",
        required_consecutive=2,
        minimum_area_m2=100.0,
    )
    vegetation_changes = detect_persistent_changes(
        vegetation_observations,
        "mangrove_loss",
        required_consecutive=2,
        minimum_area_m2=100.0,
    )
    channel_change = channel_changes[0] if channel_changes else None
    vegetation_change = vegetation_changes[0] if vegetation_changes else None
    relationship = (
        relationship_support(
            channel_change,
            vegetation_change,
            comparable_control_decline_m2=300.0,
            distance_m=350.0,
        )
        if channel_change and vegetation_change
        else None
    )
    alert = generate_alert(channel_change, vegetation_change, relationship)
    naive_comparison = compare_change_alert_rates(
        [{"changed": True}], 
        channel_changes,
    )

    report = {
        "status": "demo",
        "data_mode": "demo",
        "note": "Synthetic time series only; not a real Korangi Creek finding.",
        "changes": channel_changes + vegetation_changes,
        "relationships": [relationship] if relationship else [],
        "alerts": [alert],
        "evaluation": naive_comparison,
    }
    output = Path("docs/results/change_priority_demo.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
