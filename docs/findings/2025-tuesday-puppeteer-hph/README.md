# 2025 HYC Tuesday season — Puppeteer HPH

First real-data run of blender against a full HYC season.

## Question

Does an aggressive Series-1 NHC1 blend profile produce end-of-Series-1 handicaps that yield fairer racing across Series 2 and Series 3, when those later series are scored with the SWNHC2015 defaults?

## Setup

Four Sailwave JSON exports for the 2025 HYC Tuesday season:

| File | Races | Competitors (Puppeteer HPH) |
|------|------:|---------------------------:|
| Mini Series  | 2 | 24 |
| Series 1     | 4 | 21 |
| Series 2     | 5 | 23 |
| Series 3     | 4 | 24 |

**Mini Series omitted from this analysis.** Two reasons:

1. It only contains 2 races, which forces the cohort threshold `N ≤ 2`. With `N = 2` enabled, the resulting cohort is large but the analysis is dominated by boats that did only the minimum number of races — too noisy to be useful.
2. Its Sailwave file uses A5.3 scoring (`startingArea`); Series 1, 2, 3 use A5.2 (`seriesEntries`). The Mini Series is configured as a different kind of event and shouldn't seed handicaps for the main series.

The analysis treats Series 1 as the tuning series; Series 2 and Series 3 are scored with SWNHC2015 defaults and contribute to the objective. Cohort: 21 boats with ≥3 finishes in each of S1/S2/S3.

## Headline

| Metric | Default | Optimum | Δ |
|---|--:|--:|--:|
| **F** (mean within-series CoV of gross points across S2+S3) | 0.4251 | 0.3966 | **−6.7%** |
| CoV Series 2 (gross) | 0.3721 | 0.3272 | −12.1% |
| CoV Series 3 (gross) | 0.4781 | 0.4660 | −2.5% |

Most of the improvement is concentrated in Series 2 — the series nearest in time to the tuned warm-up. By Series 3 the standard SWNHC2015 has had Series 2 to catch up, and the gap narrows. This is consistent with the thesis: an aggressive Series-1 warm-up provides a head start that the standard algorithm can replicate over enough subsequent racing, but only gradually.

## Recommended Series-1 profile

| Parameter | Optimum | SWNHC2015 default | Multiplier |
|---|--:|--:|--:|
| `alphaUp`           | 0.435 | 0.300 | 1.5× |
| `alphaDown`         | 0.589 | 0.150 | **3.9×** |
| `alphaUpReduced`    | 0.027 | 0.150 | ≈ off |
| `alphaDownReduced`  | 0.192 | 0.075 | 2.6× |
| `sdOver`            | 1.47  | 1.50  | ≈ |
| `sdUnder`           | 1.50  | 1.00  | ↑ |

## The interesting interpretation

Two of SWNHC2015's design-shape constraints fail at the optimum:

1. **`alphaUp ≥ alphaDown` fails.** Eskdale's SWNHC2015 moves over-performers twice as fast as under-performers (0.30 vs 0.15) — the design is eager to penalise over-performance, cautious about rewarding under-performance. The Series-1 optimum **inverts this**: pull under-performers up *more* aggressively than push over-performers down (0.59 vs 0.43).
2. **`sdOver ≥ sdUnder` fails.** SWNHC2015 uses asymmetric extreme thresholds (1.5σ above the mean, 1.0σ below — a boat has to over-perform substantially more than under-perform to be flagged extreme). The optimum **inverts this too**: 1.47σ above, 1.50σ below.

A coherent reading: **for warming up handicaps in Series 1, aggressively pull slow boats up; be more measured about pulling fast boats down.** This is consistent with how warm-up should work in practice: if a boat is under-performing in early Series 1, the most likely explanation is that its starting handicap is too hard, and the priority is to get it onto a realistic handicap quickly. Over-performance early in the season is harder to distinguish from a strong start, so over-correcting is risky.

The extreme-fast branch is essentially switched off (`alphaUpReduced ≈ 0.03`). The optimum also says: don't single out fast outliers — let the main blend handle them.

## Landscape

[![1D parameter slices through the optimum](plots/landscape.png)](plots/landscape.png)

Real structure across the parameters, not a flat region. `alphaDown` shows monotonic improvement as you increase it; `sdUnder` has a sharp dip around 1.5; `alphaDownReduced` has a clear minimum around 0.19. `alphaUpReduced` confirms the extreme-fast branch is genuinely better turned off.

## Per-boat TCF trajectories

[![TCF trajectories across the season](plots/trajectories.png)](plots/trajectories.png)

Series 1 (races 1–4): solid lines (optimised) spread visibly more than dashed (defaults). Under the optimum, slow boats climb sharply toward realistic handicaps; fast boats descend less aggressively. By Series 2 the optimised trajectories have established realistic handicaps; the default trajectories are still working their way there.

## Caveats

- **Single season, no cross-season validation.** The 6.7% improvement could be an artefact of this particular fleet/season; another HYC season's data would test that.
- **No bootstrap CI.** A resample-based confidence interval would distinguish signal from noise on the optimum; not run for this report. ~7 min of compute.
- **Cohort `N = 3` excludes boats that missed any series.** 21 of the 24 Series-3 starters qualify; the 3 missing are lightly-raced campaigners whose absence shouldn't bias the result.
- **Series 1 starting TCFs are taken from Sailwave as ground truth.** The handicaps that produced this result are the actual race-1 ratings HYC used — not an idealised reset.

## Reproduce

```sh
python blender.py optimize \
  --series \
    "data/2025 Tuesday Series 1.json" \
    "data/2025 Tuesday Series 2.json" \
    "data/2025 Tuesday Series 3.json" \
  --fleet "Puppeteer HPH" \
  --min-races 3 \
  --maxiter 60 \
  --popsize 15 \
  --seed 42 \
  --out out/puppeteer-hph-3series
```

scipy `differential_evolution`, default seed 42, 5,497 objective evaluations, ~13 s on a laptop.

## Files

- [`auto-report.md`](auto-report.md) — machine-generated report from `blender.py`
- [`plots/landscape.png`](plots/landscape.png) — 1D slices through the optimum
- [`plots/trajectories.png`](plots/trajectories.png) — per-boat TCF over the season
