"""Unit tests for the explicit GameStateMachine (Logic View State Diagram)."""

from __future__ import annotations

import pytest

from domain.models import GameState, GameStateMachine, InvalidTransitionError


def test_initial_state_is_none():
    machine = GameStateMachine()
    assert machine.state is None


def test_happy_path_transitions():
    machine = GameStateMachine()
    machine.start()
    assert machine.state is GameState.PLAYING
    assert machine.is_playing()

    machine.pause()
    assert machine.state is GameState.PAUSED
    assert machine.is_paused()

    machine.resume()
    assert machine.state is GameState.PLAYING

    machine.game_over()
    assert machine.state is GameState.GAME_OVER
    assert machine.is_game_over()


@pytest.mark.parametrize(
    "action",
    [
        lambda sm: sm.pause(),
        lambda sm: sm.resume(),
        lambda sm: sm.game_over(),
    ],
)
def test_cannot_transition_from_unstarted(action):
    machine = GameStateMachine()
    with pytest.raises(InvalidTransitionError):
        action(machine)


def test_cannot_start_twice():
    machine = GameStateMachine()
    machine.start()
    with pytest.raises(InvalidTransitionError):
        machine.start()


def test_cannot_game_over_from_paused():
    machine = GameStateMachine()
    machine.start()
    machine.pause()
    with pytest.raises(InvalidTransitionError):
        machine.game_over()


def test_cannot_pause_from_game_over():
    machine = GameStateMachine()
    machine.start()
    machine.game_over()
    with pytest.raises(InvalidTransitionError):
        machine.pause()


def test_restore_from_persisted_value():
    machine = GameStateMachine()
    machine.restore("Paused")
    assert machine.state is GameState.PAUSED
