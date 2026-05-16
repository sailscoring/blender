# Puppeteer HPH — 2024 vs 2025 comparison

> **For the bottom-line "what should I actually use" answer derived from this comparison, see [`recommended-profile.md`](recommended-profile.md).** This document is the analysis behind it.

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

## Bootstrap confidence intervals — the optima are not stable

### About bootstrap confidence intervals

The bootstrap is a statistical technique for testing how stable a result is. The idea: take the races you have, randomly sample them with replacement to make a "what-if season" (same number of races, but some races duplicated and others left out), re-run the optimiser on the resample, and see what optimum comes out. Do this 100 times; collect the distribution of optima across all the resamples.

- If the resampled optima **cluster tightly** around the same values, the original optimum is **stable** — the recommendation doesn't depend on the particular mix of races we happen to have.
- If the resampled optima **scatter across the search space**, the optimum is **unstable** — the data isn't strong enough to pin down a specific recommendation.

A sailing analogy: imagine the season has a few "decisive" races that drive the result, and a lot of "filler" races that don't. The bootstrap simulates what would have happened if the random mix had been different. If your recommendation depends heavily on a few specific races being in the sample, that's a warning sign.

The numbers below are **5–95 % confidence intervals**: 90 % of the resamples produced an optimum within this range. A wide CI means the data doesn't have a strong opinion about that parameter.

### Side-by-side bootstrap CIs (100 resamples each)

| Parameter | Search bounds | 2024 CI | 2025 CI |
|---|---|---|---|
| `alphaUp`            | [0.0, 0.6] | [0.001, 0.593] | [0.007, 0.589] |
| `alphaDown`          | [0.0, 0.6] | [0.001, 0.593] | [0.009, 0.596] |
| `alphaUpReduced`     | [0.0, 0.6] | [0.003, 0.585] | [0.017, 0.577] |
| `alphaDownReduced`   | [0.0, 0.6] | [0.004, 0.594] | [0.005, 0.571] |
| `sdOver`             | [0.5, 3.0] | [0.583, 2.901] | [0.687, 2.758] |
| `sdUnder`            | [0.5, 3.0] | [0.569, 2.370] | [0.573, 2.522] |
| **Shape conformance** | — | **5 / 100 resamples** | **2 / 100 resamples** |

**Every parameter's CI spans almost the entire search space, in both seasons.** The shape-conformance rate (whether the resample optimum respects SWNHC2015's design constraints) is near zero — the optimiser lands somewhere new on most resamples, including on which way the asymmetry should go.

## What this most likely means (revised)

Before bootstrap, three readings were on the table:

1. *The objective surface is multimodal* — many parameter combinations produce similar `F`, and DE lands in different basins.
2. *The "right" warm-up profile is genuinely season-specific* — 2024 and 2025 legitimately need different treatments.
3. *One or both optima are noise spikes* that wouldn't survive resampling.

The bootstrap evidence settles this fairly clearly:

- **(3) is essentially confirmed for both seasons.** The optima are unstable — resample the races, get a different optimum. The 2024 and 2025 reported optima are samples from a noise distribution, not signals.
- **(1) is the deeper cause** — the noise comes from a flat objective landscape, where many parameter combinations are roughly tied. Even within a single season the bootstrap finds optima all over the search space.
- **(2) becomes harder to defend.** Wide CIs in both seasons mean we cannot tell from one season's data which subset of parameter combinations is the "right" answer for that season. The 2024 / 2025 disagreement we noted earlier is exactly what a flat landscape with noise produces — different draws from the same noisy distribution.

## What is and isn't supported by the data

**Robust to the bootstrap evidence:**

- Dropping the Mini Series helps in both seasons.
- An optimised Series-1 profile *of some kind* reduces within-series points spread for Series 2 and 3 by 5–7 % in both seasons.
- The improvement is concentrated in Series 2 and decays by Series 3, in both seasons. The time-decay pattern matches the thesis prediction.
- The thesis — *an aggressive Series-1 warm-up improves fairness in subsequent series* — is supported.

**Not supported by the data:**

- A specific recommended profile. The optima we reported are unstable; any "aggressive enough" profile (high blend rates, modestly relaxed σ thresholds, in some combination) appears to produce similar improvements.
- That the asymmetry should go one way vs the other (over-performers move faster vs under-performers move faster). Both directions appear in different resamples.
- That the extreme branches should be aggressive vs essentially off. Both extremes appear in different resamples.

## Open questions

1. **Multi-seed stability**: same data, different scipy DE seeds. Would expose multimodality directly without resampling. Quick to run.
2. **Shape-constrained search**: re-run both seasons restricted to the SWNHC2015 shape (`alphaUp ≥ alphaDown`, `alphaUpReduced ≤ alphaUp`, `alphaDownReduced ≤ alphaDown`, `sdOver ≥ sdUnder`). If the constrained optima cluster across seasons and give comparable F improvements, that's the closest thing to a defensible recommendation.
3. **More seasons**: 2023, 2022, etc., if available, run through the same shape. With enough seasons, even a flat landscape might reveal a centre of mass.
4. **Different fleets**: would Squib HPH (the smaller fleet in the same files) produce a similar pattern of unstable optima but consistent ~5 % F improvement?
5. **Reframe the recommendation**: instead of "the optimum profile is X", report "any profile with `mean(alphaUp, alphaDown) ≥ K` produces ~5–7 % F improvement, regardless of the specific values." Would need a focused analysis to find that minimum K.
