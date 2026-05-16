# Puppeteer HPH — 2024 vs 2025 comparison

Cross-season comparison of the per-season optima from the two analyses to date:

- [`2024-tuesday-puppeteer-hph/README.md`](2024-tuesday-puppeteer-hph/README.md)
- [`2025-tuesday-puppeteer-hph/README.md`](2025-tuesday-puppeteer-hph/README.md)

Both seasons used the same fleet (HYC Tuesday Puppeteer HPH), the same analysis shape (Mini Series dropped; Series 1 tuned; Series 2 and Series 3 scored with defaults), the same cohort threshold (`N = 3`), the same scipy `differential_evolution` settings, and the same random seed.

If the thesis — *an aggressive Series-1 NHC1 profile yields fairer Series-2+ racing* — produces a single recommended profile that generalises across seasons, the two optima should look similar. **They don't.**

## What changed in Series 2 standings, side-by-side

| Metric | 2024 (no Mini) | 2025 (no Mini) |
|---|--:|--:|
| Cohort size | 23 | 21 |
| **Boats moved ≥2 places** | **11 of 23** | **12 of 21** |
| Boats moved ≥4 places | 4 | 8 |
| Mean &#124;rank shift&#124; | 1.8 places | 3.1 places |
| Max rank shift | 9 places | 10 places |
| Points spread (1st to last) | 103 → 93 | 100 → 86 |
| Within 5 pts of winner | 2 → 4 | 1 → 2 |
| Bottom-third / top-third pts ratio | 3.39 → 2.96 | 2.33 → 1.98 |

## What changed in Series 3 standings (the head-start has decayed)

| Metric | 2024 (no Mini) | 2025 (no Mini) |
|---|--:|--:|
| Boats moved ≥2 places | 11 of 23 | 8 of 21 |
| Boats moved ≥4 places | 1 | 1 |
| Points spread (1st to last) | 106 → 104 | 80 → 81 |
| Bottom-third / top-third pts ratio | 2.93 → 2.67 | 3.10 → 2.99 |

Both seasons show the same time-decay pattern: visible reshuffle in the series right after the warm-up, almost nothing two series out.

## Optima side-by-side

| Parameter | 2024 (no Mini) | 2025 (no Mini) |
|---|--:|--:|
| `alphaUp`           | **0.034** | 0.435 |
| `alphaDown`         | **0.001** | **0.589** |
| `alphaUpReduced`    | **0.558** | 0.027 |
| `alphaDownReduced`  | **0.600** | 0.192 |
| `sdOver`            | 2.26  | 1.47 |
| `sdUnder`           | 1.50  | 1.50 |
| `F` default → optimum | 0.4405 → 0.4172 | 0.4251 → 0.3966 |
| **F improvement** | **−5.3 %** | **−6.7 %** |

## Two opposite philosophies, same improvement

**2025** wants to move *almost every boat* in Series 1, weighted toward under-performers:

- High non-extreme blend rates (`alphaUp` 0.43, `alphaDown` 0.59).
- Extreme branches essentially off (`alphaUpReduced` 0.03).
- Slow boats get pulled up aggressively, fast boats descend somewhat less aggressively.

**2024** wants to *barely move most boats*, but reset outliers hard:

- Non-extreme blend rates ≈ zero (`alphaUp` 0.03, `alphaDown` 0.001).
- Extreme branches at the top of the search space (`alphaUpReduced` 0.56, `alphaDownReduced` 0.60).
- Most boats end Series 1 on essentially their starting handicaps; a handful of outliers get reset nearly all the way to their fair-handicap values in a single race.

These are not minor tuning differences. They invert the SWNHC2015 design choices in **different** ways — 2025 fails `alphaUp ≥ alphaDown`, 2024 fails `alphaUpReduced ≤ alphaUp` and `alphaDownReduced ≤ alphaDown`. The two profiles are *qualitatively* different warm-up strategies, not points along a single spectrum.

Yet the F improvements are similar (5.3 % vs 6.7 %), and the per-series pattern is consistent across both seasons (most of the improvement in Series 2, smaller in Series 3 — exactly what the thesis predicts).

## The trajectories tell the story

The two seasons' per-boat TCF trajectory plots make the contrast visible:

- **2025**: Series 1's solid (optimum) and dashed (defaults) lines diverge dramatically. Almost every boat takes a different path under the optimum.
- **2024**: Solid and dashed lines almost overlap across the entire season. Only a handful of boats — the ones classified extreme in some race — have visibly different trajectories.

Both achieve their F improvements but via opposite mechanisms.

## What this most likely means

Three readings, ordered by plausibility:

1. **The objective surface is multimodal.** With six free parameters and a single season's worth of races to evaluate against, there can be multiple parameter combinations that produce similar fairness numbers. Differential evolution lands in different basins of attraction depending on the data. This is the standard failure mode for tuning on a small evaluation set.
2. **The "right" warm-up profile is genuinely season-specific.** The 2024 and 2025 fleets, racing in different conditions, with different starting-handicap accuracy, may legitimately need different Series-1 treatment. A universal recommended profile may not exist.
3. **One or both optima are noise spikes** that wouldn't survive resampling. Bootstrap CIs would expose this — wide CIs around each optimum would confirm.

These readings are not mutually exclusive. (1) and (3) are essentially the same statement at different scales. (2) is harder to rule in or out without more seasons.

What is *not* in doubt:

- Dropping the Mini Series helps in both seasons (tested explicitly in both 2024 and 2025).
- An optimised Series-1 profile reduces within-series points spread for Series 2 and Series 3 by 5–7 % in both seasons, with the improvement concentrated in Series 2.
- The thesis — *an aggressive Series-1 warm-up improves fairness in subsequent series* — is supported. The question is what "aggressive" should look like.

## Open questions

1. **Bootstrap CIs on both seasons.** Most direct test of how much of each optimum is signal vs noise. ~7 min compute per season with current spike settings.
2. **Multi-seed stability**: same data, different scipy DE seeds. Does the optimum jump between basins within a single season? Would directly expose multimodality without needing resampling.
3. **Shape-constrained search**: re-run both seasons restricted to the SWNHC2015 shape (`alphaUp ≥ alphaDown`, `alphaUpReduced ≤ alphaUp`, `alphaDownReduced ≤ alphaDown`, `sdOver ≥ sdUnder`). If the constrained optima cluster across seasons and give similar F improvements to the unconstrained optima, that's a much more defensible recommendation.
4. **More seasons**: 2023, 2022, etc., if available, run through the same shape. Three or four seasons would be enough to see whether per-season optima cluster anywhere consistent.
5. **Different fleets**: would Squib HPH (the smaller fleet in the same files) produce optima closer to the Puppeteer ones, or different again?
