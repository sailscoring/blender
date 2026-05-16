# CLAUDE.md

Guidance for Claude Code (claude.ai/code) when working in this repository.

## Orientation

**blender** is a research tool for tuning NHC1 progressive-handicap blending parameters per fleet. See [`README.md`](README.md) for the thesis and the planned shape of the tool.

**Status:** design phase, no code yet. Implementation choices (language, search method, library stack) are deliberately open until the design is settled.

The design lives under `docs/design/`:

- [`problem-statement.md`](docs/design/problem-statement.md) — thesis, fairness intuition, scope, open questions
- [`objective.md`](docs/design/objective.md) — the scalar the optimiser minimises
- [`evaluation-pipeline.md`](docs/design/evaluation-pipeline.md) — how a single parameter set is evaluated end-to-end
- [`optimization.md`](docs/design/optimization.md) — search space, constraint policy, per-fleet deliverables
- [`nhc1-algorithm.md`](docs/design/nhc1-algorithm.md) — SWNHC2015 algorithm reference, verified against [`tests/fixtures/05-puppeteer-hph-sailwave-verified.yaml`](tests/fixtures/05-puppeteer-hph-sailwave-verified.yaml)

## Licensing

MIT — see [`LICENSE`](LICENSE). To keep MIT redistribution friction-free, prefer permissive dependencies (MIT, Apache 2.0, BSD); avoid copyleft (GPL/AGPL). blender's licence is independent of the upstream Sail Scoring project, which remains all-rights-reserved pending its own decision.

## Tone

Credible and serious (scorers are exacting) but a little wry humour welcome in structure — see the repo name. Match Sail Scoring's tone.

## Contact

User-facing contact: **mark@hyc.ie**.
