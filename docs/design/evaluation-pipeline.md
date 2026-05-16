# Evaluation pipeline

What happens when the optimiser evaluates one candidate parameter set, for one fleet, against the 4-series HYC season data.

## Inputs

- Four Sailwave JSON files, one per series, ordered series 1 → 4.
- Candidate parameter set: six values for `alphaUp, alphaDown, alphaUpReduced, alphaDownReduced, sdOver, sdUnder`. `minFinishers` is fixed at 3 throughout.
- Target fleet identifier (by name).

## Setup (done once per optimisation run, not per candidate)

1. **Parse** all four Sailwave files. The format has known quirks (trailing commas before `}` and `]`; bare control characters inside string fields holding Windows paths; `cp1252` encoding rather than UTF-8 in some helm-name fields).
2. **Resolve the primary/alias model.** Sailwave records each physical boat once per scoring system (e.g. one entry for IRC, one for HPH); collapse aliases so each physical boat appears once.
3. **Match boats across the four files** by sail number (`compsailno`), falling back to alternate sail number (`compaltsailno`) if the primary doesn't match. Build a season-wide boat-identity mapping.
4. **Extract per-series, per-fleet data**: starting TCFs, races, starts, finish times, result codes.
5. **Pick up scoring config** (discard profile, A5.2/A5.3 DNF basis, scoring code methods) from series 1's file. Apply uniformly to all four series.

## Per-candidate evaluation

For the target fleet, with the candidate parameter set:

1. **Series 1.** Initialise each boat with the series-1 starting TCF taken from Sailwave's `comprating`. Re-score each race in order using our NHC1 engine with the **candidate parameters**. After each race, update TCFs per the SWNHC2015 algorithm (see [`nhc1-algorithm.md`](nhc1-algorithm.md)). The TCFs at the end of series 1 become the starting handicaps for series 2.

2. **Series 2, 3, 4.** For each series in order:
   - Each boat present at the end of the previous series starts with the TCF carried forward.
   - Each **late joiner** (a boat appearing in series `N` but absent from series `1..N−1`) starts with the TCF Sailwave recorded for them in this series.
   - Re-score each race in order using our NHC1 engine with the **standard SWNHC2015 defaults**. Update TCFs.

3. **Score** each series using the scoring configuration extracted in setup. Produce per-competitor gross and net series points for series 2, 3, 4.

4. **Compute `F`** — see [`objective.md`](objective.md). Return `F` (gross-based) as the optimiser objective; carry the net-based value alongside for reporting.

## Series-1 starting TCFs

Taken as ground truth from Sailwave. They are not tunable. The thesis is about the *blend* applied to series 1, not the starting point — and the starting handicaps Sailwave used are what scorers actually entered for the season, so they're the realistic starting condition we want to test against.

## Boat identity across files

Sail number is the primary key for matching boats across the four files. The Sailwave `compaltsailno` field is consulted only if the primary doesn't match. Common formatting differences that surface in real data (country-prefix variants like `GBR 1234` vs `1234`, whitespace, case) are normalised before matching.

If sail-number matching is insufficient for the real data, a scorer-supplied override mapping is the planned escape hatch — exact shape TBD once we see the actual mismatches.

## Late joiners

A boat that doesn't appear in series 1 enters the simulation in its first observed series, with the TCF Sailwave recorded as its starting handicap for that series. From that race onward it contributes to handicap updates like any other boat.

A late joiner cannot enter the cohort (the cohort requires at least `N` races in *every* series including series 1). So late joiners affect other boats' updates but their own points do not enter `F`.

## Open questions (data-dependent)

These are deliberately left open until we look at the real Sailwave files:

1. **Cohort threshold `N`.** Pick once we see the real per-series race counts. Likely 50–66 % of the series length.
2. **Fleet identity across files.** If a fleet's name or composition changes between files (boats moving Class B → Class A, a class disappearing), we'll need a rule for what counts as "the same fleet" for optimisation purposes. Likely a non-issue at HYC; defer.
3. **Scoring inquiries and abandoned races.** If the real files contain mid-series exclusions or abandoned races, we'll need to decide whether to honour them or treat the series as it was scheduled. Probably honour, but worth confirming once we see the files.
