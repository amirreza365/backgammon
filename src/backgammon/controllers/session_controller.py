"""Game mode, participant, pause, and persistence orchestration."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from backgammon.controllers.game_controller import GameController
from backgammon.controllers.match_controller import MatchController
from backgammon.core.dice import DiceRoll
from backgammon.core.game_engine import GameEngine
from backgammon.core.game_state import GameState
from backgammon.core.move import Move
from backgammon.core.player import Player
from backgammon.errors import BackgammonError


class GameMode(str, Enum):
    """Supported human and agent seat combinations."""

    HUMAN_VS_HUMAN = "human_vs_human"
    HUMAN_VS_AGENT = "human_vs_agent"
    AGENT_VS_AGENT = "agent_vs_agent"


class ParticipantKind(str, Enum):
    """Whether a seat is operated by a human or an agent."""

    HUMAN = "human"
    AGENT = "agent"


@dataclass(frozen=True, slots=True)
class Participant:
    """A named player seat and optional agent difficulty (1 through 5)."""

    name: str
    kind: ParticipantKind
    difficulty: int | None = None
    agent_type: str | None = None

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Participant name cannot be empty.")
        if self.kind is ParticipantKind.AGENT:
            if self.difficulty is None or not 1 <= self.difficulty <= 5:
                raise ValueError("Agent difficulty must be between 1 and 5.")
            if self.agent_type is None:
                object.__setattr__(self, "agent_type", "heuristic")
            if self.agent_type not in {"random", "heuristic", "neural"}:
                raise ValueError("Agent type must be random, heuristic, or neural.")
        elif self.difficulty is not None:
            raise ValueError("Human participants cannot have an agent difficulty.")
        elif self.agent_type is not None:
            raise ValueError("Human participants cannot have an agent type.")


@dataclass(slots=True)
class SessionController:
    """Coordinate a game mode, match, participants, and current game."""

    mode: GameMode
    participants: tuple[Participant, Participant]
    game: GameController
    match: MatchController
    game_number: int = 1
    paused: bool = False
    history: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if len(self.participants) != 2:
            raise ValueError("A session must have white and black participants.")
        expected = {
            GameMode.HUMAN_VS_HUMAN: (ParticipantKind.HUMAN, ParticipantKind.HUMAN),
            GameMode.HUMAN_VS_AGENT: (ParticipantKind.HUMAN, ParticipantKind.AGENT),
            GameMode.AGENT_VS_AGENT: (ParticipantKind.AGENT, ParticipantKind.AGENT),
        }[self.mode]
        if tuple(person.kind for person in self.participants) != expected:
            raise ValueError("Participants do not match the selected game mode.")
        if self.game_number < 1:
            raise ValueError("game_number must be positive.")
        if any(not isinstance(entry, str) for entry in self.history):
            raise ValueError("session history entries must be strings.")

    @classmethod
    def create(
        cls,
        mode: GameMode = GameMode.HUMAN_VS_HUMAN,
        match_target: int | None = None,
        participants: tuple[Participant, Participant] | None = None,
        first_player: Player = Player.WHITE,
        opening_roll: tuple[int, int] | None = None,
    ) -> SessionController:
        """Create a new session in one of the three supported modes."""
        people = participants or cls._default_participants(mode)
        match = MatchController(target=match_target)
        if opening_roll is None:
            state = match.new_game(first_player)
        else:
            state = GameEngine.start_with_opening_roll(
                *opening_roll,
                match_target=match.target,
                scores=match.scores,
            )
        return cls(mode, people, GameController(state), match)

    @staticmethod
    def _default_participants(mode: GameMode) -> tuple[Participant, Participant]:
        human = lambda name: Participant(name, ParticipantKind.HUMAN)
        agent = lambda name: Participant(name, ParticipantKind.AGENT, difficulty=3, agent_type="heuristic")
        if mode is GameMode.HUMAN_VS_HUMAN:
            return human("White"), human("Black")
        if mode is GameMode.HUMAN_VS_AGENT:
            return human("Human"), agent("Agent")
        if mode is GameMode.AGENT_VS_AGENT:
            return agent("White Agent"), agent("Black Agent")
        raise ValueError(f"Unsupported game mode: {mode}")

    @property
    def state(self) -> GameState:
        """Current game state."""
        return self.game.state

    def roll_dice(self, roll: DiceRoll | None = None) -> GameState:
        """Roll for the active seat unless the session is paused."""
        self._ensure_active()
        return self.game.roll_dice(roll)

    def play(self, move: Move) -> GameState:
        """Play a move and account for a newly completed game."""
        self._ensure_active()
        previous = self.state
        result = self.game.play(move)
        if previous.winner is None and result.winner is not None:
            self.match.record_result(result)
        return result

    def pause(self) -> None:
        """Pause player actions while preserving the current state."""
        self.paused = True

    def resume(self) -> None:
        """Resume player actions."""
        if self.match.winner is not None:
            raise BackgammonError("The match is over and cannot be resumed for play.")
        self.paused = False

    def next_game(
        self,
        first_player: Player = Player.WHITE,
        opening_roll: tuple[int, int] | None = None,
    ) -> GameState:
        """Start another game in the current match after the previous game ends."""
        if self.state.winner is None:
            raise BackgammonError("The current game has not finished.")
        if self.match.winner is not None:
            raise BackgammonError("The match is already over.")
        if opening_roll is None:
            state = self.match.new_game(first_player)
        else:
            state = GameEngine.start_with_opening_roll(
                *opening_roll,
                match_target=self.match.target,
                scores=self.match.scores,
            )
        self.game.replace_state(state)
        self.game_number += 1
        self.paused = False
        return state

    def save(self, path: str | Path) -> None:
        """Persist this session as versioned JSON."""
        from backgammon.storage.session_store import SessionStore

        SessionStore.save(path, self)

    @classmethod
    def load(cls, path: str | Path) -> SessionController:
        """Load and validate a saved session."""
        from backgammon.storage.session_store import SessionStore

        return SessionStore.load(path)

    def _ensure_active(self) -> None:
        if self.paused:
            raise BackgammonError("The session is paused.")
        if self.match.winner is not None:
            raise BackgammonError("The match is already over.")
