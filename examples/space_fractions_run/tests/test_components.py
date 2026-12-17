"""Component tests covering the four components and both sequence flows."""

from __future__ import annotations

import pytest

from components.game_component import GameComponent
from components.question_component import QuestionComponent
from components.user_component import AuthenticationError, UsernameTakenError
from domain.models import Question
from storage.repository import InMemoryRepository


# --------------------------------------------------------------- GameComponent
def test_game_component_play_sequence(game_component, player):
    """SequenceDiagram1: User -> Game -> Question -> Game -> User."""
    game = game_component.start_game(player)
    assert game.state_machine.is_playing()

    question = game_component.current_question(game)
    assert question is not None
    assert question.get_prompt()  # Game displays the prompt

    result = game_component.submit_answer(question.correct_index, game)
    assert result["correct"] is True
    assert result["score"] == 10
    assert result["finished"] is False


def test_game_component_full_flow(game_component, player):
    game = game_component.start_game(player)
    total = game.total_questions()
    while not game.is_finished():
        question = game_component.current_question(game)
        game_component.submit_answer(question.correct_index, game)

    summary = game_component.summary(game)
    assert summary["correct_answers"] == total
    assert summary["accuracy"] == 1.0
    assert summary["score"] == total * 10
    assert summary["state"] == "GameOver"


def test_game_component_pause_resume_and_end(game_component, player):
    game = game_component.start_game(player)

    game_component.pause(game)
    assert game.state_machine.is_paused()

    game_component.resume(game)
    assert game.state_machine.is_playing()

    summary = game_component.end_game(game)
    assert game.state_machine.is_game_over()
    assert summary["state"] == "GameOver"


def test_game_component_can_end_from_paused(game_component, player):
    game = game_component.start_game(player)
    game_component.pause(game)
    summary = game_component.end_game(game)
    assert game.state_machine.is_game_over()
    assert summary["state"] == "GameOver"


def test_game_component_history(game_component, player):
    game_component.start_game(player)
    history = game_component.history(player.id)
    assert any(entry.user_id == player.id for entry in history)


def test_game_component_requires_questions(player):
    repository = InMemoryRepository()
    component = GameComponent(repository, QuestionComponent(repository))
    with pytest.raises(ValueError):
        component.start_game(player)


# --------------------------------------------------------- QuestionComponent
def test_question_component_crud(question_component):
    question = question_component.add_question(
        "What is 1/3 + 1/3?", ["2/3", "1/3", "1/6", "2/6"], 0
    )
    assert question_component.get_question(question.id).get_prompt() == "What is 1/3 + 1/3?"

    updated = question_component.update_question(
        question.id, prompt="What is 1/3 + 2/3?", correct_index=1
    )
    assert updated.get_prompt() == "What is 1/3 + 2/3?"
    assert updated.correct_index == 1
    assert question_component.check_answer(updated, 1) is True
    assert question_component.check_answer(updated, 0) is False

    assert question_component.delete_question(question.id) is True
    assert question_component.get_question(question.id) is None


def test_question_component_update_missing_raises(question_component):
    with pytest.raises(KeyError):
        question_component.update_question("missing-id", prompt="new")


def test_question_component_seeded_defaults(question_component):
    questions = question_component.list_questions()
    assert len(questions) == 5
    assert all(isinstance(q, Question) for q in questions)


# -------------------------------------------------------------- UserComponent
def test_user_register_and_authenticate(user_component):
    user = user_component.register("bob", "s3cret!")
    assert user.password_hash != "s3cret!"
    authenticated = user_component.authenticate("bob", "s3cret!")
    assert authenticated.id == user.id


def test_user_register_duplicate_username(user_component):
    user_component.register("carol", "pass1")
    with pytest.raises(UsernameTakenError):
        user_component.register("carol", "pass2")


def test_user_authenticate_wrong_password(user_component):
    user_component.register("dave", "pass1")
    with pytest.raises(AuthenticationError):
        user_component.authenticate("dave", "wrong")


def test_user_get_or_create_guest(user_component):
    guest = user_component.get_or_create("Player")
    assert guest.username == "Player"
    same = user_component.get_or_create("Player")
    assert same.id == guest.id


def test_user_get_or_create_with_password(user_component):
    user = user_component.get_or_create("erin", "pass123")
    assert user_component.authenticate("erin", "pass123").id == user.id


# -------------------------------------------------------------- AdminComponent
def test_admin_authenticate(admin_component, user_component):
    user_component.register("boss", "adminpass", role="admin")
    admin = admin_component.authenticate("boss", "adminpass")
    assert admin.is_admin()


def test_admin_rejects_non_admin(admin_component, user_component):
    user_component.register("normal", "pass123")
    with pytest.raises(AuthenticationError):
        admin_component.authenticate("normal", "pass123")


def test_admin_update_questions_batch(admin_component):
    """SequenceDiagram2: Admin -> Question: update(); Question -> Admin: success."""
    questions = [
        Question("Q1", ["a", "b"], 0),
        Question("Q2", ["c", "d"], 1),
    ]
    assert admin_component.update_questions(questions) == 2
    persisted_ids = {q.id for q in admin_component.list_questions()}
    assert questions[0].id in persisted_ids
    assert questions[1].id in persisted_ids


def test_admin_crud(admin_component):
    question = admin_component.add_question(
        "What is 1/4 + 1/4?", ["1/2", "1/4", "1/8", "2/8"], 0
    )
    updated = admin_component.update_question(
        question.id, prompt="What is 1/4 + 3/4?", correct_index=0
    )
    assert updated.get_prompt() == "What is 1/4 + 3/4?"
    assert admin_component.delete_question(question.id) is True
