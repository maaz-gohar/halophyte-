# Phase 2: Tide Estimates

The tide module attaches a level and source to inventoried Sentinel-2 scenes.
It is not a real-time tide service and must not be interpreted as measured sea
level.

## Karachi Harbour gauge

The gauge is in Karachi Harbour opposite Manora Island, operated by the
Pakistan Navy Hydrographic Department. The UHSLC 147B metadata identifies
these as hourly spot readings at GMT/UTC, in millimetres, relative to local
chart datum. Fast Delivery data are level-1 quality. The Fast Delivery
quality label should be rechecked against the latest UHSLC release before
operational use.

The repository does not apply a datum shift between the 2016 and 2018
segments. Monthly means reported in the source metadata are consistent.
This module does not model storm surge or non-astronomical sea-level change.

## Harmonic fit

`pipeline/tide/harmonic_fit.py` fits real UHSLC 147B spot readings with a
least-squares astronomical harmonic model. The UTC model can include M2, S2,
K1, O1, N2, P1, K2, M4, MS4, M6, M8, Sa, and Ssa terms. Held-out performance
is measured chronologically on the final 20 percent of valid observations.

Using the 147B CSV with 86,006 valid readings, the baseline harmonic fit had a
held-out RMSE of 0.1353 m. Adding Sa and Ssa changed the held-out RMSE to
0.1271 m, an improvement of 0.0082 m.

June and September-November scenes are flagged as `possible_weather_surge`.
Their tidal level remains an astronomical prediction only; weather surge is
not modelled.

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
