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

## What changed in the standings

Rank shifts and distribution changes between the SWNHC2015 defaults and the optimised series-1 profile, for each assessment series.


### Series 2

- **11 of 23 cohort boats** moved by ≥2 places under the optimised warm-up (4 by ≥4).
- Mean rank shift: 1.8 places; max: 9.
- **Points spread** (1st to last): 103 → 93.
- **Within 5 pts of winner**: 2 → 4 boats.
- **Bottom-third / top-third points ratio**: 3.39 → 2.96 (closer to 1 = flatter distribution).

Top 10 (sorted by default-profile rank):

| Rank (def) | Boat | Pts (def) | Pts (opt) | Rank (opt) | Δ |
|--:|---|--:|--:|--:|:--:|
| 1 | Odyssey | 22 | 37 | 4 | ↓3 |
| 2 | No Strings | 24 | 34 | 2 | · |
| 3 | Flycatcher | 28 | 40 | 7 | ↓4 |
| 4 | Gannet | 33 | 40 | 6 | ↓2 |
| 5 | Gepetto | 38 | 38 | 5 | · |
| 6 | Harlequin | 39 | 35 | 3 | ↑3 |
| 7 | Yellow Peril | 40 | 52 | 9 | ↓2 |
| 8 | Blue Velvet | 45 | 60 | 10 | ↓2 |
| 9 | WeyHey | 53 | 46 | 8 | ↑1 |
| 10 | Trick or Treat | 54 | 32 | 1 | ↑9 |

### Series 3

- **11 of 23 cohort boats** moved by ≥2 places under the optimised warm-up (1 by ≥4).
- Mean rank shift: 1.3 places; max: 4.
- **Points spread** (1st to last): 106 → 104.
- **Within 5 pts of winner**: 1 → 1 boats.
- **Bottom-third / top-third points ratio**: 2.93 → 2.67 (closer to 1 = flatter distribution).

Top 10 (sorted by default-profile rank):

| Rank (def) | Boat | Pts (def) | Pts (opt) | Rank (opt) | Δ |
|--:|---|--:|--:|--:|:--:|
| 1 | Gepetto | 24 | 26 | 1 | · |
| 2 | Gold Dust | 31 | 38 | 4 | ↓2 |
| 3 | Yellow Peril | 32 | 36 | 2 | ↑1 |
| 4 | Flycatcher | 39 | 49 | 6 | ↓2 |
| 5 | Harlequin | 42 | 46 | 5 | · |
| 6 | Ibis | 43 | 36 | 3 | ↑3 |
| 7 | No Strings | 50 | 58 | 9 | ↓2 |
| 8 | Blue Velvet | 50 | 58 | 10 | ↓2 |
| 9 | Odyssey | 54 | 56 | 8 | ↑1 |
| 10 | WeyHey | 60 | 56 | 7 | ↑3 |

## Per-boat TCF trajectories

Standard SWNHC2015 (dashed) vs optimised series-1 (solid).

![TCF trajectories](plots/trajectories.png)


## Parameter landscape (1D slices through the optimum)

![Landscape](plots/landscape.png)

