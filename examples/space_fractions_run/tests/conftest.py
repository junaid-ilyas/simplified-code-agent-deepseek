"""Shared pytest fixtures for the Space Fractions test suite."""

from __future__ import annotations

import pytest

from components.admin_component import AdminComponent
from components.game_component import GameComponent
from components.question_component import QuestionComponent
from components.user_component import UserComponent
from storage.repository import InMemoryRepository, seed_default_questions


@pytest.fixture
def repository():
    repo = InMemoryRepository()
    seed_default_questions(repo)
    return repo


@pytest.fixture
def question_component(repository):
    return QuestionComponent(repository)


@pytest.fixture
def user_component(repository):
    return UserComponent(repository)


@pytest.fixture
def admin_component(repository):
    return AdminComponent(repository)


@pytest.fixture
def game_component(repository):
    return GameComponent(repository)


@pytest.fixture
def player(user_component):
    return user_component.register("player1", "secret123")
