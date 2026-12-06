"""Collect offline self-play data, train a challenger, and gate promotion."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from backgammon.intelligence.model_manager import ModelManager
from backgammon.intelligence.neural_network import NeuralNetwork
from backgammon.intelligence.training import ExperienceBuffer, SelfPlayTrainer


def positive_integer(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("value must be positive")
    return parsed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--games", type=positive_integer, default=10)
    parser.add_argument("--epochs", type=positive_integer, default=30)
    parser.add_argument("--evaluation-games", type=positive_integer, default=20)
    parser.add_argument("--promotion-score", type=float, default=0.6)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--buffer", default="models/checkpoints/self_play_experiences.npz")
    parser.add_argument("--history", default="models/checkpoints/self_play_history.jsonl")
    parser.add_argument("--candidate", default="models/checkpoints/candidate_self_play.npz")
    parser.add_argument("--champion", default="models/checkpoints/champion_self_play.npz")
    args = parser.parse_args()
    if not 0.5 < args.promotion_score <= 1.0:
        parser.error("--promotion-score must be greater than 0.5 and at most 1.0")

    trainer = SelfPlayTrainer()
    buffer = ExperienceBuffer(args.buffer)
    champion_path = Path(args.champion)
    champion = NeuralNetwork.load(champion_path) if champion_path.is_file() else ModelManager.load()
    new_x, new_y, games = trainer.collect_games(args.games, seed=args.seed, network=champion)
    total = buffer.append(new_x, new_y)
    trainer.write_history(args.history, games)
    features, outcomes = buffer.load()
    training = trainer.train(
        features, outcomes, output=args.candidate, seed=args.seed, epochs=args.epochs,
        initial_model=NeuralNetwork.load(champion_path) if champion_path.is_file() else ModelManager.load(),
    )
    candidate = NeuralNetwork.load(args.candidate)
    evaluation = trainer.evaluate(candidate, champion, games=args.evaluation_games, seed=args.seed + 1)
    promoted = evaluation.games >= 10 and evaluation.candidate_score >= args.promotion_score
    if promoted:
        champion_path.parent.mkdir(parents=True, exist_ok=True)
        candidate.save(champion_path)
    report = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "seed": args.seed,
        "games_collected": len(games),
        "buffer_samples": total,
        "training": {
            "samples": training.samples,
            "train_samples": training.train_samples,
            "validation_samples": training.validation_samples,
            "initial_mse": training.initial_loss,
            "final_mse": training.final_loss,
            "validation_mse": training.validation_loss,
        },
        "evaluation": {
            "games": evaluation.games,
            "candidate_wins": evaluation.candidate_wins,
            "champion_wins": evaluation.champion_wins,
            "candidate_score": evaluation.candidate_score,
            "promotion_score_required": args.promotion_score,
            "minimum_promotion_games": 10,
            "promoted": promoted,
        },
    }
    trainer.write_history(args.history, [report])
    print(json.dumps(report, indent=2))
    print(f"Candidate checkpoint: {args.candidate}")
    print(f"Champion checkpoint: {champion_path if promoted else 'unchanged'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
