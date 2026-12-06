"""Agent construction and headless agent-vs-agent game execution."""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum

from backgammon.agents.base_agent import AgentDecision, BaseAgent
from backgammon.agents.heuristic_agent import HeuristicAgent
from backgammon.agents.neural_agent import NeuralAgent
from backgammon.agents.random_agent import RandomAgent
from backgammon.core.dice import DiceRoll
from backgammon.core.game_engine import GameEngine
from backgammon.core.game_state import GameState
from backgammon.core.player import Player
from backgammon.errors import BackgammonError


class AgentType(str, Enum):
    """Implemented baseline agent families."""

    RANDOM = "random"
    HEURISTIC = "heuristic"
    NEURAL = "neural"


@dataclass(frozen=True, slots=True)
class AgentGameResult:
    """Final state and decision trace from a completed headless game."""

    final_state: GameState
    decisions: tuple[AgentDecision, ...]
    turns_played: int

    @property
    def winner(self) -> Player:
        """Winning player; a completed result always has a winner."""
        if self.final_state.winner is None:
            raise BackgammonError("The game result is incomplete.")
        return self.final_state.winner


class AgentManager:
    """Create agents and run legal turns or complete offline games."""

    @staticmethod
    def create_agent(
        agent_type: AgentType | str,
        difficulty: int = 3,
        seed: int | None = None,
    ) -> BaseAgent:
        """Create an agent with an optional deterministic seed."""
        kind = AgentType(agent_type)
        if not 1 <= difficulty <= 5:
            raise ValueError("Difficulty must be between 1 and 5.")
        rng = random.Random(seed)
        if kind is AgentType.RANDOM:
            return RandomAgent(rng)
        if kind is AgentType.NEURAL:
            return NeuralAgent(rng=rng)
        return HeuristicAgent(difficulty=difficulty, rng=rng)

    @staticmethod
    def execute_turn(
        state: GameState,
        agent: BaseAgent,
        roll: DiceRoll | None = None,
        rng: random.Random | None = None,
    ) -> tuple[GameState, AgentDecision | None]:
        """Roll if needed, ask the current agent, and apply its chosen turn."""
        active = state
        if active.dice_roll is None:
            active = GameEngine.roll_dice(active, roll=roll, rng=rng)
        if active.dice_roll is None:
            return active, None

        decision = agent.choose_turn(active)
        if decision.player is not active.player_on_roll:
            raise BackgammonError("The selected agent returned a decision for the wrong player.")
        if decision.moves not in active.turn_options:
            raise BackgammonError("The selected agent returned a turn that is not legal.")

        for move in decision.moves:
            if active.winner is not None:
                break
            active = GameEngine.apply_move(active, move)
        return active, decision

    @classmethod
    def play_game(
        cls,
        white_agent: BaseAgent,
        black_agent: BaseAgent,
        *,
        match_target: int | None = None,
        first_player: Player = Player.WHITE,
        seed: int | None = None,
        max_turns: int = 2000,
    ) -> AgentGameResult:
        """Run a complete game without GUI, network, or training dependencies."""
        if max_turns < 1:
            raise ValueError("max_turns must be positive.")
        rng = random.Random(seed)
        state = GameEngine.new_game(first_player=first_player, match_target=match_target)
        decisions: list[AgentDecision] = []

        for turn_number in range(1, max_turns + 1):
            if state.winner is not None:
                return AgentGameResult(state, tuple(decisions), turn_number - 1)
            player = state.player_on_roll
            agent = white_agent if player is Player.WHITE else black_agent
            state, decision = cls.execute_turn(state, agent, rng=rng)
            if decision is not None:
                decisions.append(decision)

        if state.winner is not None:
            return AgentGameResult(state, tuple(decisions), max_turns)
        raise BackgammonError(f"Agent game did not finish within {max_turns} turns.")
