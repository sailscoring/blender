# blender report — Puppeteer HPH

Cohort: boats with ≥3 races in every series — 23 boats.

DNF scoring (inherited from series 1): seriesEntries.

Optimiser: scipy differential_evolution, 5497 evals.


## Recommended series-1 profile

| Parameter | Optimum | SWNHC2015 default |
|-----------|--------:|------------------:|
| alphaUp | 0.0343 | 0.3000 |
| alphaDown | 0.0011 | 0.1500 |
| alphaUpReduced | 0.5581 | 0.1500 |
| alphaDownReduced | 0.5998 | 0.0750 |
| sdOver | 2.2635 | 1.5000 |
| sdUnder | 1.4951 | 1.0000 |

| Metric | Optimum | Default | Δ |
|--------|--------:|--------:|--:|
| F (gross, mean CoV series 2-3) | 0.4172 | 0.4405 | +5.3% |
| CoV series 2 (gross) | 0.4251 | 0.4563 | — |
| CoV series 3 (gross) | 0.4093 | 0.4247 | — |

### Shape conformance

- alphaUp >= alphaDown: ✓
- alphaUpReduced <= alphaUp: ✗ outside SWNHC2015 shape
- alphaDownReduced <= alphaDown: ✗ outside SWNHC2015 shape
- sdOver >= sdUnder: ✓

## Per-boat TCF trajectories

Standard SWNHC2015 (dashed) vs optimised series-1 (solid).

![TCF trajectories](plots/trajectories.png)


## Parameter landscape (1D slices through the optimum)

![Landscape](plots/landscape.png)

