import json
from pathlib import Path


PRIORITY_RULES_PATH = Path("pipeline/priority_rules.json")


DEFAULT_RULES = {
    "LOW": "Healthy mangroves and no persistent channel change.",
    "REVIEW": "Persistent suspected channel change or single-signal change with decent confidence.",
    "HIGH": "Persistent suspected channel change plus nearby mangrove decline that follows it.",
}


def load_priority_rules(path: Path = PRIORITY_RULES_PATH) -> dict:
    if not path.exists():
        return DEFAULT_RULES
    return json.loads(path.read_text(encoding="utf-8"))


def generate_alert(
    channel_change: dict | None,
    mangrove_change: dict | None,
    relationship: dict | None = None,
    rules: dict | None = None,
) -> dict:
    if rules is None:
        rules = load_priority_rules()

    persistent_channel = bool(
        channel_change and channel_change.get("persistent", False)
    )
    mangrove_decline = bool(
        mangrove_change
        and mangrove_change.get("type") == "mangrove_loss"
    )
    relationship_support = float(
        relationship.get("support_score", 0.0) if relationship else 0.0
    )

    if (
        persistent_channel
        and mangrove_decline
        and relationship_support >= 0.7
    ):
        priority = "HIGH"
        reason = rules["HIGH"]
    elif persistent_channel or (
        mangrove_change
        and mangrove_change.get("confidence", 0.0) >= 0.6
    ):
        priority = "REVIEW"
        reason = rules["REVIEW"]
    else:
        priority = "LOW"
        reason = rules["LOW"]

    confidence = max(
        (
            float(channel_change.get("confidence", 0.0))
            if channel_change
            else 0.0
        ),
        (
            float(mangrove_change.get("confidence", 0.0))
            if mangrove_change
            else 0.0
        ),
    )
    return {
        "priority": priority,
        "status": "needs_review",
        "confidence": round(confidence, 4),
        "reason_text": reason,
        "evidence": {
            "channel_change": channel_change,
            "mangrove_change": mangrove_change,
            "relationship": relationship,
            "causal_claim": False,
            "wording": "possible",
        },
    }
