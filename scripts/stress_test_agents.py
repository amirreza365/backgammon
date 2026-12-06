"""Run repeatable offline agent games to check sustained game stability."""

from __future__ import annotations

import argparse
import random
import statistics
from time import perf_counter

from backgammon.agents.agent_manager import AgentManager, AgentType
from backgammon.core.player import Player


def positive_integer(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("value must be positive")
    return parsed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games", type=positive_integer, default=25)
    parser.add_argument("--max-turns", type=positive_integer, default=2000)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    turns: list[int] = []
    wins = {Player.WHITE: 0, Player.BLACK: 0}
    started = perf_counter()
    for _ in range(args.games):
        white_seed, black_seed, game_seed = (rng.randrange(2**32) for _ in range(3))
        result = AgentManager.play_game(
            AgentManager.create_agent(AgentType.RANDOM, seed=white_seed),
            AgentManager.create_agent(AgentType.HEURISTIC, difficulty=4, seed=black_seed),
            seed=game_seed,
            max_turns=args.max_turns,
        )
        turns.append(result.turns_played)
        wins[result.winner] += 1
    elapsed = perf_counter() - started
    ordered = sorted(turns)
    p95 = ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))]
    print(f"Games completed: {len(turns)} in {elapsed:.2f}s (seed={args.seed})")
    print(f"Turns: mean={statistics.fmean(turns):.1f}, p95={p95}, max={max(turns)}")
    print(f"Wins: white={wins[Player.WHITE]}, black={wins[Player.BLACK]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
