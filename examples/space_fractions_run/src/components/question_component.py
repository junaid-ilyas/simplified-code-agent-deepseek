"""QuestionComponent — question management and data persistence."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from domain.models import Question
from storage.repository import InMemoryRepository, Repository


class QuestionComponent:
    """Responsible for question management and data persistence.

    Implements the ``Question`` side of SequenceDiagram1 (``getPrompt()`` /
    ``check answer``) and SequenceDiagram2 (``update()``).
    """

    def __init__(self, repository: Optional[Repository] = None) -> None:
        self.repository: Repository = repository or InMemoryRepository()

    def list_questions(self) -> List[Question]:
        return self.repository.list_questions()

    def get_question(self, question_id: str) -> Optional[Question]:
        return self.repository.get_question(question_id)

    def add_question(
        self, prompt: str, options: List[str], correct_index: int
    ) -> Question:
        question = Question(prompt=prompt, options=options, correct_index=correct_index)
        return self.repository.save_question(question)

    def update_question(
        self,
        question_id: str,
        prompt: Optional[str] = None,
        options: Optional[List[str]] = None,
        correct_index: Optional[int] = None,
    ) -> Question:
        question = self.repository.get_question(question_id)
        if question is None:
            raise KeyError(f"Question {question_id!r} not found")

        if prompt is not None:
            question.prompt = prompt
        if options is not None:
            question.options = list(options)
        if correct_index is not None:
            question.correct_index = int(correct_index)

        if question.correct_index < 0 or question.correct_index >= len(question.options):
            raise ValueError("correct_index must point to a valid option")
        question.updated_at = datetime.now(timezone.utc).isoformat()
        return self.repository.save_question(question)

    def delete_question(self, question_id: str) -> bool:
        return self.repository.delete_question(question_id)

    def check_answer(self, question: Question, answer_index: int) -> bool:
        return question.is_correct(answer_index)
