"""Versioned persistence for a complete playable session."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

from backgammon.controllers.game_controller import GameController
from backgammon.controllers.match_controller import MatchController
from backgammon.controllers.session_controller import (
    GameMode,
    Participant,
    ParticipantKind,
    SessionController,
)
from backgammon.errors import BackgammonError
from backgammon.storage.game_state_store import GameStateStore, SCHEMA_VERSION


class SessionStore:
    """Write and restore mode, participants, scores, and the current game."""

    @classmethod
    def save(cls, path: str | Path, session: SessionController) -> None:
        """Atomically save a session as readable JSON."""
        destination = Path(path)
        temporary: str | None = None
        payload = {
            "schema_version": SCHEMA_VERSION,
            "mode": session.mode.value,
            "participants": [
                {
                    "name": participant.name,
                    "kind": participant.kind.value,
                    "difficulty": participant.difficulty,
                    "agent_type": participant.agent_type,
                }
                for participant in session.participants
            ],
            "state": GameStateStore._encode(session.state)["state"],
            "game_number": session.game_number,
            "games_played": session.match.games_played,
            "paused": session.paused,
            "history": list(session.history),
        }
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=destination.parent,
                prefix=f".{destination.name}.", suffix=".tmp", delete=False,
            ) as stream:
                temporary = stream.name
                json.dump(payload, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
        except (OSError, TypeError, ValueError) as exc:
            raise BackgammonError(f"Could not save session to '{destination}': {exc}") from exc
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)

    @classmethod
    def load(cls, path: str | Path) -> SessionController:
        """Load a session and validate its schema and cross-field consistency."""
        source = Path(path)
        try:
            with source.open("r", encoding="utf-8") as stream:
                payload = json.load(stream)
            if not isinstance(payload, dict):
                raise ValueError("The session root must be a JSON object.")
            if payload.get("schema_version") != SCHEMA_VERSION:
                raise ValueError("Unsupported session schema version.")

            mode = GameMode(payload["mode"])
            participants = cls._decode_participants(payload["participants"])
            state = GameStateStore._decode(payload["state"])
            GameStateStore._validate_state_shape(state)
            game_number = cls._positive_integer(payload["game_number"], "game_number")
            games_played = cls._non_negative_integer(payload["games_played"], "games_played")
            paused = payload["paused"]
            if type(paused) is not bool:
                raise ValueError("paused must be a boolean.")
            history_data = payload.get("history", [])
            if not isinstance(history_data, list) or any(not isinstance(entry, str) for entry in history_data):
                raise ValueError("history must be a list of strings.")

            match = MatchController(
                target=state.match_target,
                scores=state.scores,
                games_played=games_played,
            )
            if state.match_winner != match.winner:
                raise ValueError("Saved match winner does not match the saved score.")
            return SessionController(
                mode=mode,
                participants=participants,
                game=GameController(state),
                match=match,
                game_number=game_number,
                paused=paused,
                history=history_data,
            )
        except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            raise BackgammonError(f"Could not load session from '{source}': {exc}") from exc

    @classmethod
    def _decode_participants(cls, data: Any) -> tuple[Participant, Participant]:
        if not isinstance(data, list) or len(data) != 2:
            raise ValueError("participants must contain white and black player objects.")
        participants: list[Participant] = []
        for item in data:
            if not isinstance(item, dict):
                raise ValueError("Each participant must be a JSON object.")
            difficulty = item["difficulty"]
            if difficulty is not None:
                difficulty = cls._positive_integer(difficulty, "difficulty")
            participants.append(
                Participant(
                    name=item["name"],
                    kind=ParticipantKind(item["kind"]),
                    difficulty=difficulty,
                    agent_type=item.get("agent_type"),
                )
            )
        return participants[0], participants[1]

    @staticmethod
    def _positive_integer(value: Any, label: str) -> int:
        if type(value) is not int or value < 1:
            raise ValueError(f"{label} must be a positive integer.")
        return value

    @staticmethod
    def _non_negative_integer(value: Any, label: str) -> int:
        if type(value) is not int or value < 0:
            raise ValueError(f"{label} must be a non-negative integer.")
        return value
