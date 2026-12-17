"""Persistence layer for Space Fractions.

Provides an abstract :class:`Repository` plus two implementations:

* :class:`InMemoryRepository` — fast, thread-safe storage for tests and demos.
* :class:`SQLiteRepository` — durable local storage (Python standard library).
"""

from __future__ import annotations

import json
import sqlite3
import threading
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from domain.models import Game, Question, User


def default_questions() -> List[Question]:
    """Seed questions for a 6th-grade fraction mission."""
    data = [
        ("What is 1/2 + 1/4?", ["3/4", "2/6", "1/8", "2/3"], 0),
        ("Which fraction is equivalent to 2/3?", ["4/6", "3/4", "5/8", "2/6"], 0),
        ("Simplify 8/12 to its lowest terms.", ["2/3", "4/6", "3/4", "1/2"], 0),
        ("What is 3/4 of 20?", ["15", "10", "12", "18"], 0),
        ("Which fraction is greater: 3/5 or 1/2?", ["3/5", "1/2", "They are equal", "Cannot tell"], 0),
    ]
    return [Question(prompt, options, correct_index) for prompt, options, correct_index in data]


def seed_default_questions(repository: "Repository") -> int:
    """Populate a repository with default questions when it is empty."""
    if repository.list_questions():
        return 0
    created = 0
    for question in default_questions():
        repository.save_question(question)
        created += 1
    return created


class Repository(ABC):
    """Storage contract shared by all components."""

    # --- Questions ---
    @abstractmethod
    def list_questions(self) -> List[Question]:
        raise NotImplementedError

    @abstractmethod
    def get_question(self, question_id: str) -> Optional[Question]:
        raise NotImplementedError

    @abstractmethod
    def save_question(self, question: Question) -> Question:
        raise NotImplementedError

    @abstractmethod
    def delete_question(self, question_id: str) -> bool:
        raise NotImplementedError

    # --- Users ---
    @abstractmethod
    def list_users(self) -> List[User]:
        raise NotImplementedError

    @abstractmethod
    def get_user(self, user_id: str) -> Optional[User]:
        raise NotImplementedError

    @abstractmethod
    def get_user_by_username(self, username: str) -> Optional[User]:
        raise NotImplementedError

    @abstractmethod
    def save_user(self, user: User) -> User:
        raise NotImplementedError

    # --- Games ---
    @abstractmethod
    def list_games(self, user_id: Optional[str] = None) -> List[Game]:
        raise NotImplementedError

    @abstractmethod
    def get_game(self, game_id: str) -> Optional[Game]:
        raise NotImplementedError

    @abstractmethod
    def save_game(self, game: Game) -> Game:
        raise NotImplementedError

    @abstractmethod
    def delete_game(self, game_id: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def close(self) -> None:
        raise NotImplementedError


class InMemoryRepository(Repository):
    """Thread-safe, dict-backed repository. Data is lost on process exit."""

    def __init__(self) -> None:
        self._questions: Dict[str, Dict[str, Any]] = {}
        self._users: Dict[str, Dict[str, Any]] = {}
        self._games: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.RLock()

    def list_questions(self) -> List[Question]:
        with self._lock:
            return [
                Question.from_dict(item)
                for item in sorted(
                    self._questions.values(), key=lambda q: q.get("created_at", "")
                )
            ]

    def get_question(self, question_id: str) -> Optional[Question]:
        with self._lock:
            item = self._questions.get(question_id)
            return Question.from_dict(item) if item else None

    def save_question(self, question: Question) -> Question:
        with self._lock:
            self._questions[question.id] = question.to_dict()
            return Question.from_dict(self._questions[question.id])

    def delete_question(self, question_id: str) -> bool:
        with self._lock:
            return self._questions.pop(question_id, None) is not None

    def list_users(self) -> List[User]:
        with self._lock:
            return [User.from_dict(item) for item in self._users.values()]

    def get_user(self, user_id: str) -> Optional[User]:
        with self._lock:
            item = self._users.get(user_id)
            return User.from_dict(item) if item else None

    def get_user_by_username(self, username: str) -> Optional[User]:
        with self._lock:
            for item in self._users.values():
                if item.get("username") == username:
                    return User.from_dict(item)
            return None

    def save_user(self, user: User) -> User:
        with self._lock:
            self._users[user.id] = user.to_dict()
            return User.from_dict(self._users[user.id])

    def list_games(self, user_id: Optional[str] = None) -> List[Game]:
        with self._lock:
            games = [
                Game.from_dict(item)
                for item in sorted(
                    self._games.values(), key=lambda g: g.get("created_at", "")
                )
            ]
            if user_id is not None:
                games = [game for game in games if game.user_id == user_id]
            return games

    def get_game(self, game_id: str) -> Optional[Game]:
        with self._lock:
            item = self._games.get(game_id)
            return Game.from_dict(item) if item else None

    def save_game(self, game: Game) -> Game:
        with self._lock:
            self._games[game.id] = game.to_dict()
            return Game.from_dict(self._games[game.id])

    def delete_game(self, game_id: str) -> bool:
        with self._lock:
            return self._games.pop(game_id, None) is not None

    def close(self) -> None:
        return None


class SQLiteRepository(Repository):
    """Durable SQLite repository using Python's built-in ``sqlite3``.

    Implements the persisted ``games`` and ``questions`` schemas (mirrored by
    the PostgreSQL DDL artifacts in ``sql/``) plus a ``users`` table.
    """

    _SCHEMA = """
    CREATE TABLE IF NOT EXISTS questions (
        id TEXT PRIMARY KEY,
        prompt TEXT NOT NULL,
        options TEXT NOT NULL,
        correct_index INTEGER NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS users (
        id TEXT PRIMARY KEY,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT,
        salt TEXT,
        role TEXT NOT NULL DEFAULT 'user'
    );

    CREATE TABLE IF NOT EXISTS games (
        id TEXT PRIMARY KEY,
        user_id TEXT,
        game_state TEXT NOT NULL,
        score INTEGER NOT NULL DEFAULT 0,
        total_questions INTEGER NOT NULL DEFAULT 0,
        correct_answers INTEGER NOT NULL DEFAULT 0,
        created_at TEXT NOT NULL
    );
    """

    def __init__(self, db_path: str = "spacefractions.db") -> None:
        self._db_path = db_path
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(self._SCHEMA)
        self._conn.commit()

    # --- Questions ---
    def list_questions(self) -> List[Question]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM questions ORDER BY created_at ASC"
            ).fetchall()
            return [self._row_to_question(row) for row in rows]

    def get_question(self, question_id: str) -> Optional[Question]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM questions WHERE id = ?", (question_id,)
            ).fetchone()
            return self._row_to_question(row) if row else None

    def save_question(self, question: Question) -> Question:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO questions
                    (id, prompt, options, correct_index, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    prompt = excluded.prompt,
                    options = excluded.options,
                    correct_index = excluded.correct_index,
                    updated_at = excluded.updated_at
                """,
                (
                    question.id,
                    question.prompt,
                    json.dumps(question.options),
                    question.correct_index,
                    question.created_at,
                    question.updated_at,
                ),
            )
            self._conn.commit()
            return self.get_question(question.id)  # type: ignore[return-value]

    def delete_question(self, question_id: str) -> bool:
        with self._lock:
            cursor = self._conn.execute(
                "DELETE FROM questions WHERE id = ?", (question_id,)
            )
            self._conn.commit()
            return cursor.rowcount > 0

    # --- Users ---
    def list_users(self) -> List[User]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM users").fetchall()
            return [self._row_to_user(row) for row in rows]

    def get_user(self, user_id: str) -> Optional[User]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            return self._row_to_user(row) if row else None

    def get_user_by_username(self, username: str) -> Optional[User]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM users WHERE username = ?", (username,)
            ).fetchone()
            return self._row_to_user(row) if row else None

    def save_user(self, user: User) -> User:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO users (id, username, password_hash, salt, role)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    username = excluded.username,
                    password_hash = excluded.password_hash,
                    salt = excluded.salt,
                    role = excluded.role
                """,
                (user.id, user.username, user.password_hash, user.salt, user.role),
            )
            self._conn.commit()
            return self.get_user(user.id)  # type: ignore[return-value]

    # --- Games ---
    def list_games(self, user_id: Optional[str] = None) -> List[Game]:
        with self._lock:
            if user_id is not None:
                rows = self._conn.execute(
                    "SELECT * FROM games WHERE user_id = ? ORDER BY created_at ASC",
                    (user_id,),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM games ORDER BY created_at ASC"
                ).fetchall()
            return [self._row_to_game(row) for row in rows]

    def get_game(self, game_id: str) -> Optional[Game]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM games WHERE id = ?", (game_id,)
            ).fetchone()
            return self._row_to_game(row) if row else None

    def save_game(self, game: Game) -> Game:
        payload = game.to_dict()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO games
                    (id, user_id, game_state, score, total_questions,
                     correct_answers, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    user_id = excluded.user_id,
                    game_state = excluded.game_state,
                    score = excluded.score,
                    total_questions = excluded.total_questions,
                    correct_answers = excluded.correct_answers,
                    created_at = excluded.created_at
                """,
                (
                    game.id,
                    game.user_id,
                    json.dumps(payload),
                    game.score,
                    game.total_questions(),
                    game.correct_answers,
                    game.created_at,
                ),
            )
            self._conn.commit()
            return self.get_game(game.id)  # type: ignore[return-value]

    def delete_game(self, game_id: str) -> bool:
        with self._lock:
            cursor = self._conn.execute(
                "DELETE FROM games WHERE id = ?", (game_id,)
            )
            self._conn.commit()
            return cursor.rowcount > 0

    # --- Helpers ---
    @staticmethod
    def _row_to_question(row: sqlite3.Row) -> Question:
        return Question(
            prompt=row["prompt"],
            options=json.loads(row["options"]),
            correct_index=row["correct_index"],
            question_id=row["id"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _row_to_user(row: sqlite3.Row) -> User:
        return User(
            username=row["username"],
            user_id=row["id"],
            password_hash=row["password_hash"],
            salt=row["salt"],
            role=row["role"],
        )

    @staticmethod
    def _row_to_game(row: sqlite3.Row) -> Game:
        return Game.from_dict(json.loads(row["game_state"]))

    def close(self) -> None:
        with self._lock:
            self._conn.commit()
            self._conn.close()
