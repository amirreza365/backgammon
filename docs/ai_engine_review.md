# Phase 5: Offline analysis engine review

Review date: 2026-12-05. Target runtime: CPython 3.15 on Windows 10/11.

## BGSage / Open Sage

- The project is a Python/C++ neural backgammon engine with direct Python and C++ interfaces, multi-ply search, rollouts, analytics, and bundled weights.
- Its license is MPL-2.0, including model weights. The maintainer describes using and bundling it in commercial applications as permitted; changes to files from the project must be published under MPL when distributed.
- Release 2.2.20261202 declares `Requires-Python >=3.10`, but its classifiers list Python 3.10 through 3.14. The published Windows wheel is CPython 3.14 (`cp314-cp314-win_amd64`); the release build matrix ends at `cp314`.
- A binary-only `pip download` check with this project's CPython 3.15 environment found no compatible distribution. Building its C++ extension from source on 3.15 is not an officially tested target.
- Decision: do not add it as a required dependency while the project targets Python 3.15. Revisit if a CPython 3.15 wheel/build is published or the project chooses Python 3.14.

## GNU Backgammon

- GNU Backgammon is a mature neural-network backgammon application with analysis, rollouts, match play, and a CLI. The official manual documents Python scripting through its own Python shell and `--python=FILE` application option.
- The project is GPL-licensed. Calling its installed CLI as a separate process is technically possible, but requires a separately installed binary, process protocol, and GPL distribution review. It is not a normal importable CPython package for this application's host interpreter.
- `gnubg` / `gnubg-cli` are not installed in the current environment.
- Decision: keep it as an external reference and do not require or bundle it in the offline app.

## Selected implementation

Use the existing rules engine, a project-owned position evaluator, a NumPy MLP, and versioned local `.npz` weights. NumPy is already installed and works on CPython 3.15. No runtime model download or external executable is needed.

The initial checkpoint is distilled from the project's own heuristic evaluator on positions generated from seeded random legal games. It proves the end-to-end offline model path; it is not claimed to outperform its teacher. Phase 8 self-play and later model evaluation are still needed to improve playing strength.

## Initial model and speed measurement

- The bundled local `heuristic_distilled_v1.npz` was trained locally from 2,048 player-view samples (1,638 train, 410 validation), for 80 epochs. Training MSE fell from 1,188.85 to 317.48; validation MSE was 447.57.
- On CPython 3.15.2 / NumPy 2.5.5, `scripts/benchmark_agents.py --repeats 20` evaluated all 36 starting dice rolls 20 times (720 decisions, mean 71.5 legal turn candidates). Heuristic: 9.415 ms mean, 1.749 ms median, 90.265 ms p95. Neural: 11.028 ms mean, 2.376 ms median, 102.345 ms p95.
- Doubles create much larger turn candidate sets and dominate the tail latency. These figures are a baseline, not a performance target; Phase 9 can batch network evaluation and reduce allocation overhead.
