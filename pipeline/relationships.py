from datetime import datetime


def relationship_support(
    channel_change: dict,
    vegetation_change: dict,
    comparable_control_decline_m2: float,
    distance_m: float,
    maximum_distance_m: float = 500.0,
) -> dict:
    channel_date = datetime.fromisoformat(
        channel_change["first_observed"].replace("Z", "+00:00")
    )
    vegetation_date = datetime.fromisoformat(
        vegetation_change["first_observed"].replace("Z", "+00:00")
    )
    order_ok = vegetation_date >= channel_date
    nearby = distance_m <= maximum_distance_m
    affected_decline = float(vegetation_change.get("area_m2", 0.0))
    control_decline = max(float(comparable_control_decline_m2), 0.0)
    excess = affected_decline - control_decline
    support_score = 0.0
    if order_ok:
        support_score += 0.4
    if nearby:
        support_score += 0.3
    if excess > 0:
        support_score += min(0.3, excess / max(affected_decline, 1.0) * 0.3)
    return {
        "channel_first_observed": channel_change["first_observed"],
        "vegetation_decline_first_observed": vegetation_change["first_observed"],
        "order_ok": order_ok,
        "distance_m": distance_m,
        "nearby": nearby,
        "support_score": round(support_score, 4),
        "explanation": (
            "Possible relationship: vegetation decline followed the channel change "
            "and occurred near it; this is not proof of causation."
        ),
    }
