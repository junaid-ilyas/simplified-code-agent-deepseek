"""GameComponent — game logic and user interaction."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from domain.models import Game, GameState, Question, User
from storage.repository import InMemoryRepository, Repository

from .question_component import QuestionComponent


class GameComponent:
    """Responsible for game logic and user interaction.

    Implements SequenceDiagram1 / CollaborationDiagram1::

        User -> Game: play()
        Game -> Question: getPrompt()
        Question -> Game: return prompt
        Game -> User: display prompt
        User -> Game: submit answer
        Game -> Question: check answer
        Question -> Game: return result
        Game -> User: display result
    """

    def __init__(
        self,
        repository: Optional[Repository] = None,
        question_component: Optional[QuestionComponent] = None,
    ) -> None:
        self.repository: Repository = repository or InMemoryRepository()
        self.question_component = question_component or QuestionComponent(self.repository)
        self.active_game: Optional[Game] = None

    def start_game(self, user: User, questions: Optional[List[Question]] = None) -> Game:
        if questions is None:
            questions = self.question_component.list_questions()
        questions = list(questions)
        if not questions:
            raise ValueError("No questions are available to play")

        game = Game(user_id=user.id, questions=questions)
        game.play()
        self.repository.save_game(game)
        self.active_game = game
        return game

    def current_question(self, game: Optional[Game] = None) -> Optional[Question]:
        game = game or self.active_game
        if game is None:
            raise ValueError("No active game")
        return game.current_question()

    def submit_answer(self, answer_index: int, game: Optional[Game] = None) -> Dict[str, Any]:
        game = game or self.active_game
        if game is None:
            raise ValueError("No active game")
        correct = game.submit_answer(answer_index)
        self.repository.save_game(game)
        return {
            "correct": correct,
            "score": game.view_score(),
            "finished": game.is_finished(),
        }

    def pause(self, game: Optional[Game] = None) -> None:
        game = game or self.active_game
        if game is None:
            raise ValueError("No active game")
        game.state_machine.pause()
        self.repository.save_game(game)

    def resume(self, game: Optional[Game] = None) -> None:
        game = game or self.active_game
        if game is None:
            raise ValueError("No active game")
        game.state_machine.resume()
        self.repository.save_game(game)

    def end_game(self, game: Optional[Game] = None) -> Dict[str, Any]:
        game = game or self.active_game
        if game is None:
            raise ValueError("No active game")
        if game.state_machine.state is GameState.PAUSED:
            game.state_machine.resume()
        game.state_machine.game_over()
        self.repository.save_game(game)
        return self.summary(game)

    def view_score(self, game: Optional[Game] = None) -> int:
        game = game or self.active_game
        if game is None:
            raise ValueError("No active game")
        return game.view_score()

    def summary(self, game: Optional[Game] = None) -> Dict[str, Any]:
        game = game or self.active_game
        if game is None:
            raise ValueError("No active game")
        return {
            "game_id": game.id,
            "user_id": game.user_id,
            "score": game.view_score(),
            "total_questions": game.total_questions(),
            "correct_answers": game.correct_answers,
            "accuracy": round(game.accuracy(), 4),
            "state": game.state_machine.state.value if game.state_machine.state else None,
        }

    def history(self, user_id: Optional[str] = None) -> List[Game]:
        return self.repository.list_games(user_id)
