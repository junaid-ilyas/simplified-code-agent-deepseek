"""Persistence tests for the in-memory and SQLite repositories."""

from __future__ import annotations

import pytest

from domain.models import Game, Question, User
from storage.repository import (
    InMemoryRepository,
    SQLiteRepository,
    default_questions,
    seed_default_questions,
)


def test_inmemory_question_crud():
    repository = InMemoryRepository()
    question = repository.save_question(Question("Q", ["a", "b"], 0))
    assert repository.get_question(question.id).get_prompt() == "Q"
    assert repository.delete_question(question.id) is True
    assert repository.get_question(question.id) is None


def test_inmemory_user_and_game_roundtrip():
    repository = InMemoryRepository()
    user = repository.save_user(User("ann"))

    game = Game(user.id, default_questions())
    game.play()
    game.submit_answer(0)
    repository.save_game(game)

    loaded = repository.get_game(game.id)
    assert loaded.user_id == user.id
    assert loaded.score == game.score
    assert loaded.state_machine.is_playing() or loaded.state_machine.is_game_over()
    assert repository.list_games(user.id)[0].id == game.id


def test_seed_default_questions_idempotent():
    repository = InMemoryRepository()
    assert seed_default_questions(repository) == 5
    assert seed_default_questions(repository) == 0
    assert len(repository.list_questions()) == 5


def test_sqlite_roundtrip(tmp_path):
    repository = SQLiteRepository(str(tmp_path / "spacefractions.db"))
    try:
        question = repository.save_question(
            Question("What is 1/2 + 1/2?", ["1", "1/2", "2/4", "2"], 0)
        )
        assert repository.get_question(question.id).get_options() == [
            "1",
            "1/2",
            "2/4",
            "2",
        ]

        user = repository.save_user(User("sue"))
        game = Game(user.id, [question])
        game.play()
        game.submit_answer(0)
        repository.save_game(game)

        loaded = repository.get_game(game.id)
        assert loaded.score == game.score
        assert loaded.state_machine.is_game_over()
        assert len(repository.list_games(user.id)) == 1
        assert repository.delete_question(question.id) is True
    finally:
        repository.close()


def test_sqlite_usernames_are_unique(tmp_path):
    repository = SQLiteRepository(str(tmp_path / "users.db"))
    try:
        repository.save_user(User("alice"))
        with pytest.raises(Exception):
            repository.save_user(User("alice"))
    finally:
        repository.close()
