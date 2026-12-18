from itertools import combinations


def tide_match_pairs(
    scenes: list[dict],
    tolerance_m: float = 0.25,
    maximum_pairs: int | None = None,
) -> list[dict]:
    if tolerance_m < 0:
        raise ValueError("tolerance_m must be non-negative")

    available = [
        scene
        for scene in scenes
        if scene.get("tide_level_m") is not None
        and scene.get("acquired_at_utc")
    ]
    pairs = []
    for first, second in combinations(available, 2):
        if first["scene_id"] == second["scene_id"]:
            continue
        difference = abs(float(first["tide_level_m"]) - float(second["tide_level_m"]))
        if difference <= tolerance_m:
            pairs.append({
                "from_scene": first["scene_id"],
                "to_scene": second["scene_id"],
                "from_tide_m": float(first["tide_level_m"]),
                "to_tide_m": float(second["tide_level_m"]),
                "tide_difference_m": round(difference, 4),
                "match": True,
            })
            if maximum_pairs is not None and len(pairs) >= maximum_pairs:
                break
    pairs.sort(key=lambda pair: pair["tide_difference_m"])
    return pairs

