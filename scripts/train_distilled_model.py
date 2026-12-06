"""Train a small local neural evaluator to imitate the heuristic evaluator."""

from __future__ import annotations

import argparse
import random

import numpy as np

from backgammon.core.game_engine import GameEngine
from backgammon.core.player import Player
from backgammon.intelligence.evaluator import PositionEvaluator
from backgammon.intelligence.model_manager import ModelManager
from backgammon.intelligence.neural_network import NeuralNetwork
from backgammon.intelligence.position_analyzer import PositionAnalyzer


def positive_integer(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("value must be positive")
    return parsed


def collect_positions(samples: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Collect legal positions from seeded random games and heuristic labels."""
    rng = random.Random(seed)
    evaluator = PositionEvaluator()
    feature_rows: list[np.ndarray] = []
    target_rows: list[float] = []
    state = GameEngine.new_game()

    while len(feature_rows) < samples:
        if state.winner is not None:
            state = GameEngine.new_game()
        rolled = GameEngine.roll_dice(state, rng=rng)
        if rolled.dice_roll is None:
            state = rolled
            continue

        for player in (rolled.player_on_roll, rolled.player_on_roll.opponent):
            if len(feature_rows) >= samples:
                break
            feature_rows.append(PositionAnalyzer.encode(rolled.board, player))
            target_rows.append(evaluator.evaluate(rolled.board, player))

        selected_turn = rng.choice(rolled.turn_options)
        state = rolled
        for move in selected_turn:
            state = GameEngine.apply_move(state, move)
            if state.winner is not None:
                break

    return np.stack(feature_rows), np.asarray(target_rows, dtype=np.float32)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=positive_integer, default=2048)
    parser.add_argument("--epochs", type=positive_integer, default=80)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--output", default=str(ModelManager.model_directory() / ModelManager.DEFAULT_MODEL))
    args = parser.parse_args()

    features, targets = collect_positions(args.samples, args.seed)
    split = max(1, int(len(targets) * 0.8))
    model = NeuralNetwork(seed=args.seed)
    initial_loss, final_loss = model.fit(
        features[:split],
        targets[:split],
        epochs=args.epochs,
        seed=args.seed,
    )
    validation_predictions = np.asarray(model.predict(features[split:]), dtype=np.float32)
    validation_loss = float(np.mean((validation_predictions - targets[split:]) ** 2)) if split < len(targets) else 0.0
    model.metadata.update({
        "name": "Heuristic-distilled backgammon evaluator",
        "teacher": "PositionEvaluator v1",
        "seed": args.seed,
        "total_samples": len(targets),
        "validation_mse": validation_loss,
    })
    model.save(args.output)
    print(f"Saved: {args.output}")
    print(f"Samples: {len(targets)} (train={split}, validation={len(targets) - split})")
    print(f"Train MSE: {initial_loss:.4f} -> {final_loss:.4f}")
    print(f"Validation MSE: {validation_loss:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
