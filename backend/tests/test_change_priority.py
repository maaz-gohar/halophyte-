import pytest

from pipeline.change_detection import (
    compare_change_alert_rates,
    detect_persistent_changes,
)
from pipeline.priority import generate_alert
from pipeline.relationships import relationship_support


def test_single_date_blip_is_rejected() -> None:
    observations = [
        {"scene_id": "a", "acquired_at_utc": "2025-01-01T00:00:00Z", "changed": False, "valid": True},
        {"scene_id": "b", "acquired_at_utc": "2025-01-02T00:00:00Z", "changed": True, "valid": True, "area_m2": 120.0},
        {"scene_id": "c", "acquired_at_utc": "2025-01-03T00:00:00Z", "changed": False, "valid": True},
    ]
    result = detect_persistent_changes(
        observations,
        "channel_narrowing",
        required_consecutive=2,
        minimum_area_m2=100.0,
    )
    assert result == []


def test_two_consecutive_changes_are_persistent() -> None:
    observations = [
        {"scene_id": "a", "acquired_at_utc": "2025-01-01T00:00:00Z", "changed": True, "valid": True, "area_m2": 120.0, "quality_score": 0.9, "tide_match_score": 0.8},
        {"scene_id": "b", "acquired_at_utc": "2025-01-02T00:00:00Z", "changed": True, "valid": True, "area_m2": 140.0, "quality_score": 0.9, "tide_match_score": 0.8},
    ]
    result = detect_persistent_changes(
        observations,
        "channel_narrowing",
        required_consecutive=2,
        minimum_area_m2=100.0,
    )
    assert len(result) == 1
    assert result[0]["persistent"] is True
    assert result[0]["first_observed"].startswith("2025-01-01")
    assert result[0]["last_observed"].startswith("2025-01-02")


def test_invalid_observation_breaks_persistence() -> None:
    observations = [
        {"scene_id": "a", "acquired_at_utc": "2025-01-01T00:00:00Z", "changed": True, "valid": True},
        {"scene_id": "b", "acquired_at_utc": "2025-01-02T00:00:00Z", "changed": True, "valid": False},
        {"scene_id": "c", "acquired_at_utc": "2025-01-03T00:00:00Z", "changed": True, "valid": True},
    ]
    result = detect_persistent_changes(observations, "mangrove_loss", 2)
    assert result == []


def test_relationship_support_requires_following_order() -> None:
    channel = {"first_observed": "2025-01-01T00:00:00Z"}
    vegetation = {"first_observed": "2025-01-03T00:00:00Z", "area_m2": 500.0}
    result = relationship_support(channel, vegetation, 100.0, 200.0)
    assert result["order_ok"] is True
    assert result["support_score"] >= 0.7


def test_priority_low_review_high() -> None:
    low = generate_alert(None, None)
    review = generate_alert(
        {"persistent": True, "confidence": 0.8},
        None,
    )
    high = generate_alert(
        {"persistent": True, "confidence": 0.9},
        {"type": "mangrove_loss", "confidence": 0.8},
        {"support_score": 0.8},
    )
    assert low["priority"] == "LOW"
    assert review["priority"] == "REVIEW"
    assert high["priority"] == "HIGH"
    assert high["evidence"]["causal_claim"] is False


def test_naive_vs_persistent_false_alert_count() -> None:
    comparison = compare_change_alert_rates(
        [{"changed": True}, {"changed": True}],
        [{"persistent": True}, {"persistent": False}],
    )
    assert comparison["naive_two_date_false_alerts"] == 2
    assert comparison["persistent_false_alerts"] == 1
    assert comparison["false_alert_reduction"] == 1
