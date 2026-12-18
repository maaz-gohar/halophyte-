from collections import deque
from datetime import datetime
from typing import Iterable


def detect_persistent_changes(
    observations: Iterable[dict],
    change_type: str,
    required_consecutive: int = 2,
    minimum_area_m2: float = 0.0,
) -> list[dict]:
    if required_consecutive < 1:
        raise ValueError("required_consecutive must be at least 1")

    ordered = sorted(
        observations,
        key=lambda item: _parse_date(item["acquired_at_utc"]),
    )
    recent: deque[dict] = deque(maxlen=required_consecutive)
    changes: list[dict] = []
    for observation in ordered:
        changed = bool(observation.get("changed", False))
        area_m2 = float(observation.get("area_m2", 0.0))
        valid = bool(observation.get("valid", True))
        if valid and changed and area_m2 >= minimum_area_m2:
            recent.append(observation)
        else:
            recent.clear()
        if len(recent) == required_consecutive:
            first = recent[0]
            last = recent[-1]
            if not changes or changes[-1]["last_observed"] != last["acquired_at_utc"]:
                confidence_components = {
                    "persistence": min(
                        1.0,
                        required_consecutive / max(required_consecutive, 1),
                    ),
                    "image_quality": float(
                        sum(
                            max(0.0, min(1.0, item.get("quality_score", 1.0)))
                            for item in recent
                        )
                        / required_consecutive
                    ),
                    "tide_match": float(
                        sum(
                            max(0.0, min(1.0, item.get("tide_match_score", 1.0)))
                            for item in recent
                        )
                        / required_consecutive
                    ),
                    "area": min(
                        1.0,
                        sum(area_m2 for area_m2 in (item.get("area_m2", 0.0) for item in recent))
                        / max(required_consecutive * max(minimum_area_m2, 1.0), 1.0),
                    ),
                }
                confidence = round(
                    sum(confidence_components.values())
                    / len(confidence_components),
                    4,
                )
                changes.append({
                    "type": change_type,
                    "first_observed": first["acquired_at_utc"],
                    "last_observed": last["acquired_at_utc"],
                    "observations_count": required_consecutive,
                    "persistent": True,
                    "area_m2": float(area_m2),
                    "confidence": confidence,
                    "confidence_breakdown": confidence_components,
                    "from_scene": first.get("scene_id"),
                    "to_scene": last.get("scene_id"),
                })
    return changes


def naive_two_date_change(before: dict, after: dict) -> dict:
    return {
        "changed": bool(after.get("changed", False)),
        "area_m2": float(after.get("area_m2", 0.0)),
        "from_scene": before.get("scene_id"),
        "to_scene": after.get("scene_id"),
    }


def compare_change_alert_rates(
    naive: Iterable[dict],
    persistent: Iterable[dict],
) -> dict:
    naive_count = sum(bool(item.get("changed", False)) for item in naive)
    persistent_count = sum(bool(item.get("persistent", False)) for item in persistent)
    return {
        "naive_two_date_false_alerts": naive_count,
        "persistent_false_alerts": persistent_count,
        "false_alert_reduction": naive_count - persistent_count,
    }


def _parse_date(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))
