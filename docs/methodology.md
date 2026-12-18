# Phase 4 Channel Analysis

The channel module creates a binary water mask from Sentinel-2 SCL class 6
(water), skeletonises it, estimates local width with a 10 m Euclidean distance
transform, and identifies connected components with NetworkX.

## Reliability limit

Channels narrower than approximately two 10 m pixels (20 m) are excluded from
the reliable segment summary. The limit is configurable but remains a
resolution limitation, not a confidence claim.

The current implementation and figure are demo/synthetic until real tide-aware
scenes and channel masks are processed. SCL class 6 alone is not a complete
cloud, tide, or bathymetric water model.