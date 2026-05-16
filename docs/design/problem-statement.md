# Problem statement

## Context

NHC1 — Sailwave's built-in progressive handicap algorithm, which is the SWNHC2015 spreadsheet by Jon Eskdale folded into Sailwave — is the dominant time-on-time progressive-handicap system in Irish and UK cruiser racing. Each boat carries a Time Correction Factor (TCF) that is updated after each race: under-performers get an easier rating next time, over-performers get a harder one. The blend rate determines how aggressively each race updates the rating.

The SWNHC2015 defaults — `alphaUp = 0.30, alphaDown = 0.15, alphaUpReduced = 0.15, alphaDownReduced = 0.075, sdOver = 1.5, sdUnder = 1.0` — were chosen to balance two opposing forces: fast enough that the handicaps track real boat performance over a season, but slow enough that one bad race doesn't crater a boat's rating.

A season at HYC typically runs four series back-to-back, with handicaps carrying over from the end of one series into the start of the next. The handicaps at the start of series 1 are seeded from various sources (carry-over from the previous year, scorer estimates for new boats) and are usually somewhat off — sometimes substantially. At the standard blend rates, recovering from a bad seed can take many races.

## The thesis

> If we use a more aggressive set of NHC blend parameters in the first series of the season, the resulting handicaps at the end of the season should form a better basis for "fair racing" for the rest of the season using less aggressive parameters.

Motivating ticket: issue #143 in the upstream [Sail Scoring](https://sailscoring.ie) repo (*HYC's aggressive-vs-standard blend experiment*).

The intuition: at season start the handicaps are likely off "fair." Aggressive blending in series 1 will produce volatile in-series scoring (the handicaps are still settling) but should land at handicaps that are much closer to fair by the time series 2 begins. Series 2–4 then run on standard NHC1 parameters and benefit from the head start.

## What "fair" means here

A racing fleet is "fair" when no boat has a systemic TCF advantage. The intuition is **anyone can win on the day** — race-by-race results are dominated by who sailed best in the conditions, not by which boat happens to have the easier rating.

We operationalise this as: within a series scored under stable handicaps, no single boat or small group of boats dominates. If the handicaps are right, the points distribution across competitors should be relatively flat.

This is deliberately *not* "rank persistence across series" — that framing would push the optimiser toward parameter sets that produce stable rankings (the same boats always winning), which is the opposite of the anyone-can-win intuition.

## What the tool does

Given a real 4-series HYC season's worth of Sailwave JSON exports, blender searches for the per-fleet NHC1 parameter set that minimises within-series score spread across series 2, 3, and 4, when:

- Series 1 is scored with the candidate parameter set.
- Series 2, 3, and 4 are scored with standard NHC1 defaults.
- TCFs carry from the end of series 1 into the start of series 2, and through 2–4 thereafter.
- Series-1 starting handicaps are taken as ground truth (whatever Sailwave used).

The precise scalar objective is in [`objective.md`](objective.md).

## What "done" looks like

For each fleet in the season, the tool outputs:

- A recommended series-1 parameter set, with the optimised objective value and a comparison to the SWNHC2015 defaults.
- A landscape view — 1D slices of the objective varying each parameter across its range while the others sit at the optimum.
- Per-boat TCF trajectories under standard vs. optimised series-1 parameters, across all four series.
- A bootstrap-based confidence estimate on the optimum: resample races and recompute the optimum, to guard against optima that are noise spikes.

## Scope

**In scope:**

- NHC1 (= SWNHC2015) only. Other progressive systems (RYA NHC 2015, ECHO) are out of scope.
- A single HYC season (4 Sailwave files). Multi-season optimisation is out of scope.
- Per-fleet optimisation. A single global parameter set across fleets is out of scope for the first pass.
- Six of the seven SWNHC2015 parameters as tunables (`alphaUp, alphaDown, alphaUpReduced, alphaDownReduced, sdOver, sdUnder`). `minFinishers` is held at 3.
- A standalone command-line research tool. Integration into the Sail Scoring app is out of scope.

**Out of scope:**

- Recommending changes to NHC1 outside the series-1 warm-up context.
- Operational changes to how series are scored (discard rules, codes, etc.).
- Tuning starting handicaps themselves; series-1 starting TCFs are taken as ground truth.

## Open questions

Two questions are deferred until we look at the real Sailwave files:

1. **Cohort threshold `N`.** The objective is computed across boats that sailed at least `N` races in each of the four series. A sensible default for `N` depends on the typical race count per series and the fleet sizes in the real data.
2. **Fleet membership stability.** If a fleet's membership churns substantially across the four series — boats moving between classes, a class disappearing — "optimise per fleet" needs a rule for handling it. Likely a non-issue at HYC but worth verifying.
