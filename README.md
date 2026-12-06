# Backgammon

An offline, agent-based backgammon game for Windows, built with Python.

## Environment

Phase 0 was prepared with Python 3.15 and a project-local virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install -e .
```

## Run

```powershell
python main.py
# or: python -m backgammon
```

The desktop window starts directly with `main.py`; `python scripts/run_game.py` is an equivalent launcher.

For a self-contained Windows build, see [RELEASE.md](RELEASE.md). The checked-in PyInstaller spec bundles the offline model and emits an onedir distribution under `dist\Backgammon\`.

The project currently provides application configuration, structured console and rotating file logs, a GUI-independent rules engine, game/match/session controllers, versioned JSON save/load, and offline Random, Heuristic, and Neural agents. The Pygame client supports Human vs Human, Human vs Agent, and Agent vs Agent with per-seat agent selection, levels, pause/resume, restart, and decision analysis.

The main menu supports English and Persian, remembers language and agent animation speed locally, and offers slow/normal/fast agent move playback. Persian text uses the bundled Noto Arabic-script font with pygame-ce HarfBuzz RTL shaping. Checker moves can be dragged with the mouse; a lifted checker follows the cursor from the top of its stack. The board uses a Persian-inspired walnut, turquoise, and geometric inlay theme while retaining the existing checker designs.

Set `BACKGAMMON_LOG_LEVEL` to `DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL` to change the log level. Set `BACKGAMMON_LOG_FILE` to change the log file path.

## Agent vs. agent

Run a headless game between a random agent and a level 4 heuristic agent:

```powershell
python scripts/run_agent_game.py --white random --black heuristic --black-difficulty 4 --seed 42
```

Use the bundled offline neural checkpoint:

```powershell
python scripts/run_agent_game.py --white neural --black heuristic --seed 42
python scripts/benchmark_agents.py --repeats 5
```

Use `--quiet` to print only the final result. Agent levels range from 1 to 5; the heuristic agent compares legal turns with increasing decision consistency at higher levels.

The bundled neural checkpoint is a small local NumPy model distilled from the project's heuristic evaluator. This provides offline inference and a baseline for outcome-based self-play training. To recreate the distilled baseline, run `python scripts/train_distilled_model.py`.

## Self-play training

Train an offline challenger from complete neural self-play games, resume from the local experience buffer, and promote it only if it scores above 50% against the current champion:

```powershell
python scripts/train_self_play.py --games 10 --epochs 30 --evaluation-games 20 --seed 2026
```

The buffer, game/training history, candidate, and champion are stored under `models/checkpoints/`. The bundled pretrained model remains unchanged. Use the same paths on later runs to resume; add `--help` to see path and workload options. Game experience targets are terminal win/loss outcomes, and training keeps a deterministic validation split. Promotion requires at least 10 evaluation games and a candidate score of 60% (configurable with `--promotion-score`) in candidate-versus-champion games with alternating colors.

## Test

```powershell
python -m pytest
```

Run a repeatable multi-game stability check or compare scalar and batched local evaluation latency:

```powershell
python scripts/stress_test_agents.py --games 25 --seed 2026
python scripts/benchmark_agents.py --repeats 5
```
