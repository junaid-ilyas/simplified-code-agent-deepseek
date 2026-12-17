"""Unit tests for the domain models (Logic View Class Diagram)."""

from __future__ import annotations

import pytest

from domain.models import (
    Admin,
    Game,
    InvalidTransitionError,
    Question,
    User,
)


def sample_questions():
    return [
        Question("What is 1/2 + 1/4?", ["3/4", "2/6", "1/8", "2/3"], 0),
        Question("Which fraction is equivalent to 2/3?", ["4/6", "3/4", "5/8", "2/6"], 0),
    ]


def test_question_get_prompt_and_options():
    question = Question("What is 1/2 + 1/4?", ["3/4", "2/6"], 0)
    assert question.get_prompt() == "What is 1/2 + 1/4?"
    assert question.get_options() == ["3/4", "2/6"]
    assert question.is_correct(0) is True
    assert question.is_correct(1) is False
    assert question.correct_answer() == "3/4"


def test_question_validation():
    with pytest.raises(ValueError):
        Question("", ["a", "b"], 0)
    with pytest.raises(ValueError):
        Question("prompt", ["only-one-option"], 0)
    with pytest.raises(ValueError):
        Question("prompt", ["a", "b"], 2)
    with pytest.raises(ValueError):
        Question("prompt", ["a", "b"], -1)


def test_question_roundtrip():
    question = Question("Prompt", ["a", "b", "c"], 1)
    assert Question.from_dict(question.to_dict()).to_dict() == question.to_dict()


def test_game_play_and_scoring():
    game = Game("user-1", sample_questions())
    assert game.view_score() == 0
    assert game.total_questions() == 2
    assert game.current_question().get_prompt() == "What is 1/2 + 1/4?"

    game.play()
    assert game.state_machine.is_playing()

    assert game.submit_answer(0) is True
    assert game.view_score() == 10
    assert game.correct_answers == 1
    assert not game.is_finished()

    assert game.submit_answer(1) is False
    assert game.view_score() == 10
    assert game.is_finished()
    assert game.accuracy() == 0.5


def test_game_cannot_answer_before_playing():
    game = Game("user-1", sample_questions())
    with pytest.raises(InvalidTransitionError):
        game.submit_answer(0)


def test_game_requires_questions():
    with pytest.raises(ValueError):
        Game("user-1", [])


def test_game_roundtrip_preserves_state():
    game = Game("user-1", sample_questions())
    game.play()
    game.submit_answer(0)
    restored = Game.from_dict(game.to_dict())
    assert restored.id == game.id
    assert restored.score == game.score
    assert restored.current_index == game.current_index
    assert restored.state_machine.state is game.state_machine.state


def test_user_play_and_view_score():
    user = User("alice")
    game = Game(user.id, sample_questions())
    user.play_game(game)
    assert game.state_machine.is_playing()
    assert user.view_score(game) == 0


def test_admin_update_questions_validates_input():
    admin = Admin("root")
    assert admin.is_admin()
    with pytest.raises(ValueError):
        admin.update_questions(["not-a-question"])
    admin.update_questions(sample_questions())
