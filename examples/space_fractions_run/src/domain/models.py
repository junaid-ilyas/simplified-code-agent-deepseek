"""Core domain models for the Space Fractions game.

The classes mirror the Logic View Class Diagram and the State Diagram:

    Game --* Question
    User --* Game
    Admin --* Question
    State machine: [*] -> Playing, Playing -> Paused, Paused -> Playing,
    Playing -> GameOver.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional


def new_id(prefix: str) -> str:
    """Generate a short, human-friendly unique id."""
    return f"{prefix}-{uuid.uuid4().hex[:12]}"


class GameState(Enum):
    """States from the Logic View State Diagram."""

    PLAYING = "Playing"
    PAUSED = "Paused"
    GAME_OVER = "GameOver"


class InvalidTransitionError(Exception):
    """Raised when an illegal game-state transition is attempted."""


class GameStateMachine:
    """Explicit state machine matching the State Diagram.

    The machine starts unstarted (``None``). ``start()`` moves it to ``Playing``.
    ``Playing`` may transition to ``Paused`` or ``GameOver``; ``Paused`` may
    transition back to ``Playing``.
    """

    def __init__(self) -> None:
        self._state: Optional[GameState] = None

    @property
    def state(self) -> Optional[GameState]:
        return self._state

    def _transition(
        self, expected_source: Optional[GameState], target: GameState
    ) -> None:
        if self._state is not expected_source:
            raise InvalidTransitionError(
                f"Illegal transition from {self._state} to {target}"
            )
        self._state = target

    def start(self) -> None:
        self._transition(None, GameState.PLAYING)

    def pause(self) -> None:
        self._transition(GameState.PLAYING, GameState.PAUSED)

    def resume(self) -> None:
        self._transition(GameState.PAUSED, GameState.PLAYING)

    def game_over(self) -> None:
        self._transition(GameState.PLAYING, GameState.GAME_OVER)

    def is_playing(self) -> bool:
        return self._state is GameState.PLAYING

    def is_paused(self) -> bool:
        return self._state is GameState.PAUSED

    def is_game_over(self) -> bool:
        return self._state is GameState.GAME_OVER

    def restore(self, state: Any) -> None:
        """Restore a persisted state (used when loading saved games)."""
        self._state = state if isinstance(state, GameState) else GameState(state)


class Question:
    """A multiple-choice fraction question."""

    def __init__(
        self,
        prompt: str,
        options: List[str],
        correct_index: int,
        question_id: Optional[str] = None,
        created_at: Optional[str] = None,
        updated_at: Optional[str] = None,
    ) -> None:
        if not prompt or not str(prompt).strip():
            raise ValueError("prompt must be a non-empty string")
        if not isinstance(options, (list, tuple)) or len(options) < 2:
            raise ValueError("options must contain at least two choices")
        correct_index = int(correct_index)
        if correct_index < 0 or correct_index >= len(options):
            raise ValueError("correct_index must point to a valid option")

        self.id: str = question_id or new_id("question")
        self.prompt: str = str(prompt)
        self.options: List[str] = [str(option) for option in options]
        self.correct_index: int = correct_index
        now = datetime.now(timezone.utc).isoformat()
        self.created_at: str = created_at or now
        self.updated_at: str = updated_at or now

    def get_prompt(self) -> str:
        return self.prompt

    def get_options(self) -> List[str]:
        return list(self.options)

    def is_correct(self, answer_index: int) -> bool:
        return int(answer_index) == self.correct_index

    def correct_answer(self) -> str:
        return self.options[self.correct_index]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "prompt": self.prompt,
            "options": list(self.options),
            "correct_index": self.correct_index,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Question":
        options = data["options"]
        if isinstance(options, str):
            options = json.loads(options)
        return cls(
            prompt=data["prompt"],
            options=list(options),
            correct_index=data["correct_index"],
            question_id=data.get("id"),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
        )

    def __repr__(self) -> str:
        return f"Question(id={self.id!r}, prompt={self.prompt!r})"


class Game:
    """A single play-through of the fraction mission."""

    POINTS_PER_CORRECT = 10

    def __init__(
        self,
        user_id: str,
        questions: List[Question],
        game_id: Optional[str] = None,
    ) -> None:
        if not questions:
            raise ValueError("A game needs at least one question")
        self.id: str = game_id or new_id("game")
        self.user_id: str = user_id
        self.questions: List[Question] = list(questions)
        self.current_index: int = 0
        self.score: int = 0
        self.correct_answers: int = 0
        self.state_machine = GameStateMachine()
        self.created_at: str = datetime.now(timezone.utc).isoformat()

    def play(self) -> None:
        self.state_machine.start()

    def view_score(self) -> int:
        return self.score

    def total_questions(self) -> int:
        return len(self.questions)

    def accuracy(self) -> float:
        if not self.questions:
            return 0.0
        return self.correct_answers / len(self.questions)

    def current_question(self) -> Optional[Question]:
        if 0 <= self.current_index < len(self.questions):
            return self.questions[self.current_index]
        return None

    def submit_answer(self, answer_index: int) -> bool:
        """Submit an answer and advance the game.

        Returns ``True`` when the answer is correct.  Moves the state machine
        to ``GameOver`` after the final question.
        """
        if not self.state_machine.is_playing():
            raise InvalidTransitionError(
                "Cannot answer when the game is not in Playing state"
            )
        question = self.current_question()
        if question is None:
            return False
        correct = question.is_correct(answer_index)
        if correct:
            self.correct_answers += 1
            self.score += self.POINTS_PER_CORRECT
        self.current_index += 1
        if self.current_index >= len(self.questions):
            self.state_machine.game_over()
        return correct

    def is_finished(self) -> bool:
        return self.state_machine.is_game_over()

    def to_dict(self) -> Dict[str, Any]:
        state = self.state_machine.state
        return {
            "id": self.id,
            "user_id": self.user_id,
            "questions": [question.to_dict() for question in self.questions],
            "current_index": self.current_index,
            "score": self.score,
            "correct_answers": self.correct_answers,
            "state": state.value if state else None,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Game":
        questions = [Question.from_dict(q) for q in data["questions"]]
        game = cls(data.get("user_id") or "unknown", questions, game_id=data.get("id"))
        game.current_index = int(data.get("current_index", 0))
        game.score = int(data.get("score", 0))
        game.correct_answers = int(data.get("correct_answers", 0))
        game.created_at = data.get("created_at", game.created_at)
        state = data.get("state")
        if state:
            game.state_machine.restore(state)
        return game

    def __repr__(self) -> str:
        return (
            f"Game(id={self.id!r}, score={self.score}, "
            f"state={self.state_machine.state})"
        )


class User:
    """An end-user of the game."""

    def __init__(
        self,
        username: str,
        user_id: Optional[str] = None,
        password_hash: Optional[str] = None,
        salt: Optional[str] = None,
        role: str = "user",
    ) -> None:
        self.id: str = user_id or new_id("user")
        self.username: str = username
        self.password_hash: Optional[str] = password_hash
        self.salt: Optional[str] = salt
        self.role: str = role

    def play_game(self, game: Game) -> None:
        game.play()

    def view_score(self, game: Game) -> int:
        return game.view_score()

    def is_admin(self) -> bool:
        return self.role == "admin"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "username": self.username,
            "password_hash": self.password_hash,
            "salt": self.salt,
            "role": self.role,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "User":
        return cls(
            username=data["username"],
            user_id=data.get("id"),
            password_hash=data.get("password_hash"),
            salt=data.get("salt"),
            role=data.get("role", "user"),
        )

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, username={self.username!r}, role={self.role!r})"


class Admin(User):
    """An administrator who can manage question content."""

    def __init__(
        self,
        username: str,
        user_id: Optional[str] = None,
        password_hash: Optional[str] = None,
        salt: Optional[str] = None,
    ) -> None:
        super().__init__(
            username,
            user_id=user_id,
            password_hash=password_hash,
            salt=salt,
            role="admin",
        )

    def update_questions(self, questions: List[Question]) -> None:
        """Validate a batch of questions (SequenceDiagram2 / UpdateQuestions)."""
        if not all(isinstance(question, Question) for question in questions):
            raise ValueError("All items must be Question instances")
