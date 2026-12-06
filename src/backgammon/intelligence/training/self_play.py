"""Outcome-based self-play training with local, resumable checkpoints."""

from __future__ import annotations

import json
import os
import random
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from backgammon.agents.heuristic_agent import HeuristicAgent
from backgammon.agents.neural_agent import NeuralAgent
from backgammon.core.game_engine import GameEngine
from backgammon.core.game_state import GameState
from backgammon.core.player import Player
from backgammon.errors import BackgammonError
from backgammon.intelligence.model_manager import ModelManager
from backgammon.intelligence.neural_network import NeuralNetwork
from backgammon.intelligence.position_analyzer import PositionAnalyzer


@dataclass(frozen=True, slots=True)
class EvaluationReport:
    """Head-to-head challenger result from the champion's perspective."""

    games: int
    candidate_wins: int
    champion_wins: int
    draws: int

    @property
    def candidate_score(self) -> float:
        """Match points per game; a draw counts as half a win."""
        return (self.candidate_wins + self.draws * 0.5) / self.games


@dataclass(frozen=True, slots=True)
class TrainingReport:
    """Summary of a training batch and its validation split."""

    samples: int
    train_samples: int
    validation_samples: int
    initial_loss: float
    final_loss: float
    validation_loss: float
    checkpoint: Path


class ExperienceBuffer:
    """Persist player-relative positions and terminal outcome targets locally."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load(self) -> tuple[np.ndarray, np.ndarray]:
        """Load validated experiences; missing files mean an empty replay buffer."""
        if not self.path.exists():
            return self._empty()
        try:
            with np.load(self.path, allow_pickle=False) as archive:
                features = np.asarray(archive["features"], dtype=np.float32)
                outcomes = np.asarray(archive["outcomes"], dtype=np.float32).reshape(-1)
                if features.ndim != 2 or features.shape[1] != PositionAnalyzer.INPUT_SIZE:
                    raise ValueError("experience feature shape is incompatible")
                if features.shape[0] != outcomes.size or not np.isfinite(features).all() or not np.isfinite(outcomes).all():
                    raise ValueError("experience data is malformed")
                if not np.isin(outcomes, (-1.0, 0.0, 1.0)).all():
                    raise ValueError("experience outcomes must be -1, 0, or 1")
                return features.copy(), outcomes.copy()
        except (OSError, KeyError, ValueError) as exc:
            raise BackgammonError(f"Could not load experience buffer '{self.path}': {exc}") from exc

    def append(self, features: np.ndarray, outcomes: np.ndarray) -> int:
        """Append game experiences atomically and return the resulting sample count."""
        new_x = np.asarray(features, dtype=np.float32)
        new_y = np.asarray(outcomes, dtype=np.float32).reshape(-1)
        if new_x.ndim != 2 or new_x.shape[1] != PositionAnalyzer.INPUT_SIZE or new_x.shape[0] != new_y.size:
            raise ValueError("experiences must be aligned (N, feature_size) and (N,) arrays")
        if not np.isfinite(new_x).all() or not np.isin(new_y, (-1.0, 0.0, 1.0)).all():
            raise ValueError("experiences must contain finite features and -1/0/1 outcomes")
        old_x, old_y = self.load()
        all_x = np.concatenate((old_x, new_x), axis=0)
        all_y = np.concatenate((old_y, new_y), axis=0)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary: str | None = None
        try:
            with tempfile.NamedTemporaryFile("wb", dir=self.path.parent, suffix=".tmp", delete=False) as stream:
                temporary = stream.name
                np.savez_compressed(stream, features=all_x, outcomes=all_y)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, self.path)
        except OSError as exc:
            raise BackgammonError(f"Could not save experience buffer '{self.path}': {exc}") from exc
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)
        return int(all_y.size)

    @staticmethod
    def _empty() -> tuple[np.ndarray, np.ndarray]:
        return (
            np.empty((0, PositionAnalyzer.INPUT_SIZE), dtype=np.float32),
            np.empty((0,), dtype=np.float32),
        )


class SelfPlayTrainer:
    """Run local games, train on terminal outcomes, and evaluate candidates."""

    def __init__(self, *, max_turns: int = 2000, target_scale: float = 50.0) -> None:
        if max_turns < 1:
            raise ValueError("max_turns must be positive")
        self.max_turns = max_turns
        self.target_scale = target_scale

    def collect_games(
        self,
        games: int,
        *,
        seed: int,
        network: NeuralNetwork | None = None,
        heuristic_opponent: bool = False,
    ) -> tuple[np.ndarray, np.ndarray, list[dict[str, object]]]:
        """Collect all decision positions labeled by their eventual game result."""
        if games < 1:
            raise ValueError("games must be positive")
        rng = random.Random(seed)
        all_features: list[np.ndarray] = []
        all_outcomes: list[float] = []
        results: list[dict[str, object]] = []
        for game_index in range(games):
            shared_network = network or ModelManager.load()
            neural = NeuralAgent(network=shared_network, rng=random.Random(rng.randrange(2**32)))
            white = neural
            black = (
                HeuristicAgent(difficulty=3, rng=random.Random(rng.randrange(2**32)))
                if heuristic_opponent
                else NeuralAgent(network=shared_network, rng=random.Random(rng.randrange(2**32)))
            )
            state = GameEngine.new_game(first_player=Player.WHITE if game_index % 2 == 0 else Player.BLACK)
            game_features: list[tuple[np.ndarray, Player]] = []
            for _ in range(self.max_turns):
                if state.winner is not None:
                    break
                state = GameEngine.roll_dice(state, rng=rng)
                if state.dice_roll is None:
                    continue
                active = white if state.player_on_roll is Player.WHITE else black
                game_features.append((PositionAnalyzer.encode(state.board, state.player_on_roll), state.player_on_roll))
                decision = active.choose_turn(state)
                for move in decision.moves:
                    state = GameEngine.apply_move(state, move)
                    if state.winner is not None:
                        break
            if state.winner is None:
                raise BackgammonError(f"Self-play game {game_index + 1} exceeded {self.max_turns} turns")
            all_features.extend(features for features, _ in game_features)
            all_outcomes.extend(1.0 if player is state.winner else -1.0 for _, player in game_features)
            results.append({
                "game": game_index + 1,
                "winner": state.winner.name.lower(),
                "turns": len(game_features),
                "seed": seed,
            })
        return (
            np.stack(all_features).astype(np.float32),
            np.asarray(all_outcomes, dtype=np.float32),
            results,
        )

    def train(
        self,
        features: np.ndarray,
        outcomes: np.ndarray,
        *,
        output: str | Path,
        seed: int,
        epochs: int = 30,
        batch_size: int = 128,
        learning_rate: float = 0.001,
        initial_model: NeuralNetwork | None = None,
    ) -> TrainingReport:
        """Train and save a candidate checkpoint, keeping a deterministic holdout."""
        x = np.asarray(features, dtype=np.float32)
        y = np.asarray(outcomes, dtype=np.float32).reshape(-1)
        if x.ndim != 2 or x.shape[1] != PositionAnalyzer.INPUT_SIZE or x.shape[0] != y.size or x.shape[0] < 2:
            raise ValueError("training needs at least two aligned position/outcome samples")
        if not np.isfinite(x).all() or not np.isin(y, (-1.0, 0.0, 1.0)).all():
            raise ValueError("training data contains invalid values")
        rng = np.random.default_rng(seed)
        order = rng.permutation(len(y))
        split = min(max(1, int(len(y) * 0.8)), len(y) - 1)
        train_indices, validation_indices = order[:split], order[split:]
        network = initial_model or NeuralNetwork(seed=seed, target_scale=self.target_scale)
        targets = y * network.target_scale
        initial_loss, final_loss = network.fit(
            x[train_indices], targets[train_indices], epochs=epochs, batch_size=batch_size,
            learning_rate=learning_rate, seed=seed,
        )
        predictions = np.asarray(network.predict(x[validation_indices]), dtype=np.float32)
        validation_loss = float(np.mean((predictions - targets[validation_indices]) ** 2))
        destination = Path(output)
        network.metadata.update({
            "training_method": "terminal_outcome_self_play",
            "training_samples": int(len(train_indices)),
            "validation_samples": int(len(validation_indices)),
            "seed": int(seed),
            "validation_mse": validation_loss,
        })
        network.save(destination)
        return TrainingReport(len(y), len(train_indices), len(validation_indices), initial_loss, final_loss, validation_loss, destination)

    def evaluate(
        self,
        candidate: NeuralNetwork,
        champion: NeuralNetwork,
        *,
        games: int,
        seed: int,
    ) -> EvaluationReport:
        """Play paired-color games and compare the candidate with the champion."""
        if games < 1:
            raise ValueError("games must be positive")
        rng = random.Random(seed)
        candidate_wins = champion_wins = draws = 0
        for index in range(games):
            candidate_agent = NeuralAgent(network=candidate, rng=random.Random(rng.randrange(2**32)))
            champion_agent = NeuralAgent(network=champion, rng=random.Random(rng.randrange(2**32)))
            white, black = (candidate_agent, champion_agent) if index % 2 == 0 else (champion_agent, candidate_agent)
            state = GameEngine.new_game()
            for _ in range(self.max_turns):
                if state.winner is not None:
                    break
                state = GameEngine.roll_dice(state, rng=rng)
                if state.dice_roll is None:
                    continue
                agent = white if state.player_on_roll is Player.WHITE else black
                decision = agent.choose_turn(state)
                for move in decision.moves:
                    state = GameEngine.apply_move(state, move)
                    if state.winner is not None:
                        break
            if state.winner is None:
                raise BackgammonError(f"Evaluation game {index + 1} exceeded {self.max_turns} turns")
            candidate_won = (state.winner is Player.WHITE) == (index % 2 == 0)
            if candidate_won:
                candidate_wins += 1
            else:
                champion_wins += 1
        return EvaluationReport(games, candidate_wins, champion_wins, draws)

    @staticmethod
    def write_history(path: str | Path, records: list[dict[str, object]]) -> None:
        """Append one JSON record per completed game for later analysis."""
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("a", encoding="utf-8") as stream:
            for record in records:
                stream.write(json.dumps(record, sort_keys=True) + "\n")

