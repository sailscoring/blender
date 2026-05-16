# blender report — Puppeteer HPH

Cohort: boats with ≥3 races in every series — 21 boats.

DNF scoring (inherited from series 1): seriesEntries.

Optimiser: scipy differential_evolution, 5497 evals.


## Recommended series-1 profile

| Parameter | Optimum | SWNHC2015 default |
|-----------|--------:|------------------:|
| alphaUp | 0.4348 | 0.3000 |
| alphaDown | 0.5894 | 0.1500 |
| alphaUpReduced | 0.0273 | 0.1500 |
| alphaDownReduced | 0.1916 | 0.0750 |
| sdOver | 1.4711 | 1.5000 |
| sdUnder | 1.5009 | 1.0000 |

| Metric | Optimum | Default | Δ |
|--------|--------:|--------:|--:|
| F (gross, mean CoV series 2-3) | 0.3966 | 0.4251 | +6.7% |
| CoV series 2 (gross) | 0.3272 | 0.3721 | — |
| CoV series 3 (gross) | 0.4660 | 0.4781 | — |

### Shape conformance

- alphaUp >= alphaDown: ✗ outside SWNHC2015 shape
- alphaUpReduced <= alphaUp: ✓
- alphaDownReduced <= alphaDown: ✓
- sdOver >= sdUnder: ✗ outside SWNHC2015 shape

## Per-boat TCF trajectories

Standard SWNHC2015 (dashed) vs optimised series-1 (solid).

![TCF trajectories](plots/trajectories.png)


## Parameter landscape (1D slices through the optimum)

![Landscape](plots/landscape.png)

