"""AdminComponent — administrator-only question management."""

from __future__ import annotations

from typing import List, Optional

from domain.models import Question
from storage.repository import InMemoryRepository, Repository

from .question_component import QuestionComponent
from .user_component import AuthenticationError, UserComponent


class AdminComponent:
    """Responsible for the ``UpdateQuestions`` use case (SequenceDiagram2).

    Delegates question persistence to :class:`QuestionComponent` and enforces
    administrator authorization via :class:`UserComponent`.
    """

    def __init__(
        self,
        repository: Optional[Repository] = None,
        question_component: Optional[QuestionComponent] = None,
        user_component: Optional[UserComponent] = None,
    ) -> None:
        self.repository: Repository = repository or InMemoryRepository()
        self.question_component = question_component or QuestionComponent(self.repository)
        self.user_component = user_component or UserComponent(self.repository)

    def authenticate(self, username: str, password: str):
        user = self.user_component.authenticate(username, password)
        if not user.is_admin():
            raise AuthenticationError("User is not an administrator")
        return user

    def update_questions(self, questions: List[Question]) -> int:
        """Persist a batch of questions (Admin.updateQuestions flow)."""
        saved = 0
        for question in questions:
            self.repository.save_question(question)
            saved += 1
        return saved

    def add_question(
        self, prompt: str, options: List[str], correct_index: int
    ) -> Question:
        return self.question_component.add_question(prompt, options, correct_index)

    def update_question(
        self,
        question_id: str,
        prompt: Optional[str] = None,
        options: Optional[List[str]] = None,
        correct_index: Optional[int] = None,
    ) -> Question:
        return self.question_component.update_question(
            question_id, prompt=prompt, options=options, correct_index=correct_index
        )

    def delete_question(self, question_id: str) -> bool:
        return self.question_component.delete_question(question_id)

    def list_questions(self) -> List[Question]:
        return self.question_component.list_questions()

    def list_users(self):
        return self.user_component.list_users()
