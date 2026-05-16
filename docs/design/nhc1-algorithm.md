# NHC1 algorithm reference

The NHC1 algorithm is the **SWNHC2015 spreadsheet** by Jon Eskdale (Sailwave's author), folded into Sailwave's published handicap output. It is algorithmically and parametrically distinct from the RYA NHC 2015 specification — the two share only the per-boat fair-handicap formula and otherwise differ at every step. blender implements **NHC1 (= SWNHC2015) only**.

## Notation

| Symbol | Meaning |
|--------|---------|
| `L_i`  | Boat *i*'s current TCF entering the race |
| `ET_i` | Boat *i*'s elapsed time, in seconds |
| `O_i`  | Performance index = `100 / (ET_i / 60)` |
| `P50`  | Fleet-wide scale = `mean(L) / mean(O)` |
| `Q_i`  | Fair TCF = `O_i × P50` (algebraically equivalent to `ΣL / (ET_i · Σ(1/ET))`) |
| `S_i`  | Comparative score = `Q_i / L_i` |
| `α`    | Blend rate applied to boat *i* (one of four values; see below) |
| `Z_i`  | Pre-realignment blended TCF |
| `Z51`  | Realignment factor = `ΣL / ΣZ` (over finishers) |
| `NR_i` | Published new rating = `round(Z_i × Z51, 3)` |

Sums and means run over **finishers only**.

## Parameters (SWNHC2015 defaults)

| Name              | Spreadsheet cell | Default | Meaning |
|-------------------|------------------|--------:|---------|
| `AdjustP`         | W2               | 0.300   | Non-extreme over-performer blend rate |
| `AdjustN`         | W3               | 0.150   | Non-extreme under-performer blend rate |
| `AdjustPX`        | X2               | 0.150   | Extreme over-performer blend rate |
| `AdjustNX`        | X3               | 0.075   | Extreme under-performer blend rate |
| `SD_Over`         | T2               | 1.500   | Extreme threshold above mean(S), in SDs |
| `SD_Under`        | T3               | 1.000   | Extreme threshold below mean(S), in SDs |
| `MinFin`          | Z3               | 3       | Minimum finishers; below this no rating updates |

Two structural asymmetries are baked in:

- **Direction asymmetry.** Non-extreme over-performers move twice as fast as under-performers (0.30 vs 0.15). Extreme classification halves both rates (0.15 vs 0.075).
- **Threshold asymmetry.** A boat has to over-perform by 1.5 SDs to be extreme, but under-perform by only 1.0 SD.

## Per-race algorithm

For one race with `n` finishers (`n ≥ MinFin`; otherwise the race produces no rating updates and every boat keeps its current TCF):

1. **Performance index.** For each finisher: `O_i = 100 / (ET_i / 60)`.
2. **Fleet-wide scale.** `P50 = mean(L) / mean(O)`.
3. **Fair TCF.** For each finisher: `Q_i = O_i × P50`.
4. **Comparative score.** `S_i = Q_i / L_i`.
5. **Extreme classification.** Boat *i* is *extreme* if `S_i > mean(S) + SD_Over · sd(S)` or `S_i < mean(S) − SD_Under · sd(S)`. (Standard deviation is the *population* standard deviation, not the sample standard deviation.)
6. **Extreme branch.** For each finisher, compute a candidate `T_i` against the original `Q_i`:
   - If `Q_i > L_i`: `T_i = AdjustPX · Q_i + (1 − AdjustPX) · L_i`
   - else:           `T_i = AdjustNX · Q_i + (1 − AdjustNX) · L_i`
7. **Non-extreme branch.** Recompute the scale factor from non-extreme boats only: `W51 = mean(L_non-ext) / mean(O_non-ext)`. Then for each finisher, compute a candidate `Y_i` against `X_i = O_i × W51`:
   - If `X_i > L_i`: `Y_i = AdjustP · X_i + (1 − AdjustP) · L_i`
   - else:           `Y_i = AdjustN · X_i + (1 − AdjustN) · L_i`
8. **Combine.** `Z_i = T_i` if boat *i* is extreme, else `Z_i = Y_i`.
9. **Realign.** `Z51 = ΣL / ΣZ` (over finishers). `NR_i = round(Z_i × Z51, 3)`.

Boats that did not finish (DNC, DNF, RET, etc.) keep their TCF unchanged. They do not contribute to any sum, mean, or standard deviation in steps 1–9.

Sum conservation holds by construction: after realignment, `Σ NR ≈ Σ L` to within 3-dp cumulative rounding across the fleet.

## blender's tunable subset

Six of the seven parameters are exposed as tunables in the optimisation:

```
alphaUp           ← AdjustP    (default 0.30)
alphaDown         ← AdjustN    (default 0.15)
alphaUpReduced    ← AdjustPX   (default 0.15)
alphaDownReduced  ← AdjustNX   (default 0.075)
sdOver            ← SD_Over    (default 1.5)
sdUnder           ← SD_Under   (default 1.0)
```

`minFinishers` (`MinFin`) is held at 3. See [`optimization.md`](optimization.md) for the search space, bounds, and constraint policy.

## Verification

The implementation is verified against [`tests/fixtures/05-puppeteer-hph-sailwave-verified.yaml`](../../tests/fixtures/05-puppeteer-hph-sailwave-verified.yaml) — a Sailwave-published Puppeteer HPH race (n=14, HYC Tuesday Series 1 R1, 5 May 2026). Every `newTcf` in the fixture is the value Sailwave actually emitted; our engine must reproduce all 14 to 3 dp.
