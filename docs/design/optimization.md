# Optimisation

## Search space

Six free parameters, with plausible starting bounds:

| Parameter            | Default | Plausible range | Meaning |
|----------------------|--------:|-----------------|---------|
| `alphaUp`            | 0.30    | [0.0, 0.6]      | Non-extreme over-performer blend rate |
| `alphaDown`          | 0.15    | [0.0, 0.6]      | Non-extreme under-performer blend rate |
| `alphaUpReduced`     | 0.15    | [0.0, 0.6]      | Extreme over-performer blend rate |
| `alphaDownReduced`   | 0.075   | [0.0, 0.6]      | Extreme under-performer blend rate |
| `sdOver`             | 1.5     | [0.5, 3.0]      | Extreme threshold above mean(S), in SDs |
| `sdUnder`            | 1.0     | [0.5, 3.0]      | Extreme threshold below mean(S), in SDs |

`minFinishers` is fixed at 3 — it's a structural floor, not a blending knob.

The plausible ranges are starting estimates and may need to shift once we see how the objective behaves. An α above ~0.6 means almost discarding the prior handicap entirely; an SD threshold below ~0.5 means "almost everyone is extreme."

## Constraint policy

Search is **free**: any combination within the bounds is explored, even combinations that don't preserve SWNHC2015's design shape (e.g. `alphaDown > alphaUp`).

The recommended profile is then **reported with shape conformance flagged**:

- Does the optimum respect `alphaUp ≥ alphaDown`?
- Does it respect `alphaUpReduced ≤ alphaUp` and `alphaDownReduced ≤ alphaDown`?
- Does it respect `sdOver ≥ sdUnder`?

If the optimum violates one or more of these, that's a noteworthy finding. The SWNHC2015 design choices encode an opinion about how the algorithm should behave; an optimum that contradicts them is interesting evidence either way.

## Per-fleet scope

Each fleet in the season (e.g. Class 1 HPH, Class 2 HPH, Squib HPH) is optimised independently. The "best series-1 profile" for a 14-boat one-design fleet is allowed to differ from the best for a 5-boat mixed cruiser fleet.

A global-best profile (one parameter set across all fleets) is **not** in scope for the first pass. If the per-fleet optima cluster, we'll know to consider a global recommendation later.

## Search method

Deliberately deferred — implementation detail. The 6-D continuous search space is small enough that several approaches are plausible (grid sweep, scipy differential evolution, Bayesian optimisation, even random search with enough budget). Picked when implementation starts.

## Deliverables per fleet

### 1. Recommended series-1 profile

The optimum: six parameter values, the objective `F` at the optimum, and a side-by-side comparison to the SWNHC2015 defaults. Sketch of the report shape:

```
                       Optimum    SWNHC2015 defaults
  alphaUp              0.45       0.30
  alphaDown            0.32       0.15
  alphaUpReduced       0.18       0.15
  alphaDownReduced     0.09       0.075
  sdOver               1.20       1.5
  sdUnder              0.80       1.0

  F (gross)            0.182      0.241        (–24.5 %)
  F (net, sanity)      0.211      0.258        (–18.2 %)

  Shape conformance:
    alphaUp ≥ alphaDown                  ✓
    alphaUpReduced ≤ alphaUp             ✓
    alphaDownReduced ≤ alphaDown         ✓
    sdOver ≥ sdUnder                     ✓
```

(Numbers above are illustrative, not from real data.)

### 2. Landscape view

1D slices of `F`: vary each of the six parameters across its range while the other five sit at the optimum. Each slice is a small line plot or table. Lets a reader see which parameters matter most and how flat or peaked the optimum is along each axis.

### 3. Per-boat TCF trajectories

For each cohort boat in the fleet, plot two TCF trajectories — one under standard SWNHC2015 defaults, one under the optimum — across the full season (all four series). Lets a scorer eyeball whether the optimum is producing reasonable per-boat behaviour, not just a good aggregate number.

### 4. Bootstrap confidence

Resample races within each series (standard nonparametric bootstrap, with replacement) some number of times, redo the optimisation on each resample, and report the resulting distribution of optima. This guards against the possibility that the headline recommendation is a noise spike specific to one or two races.

Minimum bootstrap output: a confidence interval (e.g. 5–95 %) for each parameter at the optimum, and a summary of how often the bootstrap optimum respects shape conformance.
