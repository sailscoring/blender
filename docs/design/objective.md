# Objective function

The optimiser minimises a single scalar `F` computed from the gross-points standings of series 2, 3, and 4 after the full evaluation pipeline (see [`evaluation-pipeline.md`](evaluation-pipeline.md)) has run.

## Definition

For each of series 2, 3, 4:

1. Identify the **cohort** — competitors in the fleet who sailed at least `N` races in *every* one of the four series (`N` configurable; sensible default TBD once we see the data).
2. Compute each cohort competitor's **gross series points** — the sum of per-race points before discards, using the scoring configuration inherited from series 1's Sailwave file.
3. Compute the coefficient of variation (`CoV = stdev / mean`) of those gross series points across the cohort.

Aggregate across series 2, 3, 4 by taking the mean of the three per-series CoVs:

```
F = ( CoV(series 2 gross) + CoV(series 3 gross) + CoV(series 4 gross) ) / 3
```

Lower `F` is better. Optimisation is per fleet.

## Why CoV and not raw variance

CoV is scale-invariant. Larger series (more races) produce larger raw points totals; CoV divides out that scaling so series 2's contribution to `F` is comparable to series 4's even if they have different race counts.

## Why gross, not net

Discards artificially compress score variance — the worst race for every boat is removed, which flattens the distribution mechanically rather than because the handicaps are fair. Optimising on gross gives the optimiser a cleaner statistical signal.

Net (post-discards) series points are computed and reported alongside gross as a sanity check: a recommended profile that looks great on gross but worse on net is worth interrogating.

## Why "within each series" and not "across series"

We're testing whether the racing in series 2, 3, 4 is internally fair — not whether the same boats appear at the top of each series.

"Variance of a boat's rank across series 2–4" would push the optimiser toward parameter sets that produce *stable* rankings (the same boats always winning). That contradicts the anyone-can-win intuition (see [`problem-statement.md`](problem-statement.md)).

"CoV within each series" instead pushes the optimiser toward parameter sets that produce flat points distributions — no single boat or small group dominating any of the three settled series. That matches the intuition: a perfectly handicapped fleet would have every boat with roughly equal expected season points.

## Why three series, not just one

Averaging across all three settled series smooths out series-specific noise (a stormy weekend, a missing race, a regatta-week cohort that skewed the field). It also stress-tests the optimum: a recommendation that's only good for series 2 isn't a real win.

## Cohort gating

The "at least `N` races in every series" filter ensures the same set of boats contributes to all three per-series CoVs. Without it, churn would mean a different cohort per series and the three CoVs wouldn't be comparable.

Boats failing the filter still race in the simulation — their finishes still drive handicap updates for everyone else — but their points do not enter `F`. They are scored, just not counted.

## Reporting alongside the optimiser

The headline output is `F` at the optimum, but the per-fleet report (see [`optimization.md`](optimization.md)) also surfaces:

- `F` under the SWNHC2015 defaults, for direct comparison.
- The three per-series CoVs separately, so we can see whether the optimum improves all three or trades off between them.
- Both gross-based and net-based `F`, side-by-side, even though only the gross-based value drives the search.
