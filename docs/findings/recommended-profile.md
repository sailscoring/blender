# Recommended Series-1 profile — Puppeteer HPH

> **Scope.** Best single recommendation as of the 2024 and 2025 HYC Tuesday season analyses (Puppeteer HPH fleet). One fleet, two seasons. Treat this as a starting point to try, not a settled answer.

## Recommendation

In Series 1 of the season, run NHC1 with every blend rate **doubled** relative to the SWNHC2015 defaults. From Series 2 onward, use SWNHC2015 as designed.

| Parameter | Series 1 | Series 2+ (default) |
|---|--:|--:|
| `alphaUp`           | **0.60** | 0.30 |
| `alphaDown`         | **0.30** | 0.15 |
| `alphaUpReduced`    | **0.30** | 0.15 |
| `alphaDownReduced`  | **0.15** | 0.075 |
| `sdOver`            | 1.50 (unchanged) | 1.50 |
| `sdUnder`           | 1.00 (unchanged) | 1.00 |
| `minFinishers`      | 3 (unchanged) | 3 |

One-sentence summary: *In Series 1, use SWNHC2015 with every blend rate doubled. After that, use SWNHC2015 as designed.*

## Why this profile

### Both reported per-season optima are overfit

Each season's optimisation produces a recommendation that improves *that* season but makes the *other* season **worse than the SWNHC2015 default**:

| Profile                  | F on 2024 | F on 2025 | worst |
|--------------------------|----------:|----------:|------:|
| SWNHC2015 default        | 0.4405    | 0.4251    | 0.4405 |
| 2024 reported optimum    | 0.4172    | **0.4385**↑ | 0.4385 |
| 2025 reported optimum    | **0.4471**↑ | 0.3966 | 0.4471 |
| **Doubled alphas (recommended)** | **0.4367** | **0.4179** | **0.4367** |

Doubled alphas is the only candidate so far that **improves both seasons**, and it produces the **best worst-case** of any profile tested.

### Bootstrap evidence supports a region, not a point

The [comparison doc](2024-vs-2025-puppeteer-hph-comparison.md) shows the per-season optima have 5–95 % bootstrap confidence intervals spanning **almost the entire search space** for every parameter. Translation: the data tells us "any profile in a wide region of the search space works" — it does not tell us "this exact point is best."

Doubled alphas is in the middle of that region while preserving every one of Eskdale's design ratios (2:1 over/under asymmetry, 2:1 non-extreme/extreme halving). It's the simplest point a scorer who trusts the original SWNHC2015 design can defend.

### What it actually does on the standings

Rank-shift evidence vs the SWNHC2015 default, for each assessment series:

| Year | Series | Boats moved ≥2 places | Boats moved ≥4 | Spread (1st → last) | Within 5 of winner |
|------|-------|---------------------:|---------------:|--------------------:|-------------------:|
| 2024 | S2 | 5 / 23 | 1 | 103 → 111 | 2 → 1 |
| 2024 | S3 | 4 / 23 | 1 | 106 → 106 | 1 → 2 |
| 2025 | S2 | 6 / 21 | 3 | 100 → 102 | 1 → 1 |
| 2025 | S3 | 4 / 21 | 1 | 80 → 76 | 1 → 3 |

And the per-series coefficient of variation (the F components):

| Year | Series | CoV default | CoV recommended | Δ |
|------|-------|-----------:|----------------:|--:|
| 2024 | S2 | 0.4563 | **0.4592** | +0.6 % (slightly worse) |
| 2024 | S3 | 0.4247 | 0.4141 | −2.5 % |
| 2025 | S2 | 0.3721 | 0.3616 | −2.8 % |
| 2025 | S3 | 0.4781 | 0.4742 | −0.8 % |

**The visible effect is modest** — a handful of boats finish in a slightly different rank, a few extra boats end up within 5 points of the winner. The headline aggregate F improvement of 1–2 % isn't a dramatic transformation of the leaderboard. It's a real, repeatable aggregate nudge that hides an inconsistent per-series story (see caveats).

## Honest caveats

- **The improvement is small** (1–2 % aggregate F across the two seasons; rank shifts measured in single digits per series). The 5–7 % headlines in the per-season analyses were overfit to one season each.
- **Two seasons of one fleet is a thin evidence base.** A third HYC season, a different fleet (Squib HPH in the same files), or different conditions could change this.
- **The per-series story is inconsistent across the two seasons.** In 2025, the improvement is concentrated in Series 2 (CoV −2.8 %) as the thesis predicts — the warm-up's effect is biggest in the series closest to it. In 2024, the pattern inverts: S2's CoV gets *slightly worse* (+0.6 %, with spread widening 103 → 111 and boats-within-5-of-winner dropping 2 → 1) and the entire aggregate improvement comes from S3 (CoV −2.5 %). The recommendation produces a reliable aggregate F improvement but *which series it improves* is not consistent across seasons — yet more evidence of the noise and multimodality documented in the [comparison doc](2024-vs-2025-puppeteer-hph-comparison.md).
- **More aggressive profiles do more visible work** at the cost of being harder to defend from the data:
  - *Symmetric high* (`alphaUp=0.60, alphaDown=0.60, alphaUpReduced=0.30, alphaDownReduced=0.30`): 10 of 21 boats shift ≥2 places in 2025 S2 (vs 6 with doubled alphas). Avg F 0.4258 vs 0.4273. The cost: abandons SWNHC2015's deliberate over/under asymmetry. Worth trying if a scorer wants visibly more movement and is comfortable diverging from Eskdale's design.
  - *Asymmetric triple* (`alphaUp=0.60, alphaDown=0.45, alphaUpReduced=0.45, alphaDownReduced=0.225`): slightly best F (avg 0.4251) at the cost of breaking the 2:1 ratios.

## What would change the recommendation

- **A third season** — same fleet, same shape. Would test whether doubled alphas keeps producing reliable improvement, or whether a different point in the wide bootstrap region is more consistent.
- **A shape-constrained search** — re-run the optimiser with hard constraints on the SWNHC2015 shape ratios across both seasons jointly. Would produce a defensible point inside the conforming region.
- **A different fleet** — Squib HPH (the smaller fleet in the same files) is the natural next test. If it produces a wildly different recommendation, the answer is fleet-specific and HYC needs per-fleet profiles.
- **Multi-seed runs on a single season** — would directly expose multimodality without needing a second season's data.

## Reproduce

```sh
python <<'EOF'
import blender
from pathlib import Path
RECOMMENDED = blender.NhcProfile(0.60, 0.30, 0.30, 0.15, 1.5, 1.0)
for year in (2024, 2025):
    paths = [Path(f"data/{year} Tuesday Series {s}.json") for s in (1, 2, 3)]
    season = blender.load_season(paths, "Puppeteer HPH")
    rec = blender.evaluate_profile(season, RECOMMENDED, 3)
    dflt = blender.evaluate_profile(season, blender.SWNHC2015_DEFAULT, 3)
    print(f"{year}: F default={dflt['F']:.4f}, F recommended={rec['F']:.4f}")
EOF
```
