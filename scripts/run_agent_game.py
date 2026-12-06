"""Run and display a local offline game between two baseline agents."""

from __future__ import annotations

import argparse

from backgammon.agents.agent_manager import AgentManager, AgentType
from backgammon.core.player import Player


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--white", choices=[agent.value for agent in AgentType], default="heuristic")
    parser.add_argument("--black", choices=[agent.value for agent in AgentType], default="random")
    parser.add_argument("--white-difficulty", type=int, choices=range(1, 6), default=3)
    parser.add_argument("--black-difficulty", type=int, choices=range(1, 6), default=3)
    parser.add_argument("--seed", type=int, default=None, help="Seed the dice and both agents.")
    parser.add_argument("--max-turns", type=int, default=2000)
    parser.add_argument("--quiet", action="store_true", help="Suppress per-turn decisions.")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    white = AgentManager.create_agent(args.white, args.white_difficulty, seed=args.seed)
    black_seed = None if args.seed is None else args.seed + 1
    black = AgentManager.create_agent(args.black, args.black_difficulty, seed=black_seed)
    result = AgentManager.play_game(
        white,
        black,
        seed=args.seed,
        max_turns=args.max_turns,
    )

    if not args.quiet:
        for index, decision in enumerate(result.decisions, start=1):
            moves = "; ".join(str(move) for move in decision.moves)
            score = "n/a" if decision.evaluation_score is None else f"{decision.evaluation_score:.2f}"
            print(
                f"Turn {index}: {decision.player.name} | {moves} | score={score} | "
                f"candidates={decision.candidates_evaluated} | {decision.elapsed_ms:.2f} ms"
            )

    winner_name = "White" if result.winner is Player.WHITE else "Black"
    print(
        f"Winner: {winner_name}; points: {result.final_state.points_awarded}; "
        f"turns: {result.turns_played}; decisions: {len(result.decisions)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
