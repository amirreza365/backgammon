import numpy as np
import pytest

from backgammon.errors import BackgammonError
from backgammon.intelligence.neural_network import NeuralNetwork
from backgammon.intelligence.position_analyzer import PositionAnalyzer
from backgammon.intelligence.training import ExperienceBuffer, SelfPlayTrainer


def test_experience_buffer_appends_and_validates_local_round_trip(tmp_path) -> None:
    buffer = ExperienceBuffer(tmp_path / "replay.npz")
    x = np.zeros((3, PositionAnalyzer.INPUT_SIZE), dtype=np.float32)

    assert buffer.append(x[:2], np.asarray([1, -1], dtype=np.float32)) == 2
    assert buffer.append(x[2:], np.asarray([0], dtype=np.float32)) == 3
    loaded_x, loaded_y = buffer.load()
    assert loaded_x.shape == (3, PositionAnalyzer.INPUT_SIZE)
    assert loaded_y.tolist() == [1, -1, 0]

    with pytest.raises(ValueError, match="outcomes"):
        buffer.append(x[:1], np.asarray([2], dtype=np.float32))


def test_buffer_rejects_corrupt_archive(tmp_path) -> None:
    path = tmp_path / "corrupt.npz"
    path.write_text("invalid archive", encoding="utf-8")

    with pytest.raises(BackgammonError, match="Could not load experience"):
        ExperienceBuffer(path).load()


def test_self_play_collects_terminal_labeled_positions(tmp_path) -> None:
    trainer = SelfPlayTrainer(max_turns=500)
    features, outcomes, results = trainer.collect_games(
        1, seed=17, network=NeuralNetwork(seed=8),
    )

    assert features.ndim == 2 and features.shape[1] == PositionAnalyzer.INPUT_SIZE
    assert features.shape[0] == outcomes.size > 0
    assert set(np.unique(outcomes)).issubset({-1.0, 1.0})
    assert results[0]["winner"] in {"white", "black"}
    assert results[0]["turns"] == features.shape[0]


def test_training_saves_candidate_with_holdout_metadata(tmp_path) -> None:
    rng = np.random.default_rng(23)
    features = rng.random((20, PositionAnalyzer.INPUT_SIZE), dtype=np.float32)
    outcomes = np.where(features[:, 0] > 0.5, 1.0, -1.0).astype(np.float32)
    destination = tmp_path / "candidate.npz"

    report = SelfPlayTrainer().train(
        features, outcomes, output=destination, seed=23, epochs=2,
    )
    candidate = NeuralNetwork.load(destination)

    assert report.samples == 20
    assert report.train_samples + report.validation_samples == 20
    assert candidate.metadata["training_method"] == "terminal_outcome_self_play"
    assert candidate.metadata["validation_samples"] == report.validation_samples


def test_evaluation_rejects_empty_match_without_running_games() -> None:
    network = NeuralNetwork(seed=31)

    with pytest.raises(ValueError, match="games must be positive"):
        SelfPlayTrainer().evaluate(network, network, games=0, seed=31)
