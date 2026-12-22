# Mapping report

## Label and split validation

- Valid labels: 512
- Rejected: {'outside_raster': 1}
- Test evaluation uses test blocks only; test blocks were not used for tuning.

## Random Forest test metrics

| Class | Precision | Recall | F1 | IoU | Test pixels | Test features | Test blocks |
|---|---:|---:|---:|---:|---:|---:|---:|
| mangrove | 0.776471 | 0.916667 | 0.840764 | 0.725275 | 288 | 15 | 1 |
| water | 1.000000 | 0.725926 | 0.841202 | 0.725926 | 135 | 7 | 2 |
| mudflat_bare | 0.300000 | 0.931034 | 0.453782 | 0.293478 | 58 | 3 | 1 |
| other_vegetation | 0.865169 | 0.421918 | 0.567219 | 0.395887 | 365 | 19 | 4 |
| built_up | 0.840625 | 0.996296 | 0.911864 | 0.838006 | 270 | 14 | 1 |

## Threshold baseline: mangrove versus non-mangrove

- Precision: 0.491773; Recall: 0.934028; F1: 0.644311; IoU: 0.475265

## Weak classes and next labels
- mudflat_bare: fewer than 8 blocks or 60 test samples; add spatially separated samples.