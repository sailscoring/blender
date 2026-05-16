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

## What changed in the standings

Rank shifts and distribution changes between the SWNHC2015 defaults and the optimised series-1 profile, for each assessment series.


### Series 2

- **12 of 21 cohort boats** moved by ≥2 places under the optimised warm-up (8 by ≥4).
- Mean rank shift: 3.1 places; max: 10.
- **Points spread** (1st to last): 100 → 86.
- **Within 5 pts of winner**: 1 → 2 boats.
- **Bottom-third / top-third points ratio**: 2.33 → 1.98 (closer to 1 = flatter distribution).

Top 10 (sorted by default-profile rank):

| Rank (def) | Boat | Pts (def) | Pts (opt) | Rank (opt) | Δ |
|--:|---|--:|--:|--:|:--:|
| 1 | Yellow Peril | 20 | 38 | 2 | ↓1 |
| 2 | No Strings | 33 | 34 | 1 | ↑1 |
| 3 | Ghosty Ned | 41 | 41 | 3 | · |
| 4 | Trick or Treat | 42 | 63 | 11 | ↓7 |
| 5 | Harlequin | 42 | 54 | 7 | ↓2 |
| 6 | Nefertari | 46 | 58 | 10 | ↓4 |
| 7 | Odyssey | 55 | 66 | 13 | ↓6 |
| 8 | Ibis | 57 | 70 | 16 | ↓8 |
| 9 | WeyHey | 57 | 63 | 12 | ↓3 |
| 10 | Intersceptre | 61 | 57 | 8 | ↑2 |

### Series 3

- **8 of 21 cohort boats** moved by ≥2 places under the optimised warm-up (1 by ≥4).
- Mean rank shift: 1.4 places; max: 7.
- **Points spread** (1st to last): 80 → 81.
- **Within 5 pts of winner**: 1 → 1 boats.
- **Bottom-third / top-third points ratio**: 3.10 → 2.99 (closer to 1 = flatter distribution).

Top 10 (sorted by default-profile rank):

| Rank (def) | Boat | Pts (def) | Pts (opt) | Rank (opt) | Δ |
|--:|---|--:|--:|--:|:--:|
| 1 | Odyssey | 20 | 33 | 4 | ↓3 |
| 2 | Nefertari | 27 | 26 | 2 | · |
| 3 | WeyHey | 28 | 34 | 6 | ↓3 |
| 4 | Gannet | 31 | 19 | 1 | ↑3 |
| 5 | Harlequin | 31 | 34 | 7 | ↓2 |
| 6 | Trick or Treat | 32 | 37 | 8 | ↓2 |
| 7 | Honeybadger | 34 | 33 | 5 | ↑2 |
| 8 | Yellow Peril | 38 | 41 | 9 | ↓1 |
| 9 | Ibis | 39 | 48 | 12 | ↓3 |
| 10 | Gepetto | 42 | 31 | 3 | ↑7 |

## Per-boat TCF trajectories

Standard SWNHC2015 (dashed) vs optimised series-1 (solid).

![TCF trajectories](plots/trajectories.png)


## Parameter landscape (1D slices through the optimum)

![Landscape](plots/landscape.png)

