"""Measure local heuristic and neural move-selection latency."""

from __future__ import annotations

import argparse
import random
import statistics
from time import perf_counter

from backgammon.agents.heuristic_agent import HeuristicAgent
from backgammon.agents.neural_agent import NeuralAgent
from backgammon.core.dice import DiceRoll
from backgammon.core.game_engine import GameEngine
from backgammon.intelligence.decision_engine import DecisionEngine


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")

    heuristic = HeuristicAgent(difficulty=5, rng=random.Random(1))
    neural = NeuralAgent(rng=random.Random(1))
    positions = [
        GameEngine.roll_dice(GameEngine.new_game(), DiceRoll(first, second))
        for first in range(1, 7)
        for second in range(1, 7)
    ]
    timings: dict[str, list[float]] = {"heuristic": [], "neural_batch": [], "neural_scalar": []}
    candidates = 0
    for agent in (heuristic, neural):
        agent.choose_turn(positions[0])
    DecisionEngine.compare_turns(positions[0], neural._score_position)
    for _ in range(args.repeats):
        for state in positions:
            candidates += len(state.turn_options)
            timings["heuristic"].append(heuristic.choose_turn(state).elapsed_ms)
            timings["neural_batch"].append(neural.choose_turn(state).elapsed_ms)
            started = perf_counter()
            DecisionEngine.compare_turns(state, neural._score_position)
            timings["neural_scalar"].append((perf_counter() - started) * 1000)

    print(f"Positions evaluated: {len(positions) * args.repeats}")
    print(f"Mean legal turn candidates: {candidates / (len(positions) * args.repeats):.1f}")
    for name, samples in timings.items():
        ordered = sorted(samples)
        p95 = ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))]
        print(
            f"{name}: mean={statistics.fmean(samples):.3f} ms, "
            f"median={statistics.median(samples):.3f} ms, p95={p95:.3f} ms"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
