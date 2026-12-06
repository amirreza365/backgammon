"""Versioned JSON serialization for immutable game states."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from backgammon.core.board import Board
from backgammon.core.dice import DiceRoll
from backgammon.core.game_state import GameState
from backgammon.core.move import Move
from backgammon.core.player import Player
from backgammon.errors import BackgammonError

SCHEMA_VERSION = 1


class GameStateStore:
    """Save and load game state through a validated, versioned JSON format."""

    @classmethod
    def save(cls, path: str | Path, state: GameState) -> None:
        """Write state atomically so an interrupted save does not corrupt a file."""
        destination = Path(path)
        temporary: str | None = None
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=destination.parent,
                prefix=f".{destination.name}.", suffix=".tmp", delete=False,
            ) as stream:
                temporary = stream.name
                json.dump(cls._encode(state), stream, ensure_ascii=False, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
        except (OSError, TypeError, ValueError) as exc:
            raise BackgammonError(f"Could not save game state to '{destination}': {exc}") from exc
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)

    @classmethod
    def load(cls, path: str | Path) -> GameState:
        """Read, decode, and validate a saved game state."""
        source = Path(path)
        try:
            with source.open("r", encoding="utf-8") as stream:
                payload = json.load(stream)
            if not isinstance(payload, dict):
                raise ValueError("The save root must be a JSON object.")
            if payload.get("schema_version") != SCHEMA_VERSION:
                raise ValueError("Unsupported game save schema version.")
            return cls._decode(payload["state"])
        except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            raise BackgammonError(f"Could not load game state from '{source}': {exc}") from exc

    @classmethod
    def _encode(cls, state: GameState) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "state": {
                "points": list(state.board.points),
                "bar": list(state.board.bar),
                "off": list(state.board.off),
                "player_on_roll": state.player_on_roll.name,
                "dice_roll": cls._encode_roll(state.dice_roll),
                "turn_options": [
                    [cls._encode_move(move) for move in option]
                    for option in state.turn_options
                ],
                "last_roll": cls._encode_roll(state.last_roll),
                "scores": list(state.scores),
                "match_target": state.match_target,
                "winner": state.winner.name if state.winner else None,
                "points_awarded": state.points_awarded,
                "match_winner": state.match_winner.name if state.match_winner else None,
            },
        }

    @staticmethod
    def _encode_roll(roll: DiceRoll | None) -> dict[str, int] | None:
        if roll is None:
            return None
        return {"first": roll.first, "second": roll.second}

    @staticmethod
    def _encode_move(move: Move) -> dict[str, int]:
        return {"from": move.from_point, "to": move.to_point, "die": move.die}

    @classmethod
    def _decode(cls, data: Any) -> GameState:
        if not isinstance(data, dict):
            raise ValueError("The saved state must be a JSON object.")
        board = Board(
            points=cls._integer_tuple(data["points"], 24, "points"),
            bar=cls._integer_tuple(data["bar"], 2, "bar"),
            off=cls._integer_tuple(data["off"], 2, "off"),
        )
        player = Player[data["player_on_roll"]]
        dice_roll = cls._decode_roll(data["dice_roll"])
        turn_options_data = data["turn_options"]
        if not isinstance(turn_options_data, list):
            raise ValueError("turn_options must be a list.")
        turn_options: list[tuple[Move, ...]] = []
        for option in turn_options_data:
            if not isinstance(option, list):
                raise ValueError("Each turn option must be a list.")
            turn_options.append(tuple(cls._decode_move(move) for move in option))

        state = GameState(
            board=board,
            player_on_roll=player,
            dice_roll=dice_roll,
            turn_options=tuple(turn_options),
            last_roll=cls._decode_roll(data["last_roll"]),
            scores=cls._integer_tuple(data["scores"], 2, "scores"),
            match_target=cls._optional_integer(data["match_target"], "match_target"),
            winner=Player[data["winner"]] if data["winner"] is not None else None,
            points_awarded=cls._integer(data["points_awarded"], "points_awarded"),
            match_winner=(
                Player[data["match_winner"]] if data["match_winner"] is not None else None
            ),
        )
        cls._validate_state_shape(state)
        return state

    @staticmethod
    def _integer(value: Any, label: str) -> int:
        if type(value) is not int:
            raise ValueError(f"{label} must be an integer.")
        return value

    @classmethod
    def _integer_tuple(cls, value: Any, length: int, label: str) -> tuple[int, ...]:
        if not isinstance(value, list) or len(value) != length:
            raise ValueError(f"{label} must be a list of {length} integers.")
        return tuple(cls._integer(item, label) for item in value)

    @classmethod
    def _optional_integer(cls, value: Any, label: str) -> int | None:
        if value is None:
            return None
        return cls._integer(value, label)

    @classmethod
    def _decode_roll(cls, value: Any) -> DiceRoll | None:
        if value is None:
            return None
        if not isinstance(value, dict):
            raise ValueError("A dice roll must be an object or null.")
        return DiceRoll(cls._integer(value["first"], "die"), cls._integer(value["second"], "die"))

    @classmethod
    def _decode_move(cls, value: Any) -> Move:
        if not isinstance(value, dict):
            raise ValueError("A saved move must be an object.")
        return Move(
            cls._integer(value["from"], "move source"),
            cls._integer(value["to"], "move destination"),
            cls._integer(value["die"], "move die"),
        )

    @staticmethod
    def _validate_state_shape(state: GameState) -> None:
        if state.dice_roll is None and state.turn_options:
            raise ValueError("A state without an active roll cannot have turn options.")
        if state.dice_roll is not None and not state.turn_options:
            raise ValueError("An active roll must contain at least one legal turn option.")
        if state.winner is not None:
            if state.dice_roll is not None or state.turn_options or state.points_awarded not in (1, 2, 3):
                raise ValueError("The saved completed game has inconsistent result fields.")
        if state.match_winner is not None:
            if state.match_target is None or state.scores[state.match_winner.index] < state.match_target:
                raise ValueError("The saved match winner has not reached the match target.")
