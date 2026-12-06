import pytest

from backgammon.agents.agent_manager import AgentManager, AgentType
from backgammon.agents.heuristic_agent import HeuristicAgent
from backgammon.agents.neural_agent import NeuralAgent
from backgammon.agents.random_agent import RandomAgent
from backgammon.core.dice import DiceRoll
from backgammon.core.game_engine import GameEngine
from backgammon.core.move import OFF
from backgammon.core.player import Player
from backgammon.errors import BackgammonError
from tests.board_helpers import position


def test_random_agent_returns_one_of_the_complete_legal_turns() -> None:
    state = GameEngine.roll_dice(GameEngine.new_game(), DiceRoll(2, 5))

    decision = RandomAgent().choose_turn(state)

    assert decision.moves in state.turn_options
    assert decision.player is state.player_on_roll
    assert decision.evaluation_score is None
    assert decision.win_probability is None
    assert decision.candidates_evaluated == len(state.turn_options)


def test_heuristic_agent_evaluates_every_legal_turn() -> None:
    state = GameEngine.roll_dice(GameEngine.new_game(), DiceRoll(2, 5))

    decision = HeuristicAgent(difficulty=5).choose_turn(state)

    assert decision.moves in state.turn_options
    assert decision.evaluation_score is not None
    assert decision.candidates_evaluated == len(state.turn_options)
    assert "Compared" in decision.explanation
    assert decision.win_probability is None


def test_heuristic_agent_prefers_a_forced_immediate_win() -> None:
    board = position(white={0: 1}, white_off=14, black_bar=15)
    state = GameEngine.roll_dice(GameEngine.new_game(board=board), DiceRoll(1, 2))

    decision = HeuristicAgent(difficulty=5).choose_turn(state)

    assert decision.moves in state.turn_options
    assert any(move.from_point == 0 and move.to_point == OFF for move in decision.moves)
    assert decision.evaluation_score == 10_000.0


def test_heuristic_evaluation_is_zero_sum_between_players() -> None:
    from backgammon.core.board import Board

    board = Board.standard()

    assert HeuristicAgent.evaluate(board, Player.WHITE) == -HeuristicAgent.evaluate(board, Player.BLACK)


def test_agents_require_a_rolled_state() -> None:
    state = GameEngine.new_game()

    with pytest.raises(BackgammonError, match="legal turn options"):
        RandomAgent().choose_turn(state)
    with pytest.raises(BackgammonError, match="legal turn options"):
        HeuristicAgent().choose_turn(state)


def test_agent_factory_supports_baselines_and_reproducible_seeds() -> None:
    random_a = AgentManager.create_agent(AgentType.RANDOM, seed=31)
    random_b = AgentManager.create_agent("random", seed=31)
    state = GameEngine.roll_dice(GameEngine.new_game(), DiceRoll(3, 6))

    assert random_a.choose_turn(state).moves == random_b.choose_turn(state).moves
    assert isinstance(AgentManager.create_agent(AgentType.HEURISTIC, difficulty=4), HeuristicAgent)
    assert isinstance(AgentManager.create_agent(AgentType.NEURAL), NeuralAgent)


def test_agent_factory_rejects_invalid_difficulty() -> None:
    with pytest.raises(ValueError, match="Difficulty"):
        AgentManager.create_agent(AgentType.RANDOM, difficulty=6)


def test_execute_turn_automatically_passes_when_no_moves_exist() -> None:
    board = position(white_bar=15, black={18: 2, 19: 2, 20: 2, 21: 2, 22: 2, 23: 2})
    state = GameEngine.new_game(board=board)

    result, decision = AgentManager.execute_turn(
        state, RandomAgent(), roll=DiceRoll(6, 6)
    )

    assert result.player_on_roll is Player.BLACK
    assert decision is None


def test_random_vs_heuristic_game_completes_offline() -> None:
    result = AgentManager.play_game(
        AgentManager.create_agent(AgentType.RANDOM, seed=1),
        AgentManager.create_agent(AgentType.HEURISTIC, difficulty=4, seed=2),
        seed=101,
        max_turns=1000,
    )

    assert result.winner in (Player.WHITE, Player.BLACK)
    assert result.final_state.points_awarded in (1, 2, 3)
    assert result.decisions
    assert result.turns_played <= 1000
