"""Pure, headless-testable UI helpers for Space Fractions.

These functions contain no Tkinter imports so they can be exercised in CI
without a display server.
"""

from __future__ import annotations

from typing import List, Optional

from domain.models import Question


def build_feedback(correct: bool, question: Optional[Question] = None) -> str:
    """Return instant feedback text for a submitted answer."""
    if correct:
        return "Correct! 🚀 +10 points"
    if question is not None:
        return f"Not quite — the correct answer was {question.correct_answer()}."
    return "Not quite — try the next one!"


def ending_feedback(accuracy: float) -> str:
    """Encouraging feedback for the Ending Scene."""
    if accuracy >= 0.9:
        return "Outstanding, Space Cadet! You're a fraction master!"
    if accuracy >= 0.7:
        return "Great job! Keep practicing to reach the stars!"
    if accuracy >= 0.5:
        return "Good effort! Review fractions and try again."
    return "Keep going — every mission makes you stronger!"


def parse_options(text: str) -> List[str]:
    """Split a comma-separated options string into a clean list."""
    return [part.strip() for part in text.split(",") if part.strip()]
