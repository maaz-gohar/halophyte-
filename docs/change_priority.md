# Phase 5 and 6: Persistent Changes and Alerts

## Persistence

A change is persistent only when it appears in at least the configured number
of consecutive valid observations (default 2) and exceeds the minimum area.
A failed-quality or invalid observation breaks the sequence.

Confidence is currently computed from transparent components:

- persistence,
- mean image quality,
- mean tide-match quality,
- affected area relative to the minimum area.

These components do not claim on-site verification or causation.

## Relationships

The relationship function requires:

- the vegetation change to follow the channel change,
- distance within a configurable buffer,
- greater affected-zone decline than a comparable control decline.

The result is a support score and possible relationship language, not a
causal finding.

## Priority

- LOW: no persistent suspected channel change or relevant vegetation decline.
- REVIEW: persistent channel change or adequately confident single-signal change.
- HIGH: persistent channel change plus following nearby mangrove decline with
  sufficient relationship support.

The JSON priority rules are in `pipeline/priority_rules.json`.

## Demo status

The included command writes synthetic time-series values and must never be
used as a real result. Real scene-driven changes require Phases 3 and 4 outputs
plus usable, tide-matched imagery.
