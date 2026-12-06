import random

from backgammon.agents.agent_manager import AgentManager
from backgammon.core.game_engine import GameEngine
from backgammon.core.player import Player


def test_seeded_agent_game_reaches_a_valid_scored_result() -> None:
    rng = random.Random(8142)
    state = GameEngine.new_game(match_target=5)

    for _ in range(1000):
        if state.winner is not None:
            break
        state = GameEngine.roll_dice(state, rng=rng)
        while state.dice_roll is not None:
            legal = GameEngine.legal_moves(state)
            assert legal
            state = GameEngine.apply_move(state, rng.choice(legal))
    else:
        raise AssertionError("The seeded game did not finish within 1000 turns.")

    assert state.winner in (Player.WHITE, Player.BLACK)
    assert state.points_awarded in (1, 2, 3)
    assert sum(state.scores) == state.points_awarded


def test_multiple_seeded_games_preserve_checker_counts_to_completion() -> None:
    for seed in (31, 79, 2026):
        result = AgentManager.play_game(
            AgentManager.create_agent("random", seed=seed),
            AgentManager.create_agent("heuristic", difficulty=3, seed=seed + 1),
            seed=seed + 2,
            max_turns=1500,
        )

        assert result.winner in (Player.WHITE, Player.BLACK)
        assert result.final_state.board.checker_count(Player.WHITE) == 15
        assert result.final_state.board.checker_count(Player.BLACK) == 15
        assert result.turns_played <= 1500
