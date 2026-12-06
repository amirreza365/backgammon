import numpy as np
import pytest
import sys

from backgammon.agents.neural_agent import NeuralAgent
from backgammon.core.board import Board
from backgammon.core.dice import DiceRoll
from backgammon.core.game_engine import GameEngine
from backgammon.core.player import Player
from backgammon.errors import BackgammonError
from backgammon.intelligence.decision_engine import DecisionEngine
from backgammon.intelligence.evaluator import PositionEvaluator
from backgammon.intelligence.neural_network import NeuralNetwork
from backgammon.intelligence.model_manager import ModelManager
from backgammon.intelligence.position_analyzer import PositionAnalyzer
from tests.board_helpers import position


def test_analyzer_encodes_fixed_length_normalized_features() -> None:
    features = PositionAnalyzer.encode(Board.standard(), Player.WHITE)

    assert features.shape == (PositionAnalyzer.INPUT_SIZE,)
    assert features.dtype == np.float32
    assert np.isfinite(features).all()
    assert np.all((features >= 0) & (features <= 1))


def test_standard_position_has_equivalent_player_relative_encoding() -> None:
    board = Board.standard()

    assert np.array_equal(
        PositionAnalyzer.encode(board, Player.WHITE),
        PositionAnalyzer.encode(board, Player.BLACK),
    )


def test_position_evaluator_is_zero_sum_and_exposes_components() -> None:
    evaluator = PositionEvaluator()
    board = Board.standard()
    white = evaluator.breakdown(board, Player.WHITE)
    black = evaluator.evaluate(board, Player.BLACK)

    assert white.total == 0
    assert white.total == -black
    assert white.pip_progress + white.borne_off + white.bar_pressure + white.made_points + white.blot_safety == white.total


def test_decision_engine_ranks_every_legal_turn_and_prioritizes_a_win() -> None:
    board = position(white={0: 1}, white_off=14, black_bar=15)
    state = GameEngine.roll_dice(GameEngine.new_game(board=board), DiceRoll(1, 2))

    results = DecisionEngine.compare_turns(state, PositionEvaluator().evaluate)

    assert len(results) == len(state.turn_options)
    assert results[0].score == 10_000
    assert results[0].resulting_state.winner is Player.WHITE


def test_batched_turn_scoring_matches_individual_scoring() -> None:
    state = GameEngine.roll_dice(GameEngine.new_game(), DiceRoll(2, 5))
    scorer = PositionEvaluator().evaluate
    individual = DecisionEngine.compare_turns(state, scorer)
    batched = DecisionEngine.compare_turns(
        state,
        scorer,
        batch_scorer=lambda boards, player: tuple(scorer(board, player) for board in boards),
    )

    assert [(item.moves, item.score) for item in batched] == [
        (item.moves, item.score) for item in individual
    ]


def test_batched_turn_scoring_rejects_wrong_number_of_scores() -> None:
    state = GameEngine.roll_dice(GameEngine.new_game(), DiceRoll(2, 5))

    with pytest.raises(ValueError, match="one score per board"):
        DecisionEngine.compare_turns(state, lambda _board, _player: 0.0, batch_scorer=lambda _boards, _player: ())


def test_neural_network_learns_and_round_trips(tmp_path) -> None:
    rng = np.random.default_rng(52)
    features = rng.random((96, PositionAnalyzer.INPUT_SIZE), dtype=np.float32)
    targets = (features[:, 0] * 8 - features[:, 1] * 3 + features[:, 2] * 2).astype(np.float32)
    network = NeuralNetwork(seed=52)
    initial_loss, final_loss = network.fit(
        features, targets, epochs=80, batch_size=32, learning_rate=0.003, seed=52
    )
    model_path = tmp_path / "model.npz"
    network.save(model_path)
    loaded = NeuralNetwork.load(model_path)

    assert final_loss < initial_loss
    assert np.allclose(network.predict(features), loaded.predict(features))


def test_neural_network_rejects_incompatible_feature_shape() -> None:
    with pytest.raises(ValueError, match="shape"):
        NeuralNetwork().predict(np.zeros(10, dtype=np.float32))


def test_neural_agent_uses_local_network_and_returns_legal_turn() -> None:
    network = NeuralNetwork(seed=10)
    agent = NeuralAgent(network=network)
    state = GameEngine.roll_dice(GameEngine.new_game(), DiceRoll(2, 5))

    decision = agent.choose_turn(state)

    assert decision.moves in state.turn_options
    assert decision.evaluation_score is not None
    assert decision.candidates_evaluated == len(state.turn_options)
    assert decision.win_probability is None


def test_bundled_local_checkpoint_loads_without_network_access() -> None:
    network = ModelManager.load()

    assert network.metadata["teacher"] == "PositionEvaluator v1"
    assert network.metadata["training_samples"] == 1638


def test_frozen_model_path_resolves_from_pyinstaller_bundle(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)

    assert ModelManager.model_directory() == tmp_path / "models" / "pretrained"
