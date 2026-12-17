'use strict';

const { InvalidTransitionError } = require('../errors');

const GameStates = Object.freeze({
  Playing: 'Playing',
  Paused: 'Paused',
  GameOver: 'GameOver',
});

/**
 * Explicit game state machine (State Diagram):
 *   [*] --> Playing
 *   Playing --> Paused : pause()
 *   Paused --> Playing : resume()
 *   Playing --> GameOver : gameOver()
 */
class GameStateMachine {
  constructor(initialState = GameStates.Playing) {
    this.state = initialState;
  }

  transition(event) {
    const next = this._nextState(this.state, event);
    this.state = next;
    return next;
  }

  _nextState(current, event) {
    if (event === 'pause') {
      if (current === GameStates.Playing) return GameStates.Paused;
      throw new InvalidTransitionError(`Cannot pause from ${current}`);
    }
    if (event === 'resume') {
      if (current === GameStates.Paused) return GameStates.Playing;
      throw new InvalidTransitionError(`Cannot resume from ${current}`);
    }
    if (event === 'gameOver') {
      if (current === GameStates.Playing) return GameStates.GameOver;
      throw new InvalidTransitionError(`Cannot end game from ${current}`);
    }
    throw new InvalidTransitionError(`Unknown event ${event}`);
  }

  can(event) {
    try {
      this._nextState(this.state, event);
      return true;
    } catch {
      return false;
    }
  }
}

module.exports = { GameStates, GameStateMachine };
