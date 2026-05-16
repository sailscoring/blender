#!/usr/bin/env python3
"""blender — search NHC1 series-1 blend parameters that yield the fairest
racing across the remaining series of a season.

The first --series file is the tuning series (its blend parameters are
optimised); every remaining file is scored with the SWNHC2015 defaults
and contributes to the objective F.

Design: docs/design/. This is the spike implementation — one file, scipy DE,
matplotlib reports. Built to get to first findings on real HYC data, not to
live forever.

Usage:
    python blender.py optimize \\
        --series s1.json s2.json s3.json \\
        --fleet "Class 1 HPH" \\
        --out out/class-1-hph
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from statistics import mean, pstdev
from typing import Any, Iterable

# -------------------------------------------------------------------
# SWNHC2015 / NHC1 engine
#
# Lifted verbatim (signature, body, comments) from the upstream
# Sail Scoring repo's reverse-engineering reference at
# `reference/data/2026-hyc-club-racing/sailwave-nhc1-reverse.py`
# (function `nr_swnhc2015_full`). Reproduces Sailwave's published
# NewRating column to zero error across all 34 finishers of the five
# HYC test fleets in tests/fixtures/05-puppeteer-hph-sailwave-verified.yaml.
# Do not change without re-verifying against that fixture.
# -------------------------------------------------------------------
def nr_swnhc2015_full(rows,
                      alpha_p=0.30, alpha_n=0.15,
                      alpha_px=0.15, alpha_nx=0.075,
                      sd_over=1.5, sd_under=1.0,
                      min_fin=3):
    """The actual SWNHC2015 / Sailwave NHC1 formula, reverse-engineered from
    Jon Eskdale's SWNHC2015.xls (version 2014-01-05-0).

    Reproduces Sailwave's NewRating column to zero error on all 5 test races.
    See docs/design/nhc1-algorithm.md."""
    n = len(rows)
    if n < min_fin:
        return {r["sail"]: round(r["tcf"], 3) for r in rows}

    L  = [r["tcf"] for r in rows]
    ET = [r["et"] for r in rows]

    # 1. Performance index and fleet-wide P50 multiplier
    O   = [100.0 / (et / 60.0) for et in ET]
    P50 = (sum(L) / n) / (sum(O) / n)
    Q   = [O[i] * P50 for i in range(n)]

    # 2. Comparative score and extreme classification
    S    = [Q[i] / L[i] for i in range(n)]
    Smu  = mean(S)
    Ssd  = pstdev(S)
    hi   = Smu + sd_over  * Ssd
    lo   = Smu - sd_under * Ssd
    extreme = [(s > hi) or (s < lo) for s in S]

    # 3. Extreme branch (uses original Q_i)
    T = [alpha_px * Q[i] + (1 - alpha_px) * L[i] if Q[i] > L[i]
         else alpha_nx * Q[i] + (1 - alpha_nx) * L[i] for i in range(n)]

    # 4. Non-extreme branch — recompute P50 from non-extremes
    Ln = [L[i] for i in range(n) if not extreme[i]]
    On = [O[i] for i in range(n) if not extreme[i]]
    W51 = (sum(Ln)/len(Ln)) / (sum(On)/len(On)) if Ln else P50
    X = [O[i] * W51 for i in range(n)]
    Y = [alpha_p * X[i] + (1 - alpha_p) * L[i] if X[i] > L[i]
         else alpha_n * X[i] + (1 - alpha_n) * L[i] for i in range(n)]

    # 5. Combine and 6. realign
    Z = [T[i] if extreme[i] else Y[i] for i in range(n)]
    Z51 = sum(L) / sum(Z)
    return {rows[i]["sail"]: round(Z[i] * Z51, 3) for i in range(n)}


# Tunable parameter bundle. The seventh SWNHC2015 parameter, min_fin, is
# held at 3 throughout (see docs/design/optimization.md). The defaults are
# Eskdale's SWNHC2015 values — also what blender uses for series 2-4.
@dataclass(frozen=True)
class NhcProfile:
    alpha_up: float = 0.30          # AdjustP
    alpha_down: float = 0.15        # AdjustN
    alpha_up_reduced: float = 0.15  # AdjustPX
    alpha_down_reduced: float = 0.075  # AdjustNX
    sd_over: float = 1.5
    sd_under: float = 1.0

    def as_tuple(self) -> tuple[float, ...]:
        return (self.alpha_up, self.alpha_down,
                self.alpha_up_reduced, self.alpha_down_reduced,
                self.sd_over, self.sd_under)

    @classmethod
    def from_array(cls, x: Iterable[float]) -> "NhcProfile":
        a_up, a_dn, a_up_red, a_dn_red, sd_o, sd_u = x
        return cls(a_up, a_dn, a_up_red, a_dn_red, sd_o, sd_u)


SWNHC2015_DEFAULT = NhcProfile()


def apply_engine(rows: list[dict], profile: NhcProfile) -> dict[str, float]:
    """Wrapper that adapts an NhcProfile to nr_swnhc2015_full's kwargs."""
    return nr_swnhc2015_full(
        rows,
        alpha_p=profile.alpha_up, alpha_n=profile.alpha_down,
        alpha_px=profile.alpha_up_reduced, alpha_nx=profile.alpha_down_reduced,
        sd_over=profile.sd_over, sd_under=profile.sd_under,
    )


# -------------------------------------------------------------------
# Sailwave JSON parser
#
# Lifted from the upstream Sail Scoring repo's converter
# (`sailwave-to-sailscoring.py`): JSON quirks handling, primary/alias
# collapsing, scoring-code resolution, fleet-suffix detection. Trimmed
# to what blender needs — NHC fleets only.
# -------------------------------------------------------------------
SCORING_SUFFIX_TO_SYSTEM: dict[str, str] = {
    " HPH": "nhc",
    " IRC": "irc",
    " Scr": "scratch",
}

# Sailwave 'method' strings for fixed penalty codes
SAILWAVE_METHOD_SERIES_PLUS = "Boats in series +"  # RRS A5.2 (entries-based)
SAILWAVE_METHOD_RACE_PLUS = "Boats in race +"      # RRS A5.3 (starting-area)
SAILWAVE_METHOD_SCORE_LIKE = "Score like"

# Sailwave result-type codes
SAILWAVE_RRESTYP_NO_RESULT = "0"
SAILWAVE_RRESTYP_POSITION_ONLY = "1"
SAILWAVE_RRESTYP_FINISHED = "4"
SAILWAVE_RRESTYP_CODED = "3"

# Result codes that score at starters + 1 under A5.3 (or entries + 1 under A5.2)
STARTERS_BASE_CODES = {"DNF", "DNS", "OCS", "NSC", "RET", "DSQ", "DNE", "UFD"}
# Result codes that always score at entries + 1 regardless of config
ENTRIES_BASE_CODES = {"DNC", "BFD"}
# Codes that score 0 / are discardable / etc — for the spike, we just treat
# anything not in the two sets above as entries + 1 and warn.

SAILWAVE_CODES = {
    "DNC", "DNS", "DNF", "RET", "RAF", "OCS", "NSC", "DSQ", "DNE", "UFD",
    "BFD", "RDG",
}


def load_sailwave_json(path: Path) -> dict[str, Any]:
    """Sailwave 2.38 emits trailing commas and bare \\r / \\t inside string
    fields (Windows paths). cp1252 decoding tolerates non-UTF-8 bytes in
    helm names; strict=False tolerates the control chars."""
    raw = path.read_text(encoding="cp1252")
    fixed = re.sub(r",(\s*[}\]])", r"\1", raw)
    return json.loads(fixed, strict=False)


def detect_scoring_system(compfleet: str) -> str:
    for suffix, system in SCORING_SUFFIX_TO_SYSTEM.items():
        if compfleet.endswith(suffix):
            return system
    return "nhc"  # default for bare fleet names


def resolve_sailwave_code(codes: dict, code: str,
                          _seen: set[str] | None = None) -> dict | None:
    """Walk the 'Score like' indirection to the underlying method entry."""
    if _seen is None:
        _seen = set()
    if code in _seen:
        return None
    _seen.add(code)
    entry = codes.get(code)
    if not entry:
        return None
    if entry.get("method") == SAILWAVE_METHOD_SCORE_LIKE:
        return resolve_sailwave_code(codes, entry.get("value", ""), _seen)
    return entry


def detect_dnf_scoring(sw: dict) -> str:
    """Returns 'startingArea' (A5.3) or 'seriesEntries' (A5.2). Defaults to
    seriesEntries if the Sailwave config is missing or unrecognised."""
    handle = (sw.get("globals", {}) or {}).get("serscoringhandle")
    systems = sw.get("scoring-systems", {}) or {}
    if not handle or handle not in systems:
        return "seriesEntries"
    codes = systems[handle].get("scoring-codes", {}) or {}
    dnf = resolve_sailwave_code(codes, "DNF")
    if not dnf:
        return "seriesEntries"
    method = dnf.get("method", "")
    if method == SAILWAVE_METHOD_RACE_PLUS:
        return "startingArea"
    return "seriesEntries"


def parse_time(t: str | None) -> str | None:
    """Normalise the Sailwave time formats to HH:MM:SS.

    Seen in real files: HH:MM:SS, HH.MM.SS, HHMMSS, and HH:MM (no seconds).
    """
    if not t:
        return None
    t = t.strip()
    if not t:
        return None
    if t.count(":") == 2:
        return t
    if t.count(":") == 1:
        return t + ":00"
    if t.count(".") == 2:
        return t.replace(".", ":")
    if t.count(".") == 1:
        return t.replace(".", ":") + ":00"
    if len(t) == 6 and t.isdigit():
        return f"{t[0:2]}:{t[2:4]}:{t[4:6]}"
    if len(t) == 4 and t.isdigit():
        return f"{t[0:2]}:{t[2:4]}:00"
    return None


def hms_to_seconds(t: str) -> int:
    h, m, s = (int(x) for x in t.split(":"))
    return h * 3600 + m * 60 + s


def parse_start_string(s: str) -> tuple[tuple[str, ...], str] | None:
    """Sailwave race-starts payload: 'Fleet^<NAME>^...|HH.MM.SS|...'

    Some files (seen in 2024 HYC data) put two fleets in one start by
    repeating the 'Fleet^<NAME>^' pattern: 'Fleet^A^^^Fleet^B^^^...'.
    Both A and B share the same gun. We return every fleet name found
    in the head so the caller can match any of them.
    """
    parts = s.split("|")
    if len(parts) < 2:
        return None
    tokens = parts[0].split("^")
    fleets: list[str] = []
    for i, tok in enumerate(tokens):
        if tok == "Fleet" and i + 1 < len(tokens):
            name = tokens[i + 1].strip()
            if name:
                fleets.append(name)
    if not fleets:
        return None
    start_time = parse_time(parts[1])
    if not start_time:
        return None
    return tuple(fleets), start_time


# -------------------------------------------------------------------
# Data model — what blender actually carries around
# -------------------------------------------------------------------
@dataclass
class Competitor:
    """One physical boat. Identity is the sail number (with alt fallback)."""
    sail_number: str
    alt_sail_number: str
    name: str
    boat_name: str
    nhc_starting_tcf: float | None  # rating for the fleet under consideration


@dataclass
class Finish:
    """One result row in one race for one boat."""
    sail_number: str          # for cross-file matching
    finish_time: str | None   # HH:MM:SS, or None for coded finishes
    code: str | None          # DNF, DNC, RET, etc.; None for a clean finish
    position: int | None      # Sailwave rpos for position-only (no time)


@dataclass
class Race:
    number: int
    start_time: str | None   # HH:MM:SS for the target fleet's start
    finishes: list[Finish]


@dataclass
class FleetSeries:
    """One fleet's data for one series."""
    fleet_name: str
    series_index: int        # 0..3
    competitors: list[Competitor]
    races: list[Race]


@dataclass
class Season:
    """All four series for one fleet, joined on sail number."""
    fleet_name: str
    series: list[FleetSeries]   # length 4, ordered series 1..4
    dnf_scoring: str            # 'startingArea' or 'seriesEntries'


# -------------------------------------------------------------------
# Extraction — Sailwave file → FleetSeries for the named fleet
# -------------------------------------------------------------------
def normalise_sail(s: str) -> str:
    """Match-key for cross-file boat identity. Uppercase, no whitespace."""
    return re.sub(r"\s+", "", (s or "").upper())


def extract_fleet_series(sw: dict, fleet_name: str, series_index: int) -> FleetSeries:
    """Pull one fleet's competitors and races out of one Sailwave file."""
    raw_comps = sw.get("competitors", {}) or {}
    raw_races = sw.get("races", {}) or {}
    raw_results = sw.get("results", {}) or {}

    # Resolve aliases: each physical boat appears once as the primary;
    # other entries point at it via compalias. For one fleet we just need
    # the primary or alias that lists this fleet under compfleet.
    aliases_of: dict[str, list[str]] = defaultdict(list)
    for k, v in raw_comps.items():
        target = v.get("compalias", "0")
        if target != "0":
            aliases_of[target].append(k)

    competitors: list[Competitor] = []
    handle_to_sail: dict[str, str] = {}   # Sailwave competitor ID → sail #
    for k, v in raw_comps.items():
        if v.get("compalias", "0") != "0":
            continue
        if v.get("compexclude") == "1":
            continue

        # Walk primary + aliases; pick the entry whose compfleet matches.
        records = [(k, v)]
        for ak in aliases_of.get(k, []):
            alias = raw_comps[ak]
            if alias.get("compexclude") != "1":
                records.append((ak, alias))

        matched = None
        for handle, rec in records:
            if rec.get("compfleet", "") == fleet_name:
                matched = (handle, rec)
                break
        if not matched:
            continue

        handle, rec = matched
        rating = rec.get("comprating", "").strip()
        try:
            starting_tcf = float(rating) if rating else None
        except ValueError:
            starting_tcf = None

        sail = v.get("compsailno", "").strip()
        alt_sail = v.get("compaltsailno", "").strip()
        competitors.append(Competitor(
            sail_number=sail,
            alt_sail_number=alt_sail,
            name=v.get("comphelmname", "").strip(),
            boat_name=v.get("compboat", "").strip(),
            nhc_starting_tcf=starting_tcf,
        ))
        # Both the primary handle and any alias handles point at this boat's
        # sail number, because Sailwave attaches results to one of them.
        for h, _ in records:
            handle_to_sail[h] = sail

    # Walk races; for each one, pull starts (looking for our fleet's gun
    # time) and finishes (for the competitors we picked up above).
    results_by_race: dict[str, list[dict]] = defaultdict(list)
    for r in raw_results.values():
        results_by_race[r.get("racHandle", "")].append(r)

    sorted_races = sorted(
        raw_races.items(),
        key=lambda kv: int(kv[1].get("racerank", kv[0])),
    )

    races: list[Race] = []
    for race_handle, race_rec in sorted_races:
        start_time: str | None = None
        for raw_start in (race_rec.get("starts", {}) or {}).values():
            parsed = parse_start_string(raw_start)
            if parsed and fleet_name in parsed[0]:
                start_time = parsed[1]
                break

        # Collapse primary+alias result rows for the same physical boat
        # into one finish (Sailwave records identical rft/rcod on both).
        by_sail: dict[str, Finish] = {}
        for res in results_by_race.get(race_handle, []):
            handle = res.get("comHandle", "")
            sail = handle_to_sail.get(handle)
            if not sail or sail in by_sail:
                continue
            rrestyp = res.get("rrestyp", SAILWAVE_RRESTYP_NO_RESULT)
            if rrestyp == SAILWAVE_RRESTYP_NO_RESULT:
                continue
            if rrestyp in (SAILWAVE_RRESTYP_FINISHED, SAILWAVE_RRESTYP_POSITION_ONLY):
                try:
                    pos = int(res.get("rpos", "")) if res.get("rpos") else None
                except ValueError:
                    pos = None
                by_sail[sail] = Finish(
                    sail_number=sail,
                    finish_time=parse_time(res.get("rft", "")),
                    code=None,
                    position=pos,
                )
            elif rrestyp == SAILWAVE_RRESTYP_CODED:
                code = (res.get("rcod", "") or "").strip().upper()
                if code:
                    by_sail[sail] = Finish(
                        sail_number=sail,
                        finish_time=None,
                        code=code,
                        position=None,
                    )

        # Skip races nobody in this fleet sailed (probably not for this fleet).
        if not by_sail:
            continue

        races.append(Race(
            number=int(race_rec.get("racerank", len(races) + 1)),
            start_time=start_time,
            finishes=list(by_sail.values()),
        ))

    return FleetSeries(
        fleet_name=fleet_name,
        series_index=series_index,
        competitors=competitors,
        races=races,
    )


def list_fleets(sw: dict) -> list[str]:
    """Distinct compfleet names in the file (any scoring system)."""
    seen: list[str] = []
    for c in (sw.get("competitors", {}) or {}).values():
        if c.get("compexclude") == "1":
            continue
        name = c.get("compfleet")
        if name and name not in seen:
            seen.append(name)
    return seen


def load_season(paths: list[Path], fleet_name: str) -> Season:
    """Parse all Sailwave files and extract the target fleet.

    The first file is the series whose blend parameters are tuned;
    every remaining file is scored with the SWNHC2015 defaults and
    contributes to the objective F.
    """
    if len(paths) < 2:
        sys.exit(f"need at least 2 Sailwave files (1 tuning + 1+ assessment), "
                 f"got {len(paths)}")
    files = [load_sailwave_json(p) for p in paths]
    series = [extract_fleet_series(f, fleet_name, i) for i, f in enumerate(files)]
    # Inherit DNF scoring from the tuning series (series 1).
    dnf = detect_dnf_scoring(files[0])
    return Season(fleet_name=fleet_name, series=series, dnf_scoring=dnf)


# -------------------------------------------------------------------
# Engine driver — run NHC1 across a series, carrying TCFs forward
# -------------------------------------------------------------------
@dataclass
class RaceScore:
    """One competitor's result in one race after scoring."""
    sail_number: str
    finish_time: str | None
    code: str | None
    elapsed_seconds: int | None
    tcf_applied: float | None    # the TCF used to compute CT
    corrected_seconds: float | None
    rank: int | None             # within-fleet rank (only for finishers)
    points: float                # RRS A points for this race


@dataclass
class SeriesResult:
    """A fleet's per-race scores plus the carry-out TCFs."""
    fleet_name: str
    series_index: int
    race_scores: list[list[RaceScore]]      # one inner list per race
    carry_out_tcf: dict[str, float]         # sail # → TCF after the final race


def run_series(
    fs: FleetSeries,
    starting_tcfs: dict[str, float],
    profile: NhcProfile,
    dnf_scoring: str,
) -> SeriesResult:
    """Score every race in the series; update TCFs per the profile."""
    # Working TCFs — start from carry-in, fall back to per-competitor
    # starting TCF for boats new in this series (late joiners).
    tcfs: dict[str, float] = dict(starting_tcfs)
    for c in fs.competitors:
        if c.sail_number not in tcfs and c.nhc_starting_tcf is not None:
            tcfs[c.sail_number] = c.nhc_starting_tcf

    race_scores: list[list[RaceScore]] = []

    for race in fs.races:
        scores = score_race(race, tcfs, dnf_scoring,
                            entries=len(fs.competitors))
        race_scores.append(scores)
        # Update TCFs using the in-fleet engine on finishers with valid times.
        new_tcfs = update_tcfs(race, scores, tcfs, profile)
        tcfs.update(new_tcfs)

    return SeriesResult(
        fleet_name=fs.fleet_name,
        series_index=fs.series_index,
        race_scores=race_scores,
        carry_out_tcf=tcfs,
    )


def score_race(
    race: Race,
    tcfs: dict[str, float],
    dnf_scoring: str,
    entries: int,
) -> list[RaceScore]:
    """RRS A scoring for one race. Per-race rank by corrected time; coded
    finishes scored at starters+1 (A5.3) or entries+1 (A5.2)."""
    if not race.start_time:
        # No gun time for this fleet — every boat scores as a no-result.
        return [RaceScore(
            sail_number=f.sail_number,
            finish_time=f.finish_time, code=f.code,
            elapsed_seconds=None, tcf_applied=None,
            corrected_seconds=None, rank=None,
            points=float(entries + 1),
        ) for f in race.finishes]

    start_s = hms_to_seconds(race.start_time)
    finishers: list[tuple[str, int, float, float]] = []  # sail, et, tcf, ct
    others: list[Finish] = []

    for f in race.finishes:
        if f.code or not f.finish_time:
            others.append(f)
            continue
        tcf = tcfs.get(f.sail_number)
        if tcf is None:
            # No rating — can't compute CT. Treat as non-finisher for scoring.
            others.append(f)
            continue
        et = hms_to_seconds(f.finish_time) - start_s
        if et <= 0:
            others.append(f)
            continue
        ct = et * tcf
        finishers.append((f.sail_number, et, tcf, ct))

    # Rank finishers by corrected time; ties get the same rank, next boat
    # gets rank+number-of-tied. (RRS A8.1 averaged-rank ties are common
    # for series scoring; for the spike, integer ranks are fine because
    # CT ties in HPH are vanishingly rare at second-precision finish times.)
    finishers.sort(key=lambda t: t[3])
    starters = len(finishers) + sum(1 for f in others if f.code not in ("DNC",))
    # Points-base sizing: A5.2 → entries+1 for all coded finishes;
    # A5.3 → starters+1 for "starters-base" codes, entries+1 for DNC/BFD.
    entries_plus_one = float(entries + 1)
    starters_plus_one = float(starters + 1)

    scores: list[RaceScore] = []
    for rank, (sail, et, tcf, ct) in enumerate(finishers, start=1):
        scores.append(RaceScore(
            sail_number=sail,
            finish_time=None,  # not needed for downstream
            code=None,
            elapsed_seconds=et,
            tcf_applied=tcf,
            corrected_seconds=ct,
            rank=rank,
            points=float(rank),
        ))

    for f in others:
        code = (f.code or "").strip().upper() or "DNC"
        if code in ENTRIES_BASE_CODES:
            pts = entries_plus_one
        elif code in STARTERS_BASE_CODES:
            pts = starters_plus_one if dnf_scoring == "startingArea" else entries_plus_one
        else:
            # Unknown code: be conservative, score as entries+1 (a DNC-like penalty).
            pts = entries_plus_one
        scores.append(RaceScore(
            sail_number=f.sail_number,
            finish_time=f.finish_time, code=code,
            elapsed_seconds=None, tcf_applied=tcfs.get(f.sail_number),
            corrected_seconds=None, rank=None,
            points=pts,
        ))

    return scores


def update_tcfs(
    race: Race,
    scores: list[RaceScore],
    tcfs: dict[str, float],
    profile: NhcProfile,
) -> dict[str, float]:
    """Run the SWNHC2015 engine on the finishers; return new TCFs by sail #."""
    rows = []
    for s in scores:
        if s.rank is None:
            continue  # non-finishers carry their TCF forward unchanged
        rows.append({
            "sail": s.sail_number,
            "tcf": s.tcf_applied,
            "et": s.elapsed_seconds,
        })
    if not rows:
        return {}
    return apply_engine(rows, profile)


# -------------------------------------------------------------------
# Cohort + objective F
# -------------------------------------------------------------------
def cohort_sails(season: Season, min_races: int) -> set[str]:
    """Sail numbers of boats with at least min_races finishes (any code that
    yielded points, including coded) in every one of the four series."""
    qualifying_per_series: list[set[str]] = []
    for fs in season.series:
        per_sail_count: dict[str, int] = defaultdict(int)
        for race in fs.races:
            for f in race.finishes:
                per_sail_count[f.sail_number] += 1
        qualifying_per_series.append(
            {s for s, n in per_sail_count.items() if n >= min_races}
        )
    if not qualifying_per_series:
        return set()
    out = qualifying_per_series[0]
    for q in qualifying_per_series[1:]:
        out = out & q
    return out


def series_gross_points(result: SeriesResult, cohort: set[str]) -> dict[str, float]:
    """Total points per cohort boat across this series (gross, no discards)."""
    totals: dict[str, float] = defaultdict(float)
    for race_scores in result.race_scores:
        for s in race_scores:
            if s.sail_number in cohort:
                totals[s.sail_number] += s.points
    return dict(totals)


def cov(values: Iterable[float]) -> float:
    vs = list(values)
    if not vs:
        return 0.0
    mu = sum(vs) / len(vs)
    if mu == 0:
        return 0.0
    sd = pstdev(vs)
    return sd / mu


# -------------------------------------------------------------------
# Reader-friendly metrics — translate CoV into rank/points language
# -------------------------------------------------------------------
@dataclass
class SeriesDistribution:
    """Properties of one series' gross-points distribution across the cohort."""
    cohort_size: int
    points_range: float          # max - min (1st to last)
    within_5_of_winner: int      # cohort boats within 5 pts of the leader
    bottom_top_ratio: float      # bottom-third pts sum / top-third pts sum


def compute_series_distribution(result: "SeriesResult", cohort: set[str]) -> SeriesDistribution:
    pts = series_gross_points(result, cohort)
    vals = sorted(pts.values())
    n = len(vals)
    if n == 0:
        return SeriesDistribution(0, 0.0, 0, 0.0)
    leader = vals[0]
    within_5 = sum(1 for p in vals if p <= leader + 5)
    third = max(1, n // 3)
    top_sum = sum(vals[:third])
    bottom_sum = sum(vals[-third:])
    ratio = bottom_sum / top_sum if top_sum > 0 else 0.0
    return SeriesDistribution(
        cohort_size=n,
        points_range=vals[-1] - vals[0],
        within_5_of_winner=within_5,
        bottom_top_ratio=ratio,
    )


@dataclass
class RankShiftSummary:
    """How much did boats' ranks change between two profiles' series scoring?"""
    moved_up: int
    moved_down: int
    unchanged: int
    shifted_2_or_more: int
    shifted_4_or_more: int
    mean_abs_shift: float
    max_abs_shift: int


def compute_rank_shifts(
    result_baseline: "SeriesResult",
    result_compare: "SeriesResult",
    cohort: set[str],
) -> RankShiftSummary:
    base = series_gross_points(result_baseline, cohort)
    cmp_ = series_gross_points(result_compare, cohort)
    base_rank = {s: r for r, (s, _) in enumerate(
        sorted(base.items(), key=lambda x: x[1]), 1)}
    cmp_rank = {s: r for r, (s, _) in enumerate(
        sorted(cmp_.items(), key=lambda x: x[1]), 1)}
    shifts = [cmp_rank[s] - base_rank[s]
              for s in cohort if s in base_rank and s in cmp_rank]
    if not shifts:
        return RankShiftSummary(0, 0, 0, 0, 0, 0.0, 0)
    return RankShiftSummary(
        moved_up=sum(1 for v in shifts if v < 0),
        moved_down=sum(1 for v in shifts if v > 0),
        unchanged=sum(1 for v in shifts if v == 0),
        shifted_2_or_more=sum(1 for v in shifts if abs(v) >= 2),
        shifted_4_or_more=sum(1 for v in shifts if abs(v) >= 4),
        mean_abs_shift=sum(abs(v) for v in shifts) / len(shifts),
        max_abs_shift=max(abs(v) for v in shifts),
    )


def compute_leaderboard_rows(
    result_baseline: "SeriesResult",
    result_compare: "SeriesResult",
    cohort: set[str],
    names: dict[str, str],
    top_n: int = 10,
) -> list[dict]:
    """Side-by-side leaderboard, sorted by baseline rank."""
    base = series_gross_points(result_baseline, cohort)
    cmp_ = series_gross_points(result_compare, cohort)
    base_lb = sorted(base.items(), key=lambda x: x[1])
    cmp_rank = {s: r for r, (s, _) in enumerate(
        sorted(cmp_.items(), key=lambda x: x[1]), 1)}
    rows = []
    for rank, (sail, p_base) in enumerate(base_lb[:top_n], 1):
        rows.append({
            "base_rank": rank,
            "sail": sail,
            "name": names.get(sail, sail),
            "pts_base": p_base,
            "pts_cmp": cmp_.get(sail, 0.0),
            "cmp_rank": cmp_rank.get(sail, 0),
            "delta": cmp_rank.get(sail, 0) - rank,
        })
    return rows


def boat_names_in_season(season: "Season") -> dict[str, str]:
    """Sail # → boat name (from any series where the boat appears)."""
    out: dict[str, str] = {}
    for fs in season.series:
        for c in fs.competitors:
            if c.sail_number not in out and c.boat_name:
                out[c.sail_number] = c.boat_name
    return out


def evaluate_profile(
    season: Season,
    profile: NhcProfile,
    min_races: int,
) -> dict[str, Any]:
    """One end-to-end evaluation: returns F (gross) plus per-series detail."""
    cohort = cohort_sails(season, min_races)

    # Series 1 with the candidate profile.
    s1 = season.series[0]
    starting = {c.sail_number: c.nhc_starting_tcf
                for c in s1.competitors
                if c.nhc_starting_tcf is not None}
    res1 = run_series(s1, starting, profile, season.dnf_scoring)

    # Series 2-4 with defaults; carry TCFs forward.
    results = [res1]
    carry = res1.carry_out_tcf
    for fs in season.series[1:]:
        r = run_series(fs, carry, SWNHC2015_DEFAULT, season.dnf_scoring)
        results.append(r)
        carry = r.carry_out_tcf

    per_series_cov: list[float] = []
    for r in results[1:]:  # series 2, 3, 4
        gross = series_gross_points(r, cohort)
        per_series_cov.append(cov(gross.values()))
    f_gross = sum(per_series_cov) / len(per_series_cov) if per_series_cov else 0.0

    return {
        "F": f_gross,
        "per_series_cov": per_series_cov,
        "cohort_size": len(cohort),
        "results": results,
    }


# -------------------------------------------------------------------
# Optimisation
# -------------------------------------------------------------------
# Plausible bounds per docs/design/optimization.md. Tunable from the CLI
# once we see how the objective behaves on real data.
DEFAULT_BOUNDS = [
    (0.0, 0.6),   # alpha_up
    (0.0, 0.6),   # alpha_down
    (0.0, 0.6),   # alpha_up_reduced
    (0.0, 0.6),   # alpha_down_reduced
    (0.5, 3.0),   # sd_over
    (0.5, 3.0),   # sd_under
]


def optimise(season: Season, min_races: int, *,
             seed: int = 42, maxiter: int = 60, popsize: int = 15,
             bounds=None) -> dict[str, Any]:
    """scipy differential evolution over the 6 free parameters."""
    from scipy.optimize import differential_evolution  # lazy import

    bounds = bounds or DEFAULT_BOUNDS

    def objective(x):
        profile = NhcProfile.from_array(x)
        return evaluate_profile(season, profile, min_races)["F"]

    result = differential_evolution(
        objective, bounds=bounds, seed=seed,
        maxiter=maxiter, popsize=popsize, tol=1e-4,
        polish=True, updating="deferred", workers=1,
    )
    optimum = NhcProfile.from_array(result.x)
    eval_at_optimum = evaluate_profile(season, optimum, min_races)
    eval_at_default = evaluate_profile(season, SWNHC2015_DEFAULT, min_races)
    return {
        "optimum": optimum,
        "F_optimum": result.fun,
        "F_default": eval_at_default["F"],
        "per_series_cov_optimum": eval_at_optimum["per_series_cov"],
        "per_series_cov_default": eval_at_default["per_series_cov"],
        "cohort_size": eval_at_optimum["cohort_size"],
        "results_optimum": eval_at_optimum["results"],
        "results_default": eval_at_default["results"],
        "nfev": result.nfev,
    }


def check_shape_conformance(profile: NhcProfile) -> dict[str, bool]:
    return {
        "alphaUp >= alphaDown": profile.alpha_up >= profile.alpha_down,
        "alphaUpReduced <= alphaUp": profile.alpha_up_reduced <= profile.alpha_up,
        "alphaDownReduced <= alphaDown": profile.alpha_down_reduced <= profile.alpha_down,
        "sdOver >= sdUnder": profile.sd_over >= profile.sd_under,
    }


# -------------------------------------------------------------------
# Reporting — markdown + matplotlib PNG sidecars
# -------------------------------------------------------------------
def write_report(season: Season, opt: dict[str, Any], min_races: int,
                 out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    plots = out_dir / "plots"
    plots.mkdir(exist_ok=True)

    optimum: NhcProfile = opt["optimum"]
    conformance = check_shape_conformance(optimum)

    # 1. Recommended profile + summary table
    lines: list[str] = []
    lines.append(f"# blender report — {season.fleet_name}\n")
    lines.append(f"Cohort: boats with ≥{min_races} races in every series — "
                 f"{opt['cohort_size']} boats.\n")
    lines.append(f"DNF scoring (inherited from series 1): {season.dnf_scoring}.\n")
    lines.append(f"Optimiser: scipy differential_evolution, {opt['nfev']} evals.\n")

    lines.append("\n## Recommended series-1 profile\n")
    lines.append("| Parameter | Optimum | SWNHC2015 default |")
    lines.append("|-----------|--------:|------------------:|")
    rows = [
        ("alphaUp",          optimum.alpha_up,          SWNHC2015_DEFAULT.alpha_up),
        ("alphaDown",        optimum.alpha_down,        SWNHC2015_DEFAULT.alpha_down),
        ("alphaUpReduced",   optimum.alpha_up_reduced,  SWNHC2015_DEFAULT.alpha_up_reduced),
        ("alphaDownReduced", optimum.alpha_down_reduced, SWNHC2015_DEFAULT.alpha_down_reduced),
        ("sdOver",           optimum.sd_over,           SWNHC2015_DEFAULT.sd_over),
        ("sdUnder",          optimum.sd_under,          SWNHC2015_DEFAULT.sd_under),
    ]
    for name, opt_v, def_v in rows:
        lines.append(f"| {name} | {opt_v:.4f} | {def_v:.4f} |")

    f_opt = opt["F_optimum"]
    f_def = opt["F_default"]
    improvement = (f_def - f_opt) / f_def * 100 if f_def > 0 else 0.0
    n_assess = len(opt["per_series_cov_optimum"])
    last_idx = n_assess + 1
    lines.append("")
    lines.append("| Metric | Optimum | Default | Δ |")
    lines.append("|--------|--------:|--------:|--:|")
    lines.append(
        f"| F (gross, mean CoV series 2-{last_idx}) | "
        f"{f_opt:.4f} | {f_def:.4f} | {improvement:+.1f}% |"
    )
    for i, (co, cd) in enumerate(zip(opt["per_series_cov_optimum"],
                                     opt["per_series_cov_default"]), start=2):
        lines.append(f"| CoV series {i} (gross) | {co:.4f} | {cd:.4f} | — |")

    lines.append("\n### Shape conformance\n")
    for name, ok in conformance.items():
        mark = "✓" if ok else "✗ outside SWNHC2015 shape"
        lines.append(f"- {name}: {mark}")

    # 2. Reader-friendly: what actually changed in the standings
    cohort_set = cohort_sails(season, min_races)
    names = boat_names_in_season(season)
    res_def = opt["results_default"]
    res_opt = opt["results_optimum"]
    lines.append("\n## What changed in the standings\n")
    lines.append(
        "Rank shifts and distribution changes between the SWNHC2015 defaults "
        "and the optimised series-1 profile, for each assessment series.\n"
    )
    for i in range(1, len(res_opt)):
        series_label = f"Series {i + 1}"
        dist_def = compute_series_distribution(res_def[i], cohort_set)
        dist_opt = compute_series_distribution(res_opt[i], cohort_set)
        shifts = compute_rank_shifts(res_def[i], res_opt[i], cohort_set)
        cohort_n = dist_def.cohort_size

        lines.append(f"\n### {series_label}\n")
        lines.append(
            f"- **{shifts.shifted_2_or_more} of {cohort_n} cohort boats** "
            f"moved by ≥2 places under the optimised warm-up "
            f"({shifts.shifted_4_or_more} by ≥4)."
        )
        lines.append(
            f"- Mean rank shift: {shifts.mean_abs_shift:.1f} places; "
            f"max: {shifts.max_abs_shift}."
        )
        lines.append(
            f"- **Points spread** (1st to last): "
            f"{dist_def.points_range:.0f} → {dist_opt.points_range:.0f}."
        )
        lines.append(
            f"- **Within 5 pts of winner**: "
            f"{dist_def.within_5_of_winner} → {dist_opt.within_5_of_winner} boats."
        )
        lines.append(
            f"- **Bottom-third / top-third points ratio**: "
            f"{dist_def.bottom_top_ratio:.2f} → {dist_opt.bottom_top_ratio:.2f} "
            f"(closer to 1 = flatter distribution)."
        )

        lines.append("\nTop 10 (sorted by default-profile rank):\n")
        lines.append("| Rank (def) | Boat | Pts (def) | Pts (opt) | Rank (opt) | Δ |")
        lines.append("|--:|---|--:|--:|--:|:--:|")
        rows = compute_leaderboard_rows(res_def[i], res_opt[i], cohort_set, names)
        for r in rows:
            if r["delta"] < 0:
                delta_cell = f"↑{-r['delta']}"
            elif r["delta"] > 0:
                delta_cell = f"↓{r['delta']}"
            else:
                delta_cell = "·"
            lines.append(
                f"| {r['base_rank']} | {r['name']} | "
                f"{r['pts_base']:.0f} | {r['pts_cmp']:.0f} | "
                f"{r['cmp_rank']} | {delta_cell} |"
            )

    # 3. Per-boat TCF trajectories
    traj_path = plots / "trajectories.png"
    plot_trajectories(season, opt, traj_path)
    lines.append("\n## Per-boat TCF trajectories\n")
    lines.append("Standard SWNHC2015 (dashed) vs optimised series-1 (solid).\n")
    lines.append(f"![TCF trajectories]({traj_path.relative_to(out_dir)})\n")

    # 3. Landscape view
    landscape_path = plots / "landscape.png"
    plot_landscape(season, opt, min_races, landscape_path)
    lines.append("\n## Parameter landscape (1D slices through the optimum)\n")
    lines.append(f"![Landscape]({landscape_path.relative_to(out_dir)})\n")

    # 4. Bootstrap CI is gated on a CLI flag; if present, lives at opt["bootstrap"].
    if opt.get("bootstrap"):
        lines.append("\n## Bootstrap confidence on the optimum\n")
        for name, (lo, hi) in opt["bootstrap"]["per_param_ci"].items():
            lines.append(f"- {name}: [{lo:.4f}, {hi:.4f}]")
        lines.append("")
        lines.append(f"Shape conformance held in "
                     f"{opt['bootstrap']['shape_conformance_rate']*100:.0f}% "
                     f"of {opt['bootstrap']['n']} resamples.")

    (out_dir / "report.md").write_text("\n".join(lines) + "\n")


def plot_trajectories(season: Season, opt: dict[str, Any],
                      path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    res_opt = opt["results_optimum"]
    res_def = opt["results_default"]

    # Cohort boats only.
    cohort = set()
    for r in res_opt:
        for race_scores in r.race_scores:
            for s in race_scores:
                cohort.add(s.sail_number)

    # Per-boat TCF history across the four series. For each race we use
    # the boat's tcfApplied; carry forward the final TCF of each series.
    def boat_trajectory(results: list[SeriesResult], sail: str) -> list[float]:
        history: list[float] = []
        last = None
        for r in results:
            for race_scores in r.race_scores:
                hit = None
                for s in race_scores:
                    if s.sail_number == sail and s.tcf_applied is not None:
                        hit = s.tcf_applied
                        break
                if hit is not None:
                    history.append(hit)
                    last = hit
                elif last is not None:
                    history.append(last)
        return history

    fig, ax = plt.subplots(figsize=(10, 6))
    # x is race index across the whole season (concatenated)
    for sail in sorted(cohort):
        opt_hist = boat_trajectory(res_opt, sail)
        def_hist = boat_trajectory(res_def, sail)
        if not opt_hist:
            continue
        xs_opt = range(1, len(opt_hist) + 1)
        xs_def = range(1, len(def_hist) + 1)
        line, = ax.plot(xs_opt, opt_hist, linewidth=1.2, alpha=0.85)
        ax.plot(xs_def, def_hist, linewidth=1.0, alpha=0.55,
                linestyle="--", color=line.get_color())
    # Vertical lines at series boundaries
    cumulative = 0
    for r in res_opt[:-1]:
        cumulative += len(r.race_scores)
        ax.axvline(cumulative + 0.5, color="grey", linewidth=0.5, alpha=0.4)
    ax.set_xlabel("Race # (concatenated across series 1-4)")
    ax.set_ylabel("TCF applied")
    ax.set_title(f"{season.fleet_name} — TCF trajectories\n"
                 "solid = optimised series-1 params, dashed = SWNHC2015 defaults")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_landscape(season: Season, opt: dict[str, Any], min_races: int,
                   path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    optimum: NhcProfile = opt["optimum"]
    base = list(optimum.as_tuple())
    names = ["alphaUp", "alphaDown", "alphaUpReduced",
             "alphaDownReduced", "sdOver", "sdUnder"]
    bounds = DEFAULT_BOUNDS

    fig, axes = plt.subplots(2, 3, figsize=(13, 7))
    for i, (ax, name, (lo, hi)) in enumerate(zip(axes.flat, names, bounds)):
        xs = np.linspace(lo, hi, 21)
        ys = []
        for x in xs:
            tweaked = list(base)
            tweaked[i] = float(x)
            profile = NhcProfile.from_array(tweaked)
            ys.append(evaluate_profile(season, profile, min_races)["F"])
        ax.plot(xs, ys, marker=".")
        ax.axvline(base[i], color="red", linewidth=1, alpha=0.7, linestyle="--")
        ax.set_title(name)
        ax.set_xlabel(name)
        ax.set_ylabel("F")
        ax.grid(True, alpha=0.3)
    fig.suptitle(f"{season.fleet_name} — F as each parameter sweeps its range\n"
                 "(others held at the optimum; red dashed = optimum)")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


# -------------------------------------------------------------------
# Bootstrap confidence (resample races within each series, with replacement)
# -------------------------------------------------------------------
def bootstrap_optimum(season: Season, min_races: int, n: int = 100,
                      seed: int = 0) -> dict[str, Any]:
    import random
    rng = random.Random(seed)
    names = ["alphaUp", "alphaDown", "alphaUpReduced",
             "alphaDownReduced", "sdOver", "sdUnder"]
    samples: list[NhcProfile] = []
    shape_ok_count = 0

    for i in range(n):
        resampled_series = []
        for fs in season.series:
            if not fs.races:
                resampled_series.append(fs)
                continue
            chosen = [fs.races[rng.randrange(len(fs.races))] for _ in fs.races]
            # Reuse FleetSeries with substituted races; re-number for clarity.
            for j, r in enumerate(chosen, start=1):
                r.number = j
            resampled_series.append(FleetSeries(
                fleet_name=fs.fleet_name, series_index=fs.series_index,
                competitors=fs.competitors, races=chosen,
            ))
        bs_season = Season(
            fleet_name=season.fleet_name, series=resampled_series,
            dnf_scoring=season.dnf_scoring,
        )
        opt = optimise(bs_season, min_races, seed=rng.randrange(2**31),
                       maxiter=25, popsize=10)
        samples.append(opt["optimum"])
        if all(check_shape_conformance(opt["optimum"]).values()):
            shape_ok_count += 1

    def ci(values: list[float]) -> tuple[float, float]:
        vs = sorted(values)
        lo = vs[max(0, int(0.05 * len(vs)) - 1)]
        hi = vs[min(len(vs) - 1, int(0.95 * len(vs)))]
        return lo, hi

    per_param_ci = {}
    for i, name in enumerate(names):
        vals = [list(s.as_tuple())[i] for s in samples]
        per_param_ci[name] = ci(vals)

    return {
        "n": n,
        "per_param_ci": per_param_ci,
        "shape_conformance_rate": shape_ok_count / max(1, len(samples)),
    }


# -------------------------------------------------------------------
# CLI
# -------------------------------------------------------------------
def cmd_fleets(args: argparse.Namespace) -> int:
    sw = load_sailwave_json(args.series[0])
    for name in list_fleets(sw):
        print(name)
    return 0


def cmd_optimize(args: argparse.Namespace) -> int:
    season = load_season([Path(p) for p in args.series], args.fleet)
    if not all(fs.races for fs in season.series):
        sys.exit(f"fleet {args.fleet!r} has empty race data in at least one series; "
                 f"check the fleet name (use `blender.py fleets <s1.json>`)")

    print(f"Loaded {season.fleet_name}: "
          + " | ".join(f"S{fs.series_index+1}: {len(fs.races)} races, "
                       f"{len(fs.competitors)} comps"
                       for fs in season.series))
    print(f"DNF scoring: {season.dnf_scoring}; cohort threshold N = {args.min_races}")

    opt = optimise(season, args.min_races, seed=args.seed,
                   maxiter=args.maxiter, popsize=args.popsize)
    print(f"F default: {opt['F_default']:.4f}    "
          f"F optimum: {opt['F_optimum']:.4f}    "
          f"({opt['nfev']} evals)")

    if args.bootstrap > 0:
        print(f"Running bootstrap with n={args.bootstrap}...")
        opt["bootstrap"] = bootstrap_optimum(season, args.min_races,
                                             n=args.bootstrap, seed=args.seed)

    out_dir = Path(args.out)
    write_report(season, opt, args.min_races, out_dir)
    print(f"Wrote {out_dir}/report.md")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="blender", description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    opt = sub.add_parser("optimize", help="search series-1 params for a fleet")
    opt.add_argument("--series", nargs="+", required=True, metavar="JSON",
                     help="Sailwave .json files; first is the tuning series, "
                          "remaining (>=1) are assessment series (>=2 files total)")
    opt.add_argument("--fleet", required=True,
                     help="fleet name (compfleet) — use `fleets` to list")
    opt.add_argument("--out", default="out", help="output directory")
    opt.add_argument("--min-races", type=int, default=3, dest="min_races",
                     help="cohort threshold N (default: 3)")
    opt.add_argument("--seed", type=int, default=42)
    opt.add_argument("--maxiter", type=int, default=60)
    opt.add_argument("--popsize", type=int, default=15)
    opt.add_argument("--bootstrap", type=int, default=0,
                     help="bootstrap resamples (0 = skip; default 0)")
    opt.set_defaults(func=cmd_optimize)

    fleets = sub.add_parser("fleets", help="list fleet names in a Sailwave file")
    fleets.add_argument("series", nargs=1, type=Path)
    fleets.set_defaults(func=cmd_fleets)

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
