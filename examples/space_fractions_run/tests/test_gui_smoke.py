"""Headless GUI smoke tests.

The pure feedback helpers are tested without a display.  The full Tkinter app
is exercised only when a display server is available; otherwise that test is
skipped automatically (which keeps CI green in headless containers).
"""

from __future__ import annotations

import pytest

from domain.models import Question
from ui.feedback import build_feedback, ending_feedback, parse_options


def test_build_feedback_for_correct_and_incorrect():
    question = Question("What is 1/2 + 1/4?", ["3/4", "2/6"], 0)
    assert "Correct" in build_feedback(True)
    assert "3/4" in build_feedback(False, question)
    assert "Not quite" in build_feedback(False)


def test_ending_feedback_bands():
    assert "master" in ending_feedback(1.0)
    assert "stars" in ending_feedback(0.85)
    assert "Good effort" in ending_feedback(0.6)
    assert "stronger" in ending_feedback(0.2)


def test_parse_options():
    assert parse_options("1/2, 1/4, 1/8") == ["1/2", "1/4", "1/8"]
    assert parse_options("  a ,, b ") == ["a", "b"]


def test_tkinter_app_smoke():
    tk = pytest.importorskip("tkinter")
    try:
        root = tk.Tk()
    except tk.TclError as exc:  # pragma: no cover - depends on CI display
        pytest.skip(f"Display unavailable: {exc}")

    from storage.repository import InMemoryRepository
    from ui.app import SpaceFractionsApp

    app = SpaceFractionsApp(root, repository=InMemoryRepository())
    root.update_idletasks()

    assert len(app.question_component.list_questions()) == 5
    assert app.user_component.get_by_username("admin") is not None

    app._show_main_menu()
    root.update_idletasks()

    root.destroy()
