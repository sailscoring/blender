# 2024 HYC Tuesday season — Puppeteer HPH

Second real-data analysis. Same shape as the [2025 analysis](../2025-tuesday-puppeteer-hph/README.md): Mini Series dropped, Series 1 used for tuning, Series 2 and Series 3 scored with the SWNHC2015 defaults and contributing to the objective.

## Setup

Four Sailwave JSON exports for the 2024 HYC Tuesday season:

| File | Races | Competitors (Puppeteer HPH) |
|------|------:|---------------------------:|
| Mini Series  | 3 | 25 |
| Series 1     | 5 | 23 |
| Series 2     | 5 | 24 |
| Series 3     | 5 | 25 |

**Mini Series omitted from this analysis** for parity with the 2025 run: with only 3 races, it would either force `N ≤ 3` (still fine in 2024) or add a tuning signal too short to be reliable. Including it produced a noticeably worse improvement (2.7% vs the 5.3% reported below). Unlike 2025, the 2024 Mini Series uses the same A5.2 (`seriesEntries`) DNF scoring as the main series, so the omission is for race-count reasons only.

Cohort: 23 boats with ≥3 finishes in each of S1/S2/S3.

DNF scoring: A5.2 (`seriesEntries`), inherited from Series 1.

## Headline

Under the optimised Series-1 warm-up vs the SWNHC2015 defaults:

- **Series 2**: 11 of 23 cohort boats shift by ≥2 places (4 by ≥4; max shift 9). Points spread narrows 103 → 93. Within 5 pts of the winner: 2 → 4 boats.
- **Series 3**: 11 of 23 boats shift by ≥2 places (only 1 by ≥4; max 4). Points spread essentially unchanged (106 → 104). The head-start has largely decayed.

The aggregate objective `F` (mean within-series CoV of gross points across S2+S3) drops from 0.4405 to 0.4172 (−5.3 %). Most of that is Series 2 (0.4563 → 0.4251, −6.8 %); Series 3 contributes a smaller change (0.4247 → 0.4093, −3.6 %).

Same shape as the 2025 finding: the warm-up's effect is concentrated in the series nearest in time and decays by the series after that.

## What changed in the standings

Per-series numbers comparing the optimised Series-1 warm-up against the SWNHC2015 defaults.

### Series 2

- **11 of 23 cohort boats** moved by ≥2 places (4 by ≥4); mean |shift| = 1.8 places; max = 9.
- **Points spread** (1st to last): 103 → 93.
- **Within 5 pts of winner**: 2 → 4 boats — the leaderboard's front is tighter.
- **Bottom-third / top-third points ratio**: 3.39 → 2.96 (closer to 1 = flatter distribution).

A handful of dramatic moves drive the headline: *Trick or Treat* moves from rank 10 to rank 1 (a 9-place shift). Most boats are within a place or two of their default-profile rank. The full Top-10 side-by-side table is in [`auto-report.md`](auto-report.md).

### Series 3

- **11 of 23 cohort boats** moved by ≥2 places (1 by ≥4); mean |shift| = 1.3 places; max = 4.
- **Points spread** (1st to last): 106 → 104.
- **Within 5 pts of winner**: 1 → 1 boats.
- **Bottom-third / top-third points ratio**: 2.93 → 2.67.

Subtle reshuffle only; no big movers. By Series 3 the SWNHC2015 defaults have caught up.

## Recommended Series-1 profile

| Parameter | Optimum | SWNHC2015 default | Multiplier |
|---|--:|--:|--:|
| `alphaUp`           | **0.034** | 0.300 | **~off** |
| `alphaDown`         | **0.001** | 0.150 | **~off** |
| `alphaUpReduced`    | 0.558 | 0.150 | **3.7×** |
| `alphaDownReduced`  | 0.600 | 0.075 | **8.0×** |
| `sdOver`            | 2.26  | 1.50  | 1.5× |
| `sdUnder`           | 1.50  | 1.00  | 1.5× |

## The interesting interpretation

**The 2024 optimum says: leave the bulk of the fleet alone in Series 1; aggressively reset only the obvious outliers.**

- Non-extreme blend rates are essentially zero — for any boat whose Q/H ratio sits inside the σ band around the fleet mean, Series 1 makes almost no adjustment.
- Extreme blend rates are at the upper bound of the search space (0.56 and 0.60) — for any boat flagged as an outlier, the algorithm pulls its handicap nearly all the way to its fair value in a single race.
- The σ thresholds are raised (2.26 over, 1.50 under), so fewer boats get classified as extreme — making the extreme branches more selective.

This is essentially a **winsorising** warm-up strategy: trust the existing handicaps for most of the fleet, but if a boat is dramatically off the fleet pace, treat it as a strong signal that its starting handicap was wrong and reset hard.

### Shape conformance

Two SWNHC2015 constraints fail at the optimum — both in the same direction:

- **`alphaUpReduced ≤ alphaUp` fails** (0.558 vs 0.034)
- **`alphaDownReduced ≤ alphaDown` fails** (0.600 vs 0.001)

Eskdale's SWNHC2015 *halves* the blend rate for extreme boats, on the philosophy that one bad race shouldn't crater a boat's rating. The 2024 optimum **inverts this**: extreme classifications get *more* aggressive blending, not less. With non-extreme rates near zero, the extreme branches are doing essentially all the rating-update work.

## Landscape

[![1D parameter slices through the optimum](plots/landscape.png)](plots/landscape.png)

- `alphaUp`: monotonic — lower is better.
- `alphaDown`: monotonic — lower is better.
- `alphaUpReduced`: noisy, no clean signal across the range.
- `alphaDownReduced`: monotonic — higher is better.
- `sdOver`: slightly bumpy, with a shallow basin around 2.0–2.5.
- `sdUnder`: minimum around 1.5, with secondary structure either side.

The non-extreme blend rates have the cleanest landscape signal. The extreme blend rates and σ thresholds are less crisp — possibly because in any given race only a handful of boats fall into the extreme branches, so those parameters affect fewer datapoints.

## Per-boat TCF trajectories

[![TCF trajectories across the season](plots/trajectories.png)](plots/trajectories.png)

Solid (optimum) and dashed (defaults) lines **almost overlap** across the whole season — a very different visual from 2025, where Series 1 produced dramatic spread between the two profiles. This is consistent with the optimum's low non-extreme blend rates: most boats barely move under the optimum either, so their trajectories look like the default's.

The optimum's win comes from a small number of boats whose trajectories *do* diverge — the extreme-branch resets. Those boats' adjusted handicaps tighten the points distribution in Series 2 enough to drive the 5.3% improvement.

## Is the optimum stable? (Bootstrap)

The optimum reported above is one number per parameter, but a single optimum tells us nothing about how *robust* the recommendation is. A bootstrap test answers: if a different mix of races had happened (same fleet, same weather, but with some races repeated and others missing), would the optimiser have landed in the same place?

The bootstrap procedure: resample the races within each series (with replacement; same race count per series), re-run the optimiser on each resample, and look at the distribution of optima across all 100 resamples. A tight distribution → stable optimum, robust recommendation. A wide distribution → the data doesn't strongly support any specific recommendation.

| Parameter | Bootstrap 5–95 % CI | Search bounds |
|---|---|---|
| `alphaUp`            | [0.001, 0.593] | [0.0, 0.6] |
| `alphaDown`          | [0.001, 0.593] | [0.0, 0.6] |
| `alphaUpReduced`     | [0.003, 0.585] | [0.0, 0.6] |
| `alphaDownReduced`   | [0.004, 0.594] | [0.0, 0.6] |
| `sdOver`             | [0.583, 2.901] | [0.5, 3.0] |
| `sdUnder`            | [0.569, 2.370] | [0.5, 3.0] |

**SWNHC2015 shape conformance held in only 5 of 100 resamples.**

The CIs span almost the entire search space for every parameter. The "winsorising" optimum reported above is one local solution among many roughly-equivalent ones — small changes in which races are sampled produce wildly different optima (sometimes the winsorising shape, sometimes 2025's high-blend shape, sometimes something else again). See the [comparison doc](../2024-vs-2025-puppeteer-hph-comparison.md) for what this means across seasons.

The 5.3 % F improvement itself is real (every aggressive enough profile lands somewhere in this range and produces similar improvements), but the *shape* of the recommended profile shouldn't be over-interpreted.

## Caveats

- **The 2024 vs 2025 optima disagree** on the shape of the right warm-up profile (see [comparison doc](../2024-vs-2025-puppeteer-hph-comparison.md)). With bootstrap CIs spanning nearly the entire search space in both seasons, this is consistent with a flat objective landscape rather than two genuinely different season-specific answers.
- **Bootstrap CIs are wide** (see section above). The headline F improvement is robust; the specific parameter values are not.
- **Multimodality is essentially confirmed.** The landscape has shallow basins everywhere; the optimiser lands in different ones depending on the resample.

## Reproduce

```sh
python blender.py optimize \
  --series \
    "data/2024 Tuesday Series 1.json" \
    "data/2024 Tuesday Series 2.json" \
    "data/2024 Tuesday Series 3.json" \
  --fleet "Puppeteer HPH" \
  --min-races 3 \
  --maxiter 60 \
  --popsize 15 \
  --seed 42 \
  --out out/puppeteer-hph-2024-3series
```

scipy `differential_evolution`, default seed 42, 5,497 objective evaluations, ~14 s on a laptop.

## Files

- [`auto-report.md`](auto-report.md) — machine-generated report from `blender.py`
- [`plots/landscape.png`](plots/landscape.png) — 1D slices through the optimum
- [`plots/trajectories.png`](plots/trajectories.png) — per-boat TCF over the season
