# Phase 2: Tide Estimates

The tide module attaches a level and source to inventoried Sentinel-2 scenes.
It is not a real-time tide service and must not be interpreted as measured sea
level.

## Providers

- `manual`: reads `data/tide/manual.csv` and linearly interpolates between
  observations. This is the default.
- `pytmd`: reserved for a configured FES/TPXO installation through pyTMD.
  It reports unavailable until `PYTMD_MODEL_DIR` and a concrete model adapter
  are provided.
- `web`: reads a JSON response from `TIDE_API_URL`. The response must contain
  `tide_level_m` or `height`.

No provider credentials or proprietary tide model data are stored in the repo.

## Pairing

`pipeline/tide/pairing.py` returns pairs whose reported tide levels differ by
no more than a configurable tolerance (default 0.25 m). Pairing does not prove
tide equivalence; it only applies the configured level rule.

## Limitations

The current manual CSV is empty, so Phase 2 will not fabricate tide values.
Without a validated tide source, scene tide fields remain unavailable and
tide-matched pairs are not generated. The manual interpolation method is only
as accurate as the supplied observations.
