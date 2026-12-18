# Korangi Creek Labelling Guide

All labels must be ground references for the Korangi Creek AOI. Draw polygons
in EPSG:4326 and export as a GeoJSON FeatureCollection.

## Classes

- Mangrove: canopy dominated by salt-tolerant mangrove vegetation.
- Water: permanently or visibly open channel water.
- Mudflat/bare: exposed sediment or bare ground.
- Other vegetation: non-mangrove vegetation.
- Built_up: roads, structures, port facilities, or dense development.

Feature properties must use `"class"` with one of these exact values.

## Spatial split

Do not split individual pixels or overlapping polygons. Divide the AOI into
area blocks and assign complete blocks to train, validation, and test sets.
Keep a held-out test block that is not used in threshold selection or model
training.

## Limitations

Sentinel-2 pixels are 10 m in visible/NIR bands. Linear features narrower than
two pixels are not reliably detectable and must not be used as confirmed
ground labels. This labelling guide does not turn visual interpretation into
verified environmental facts.