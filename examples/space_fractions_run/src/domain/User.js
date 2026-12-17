'use strict';

const { Game } = require('./Game');
const { GameStates } = require('./GameStateMachine');

/**
 * User domain model (Class Diagram: User).
 */
class User {
  /**
   * @param {Object} params
   * @param {string} params.id
   * @param {string} params.username
   * @param {string} [params.role]
   */
  constructor({ id, username, role = 'user' }) {
    this.id = id;
    this.username = username;
    this.role = role;
  }

  /** Class Diagram: + playGame(game: Game): void */
  playGame(game) {
    game.play();
  }

  /** Class Diagram: + viewScore(game: Game): int */
  viewScore(game) {
    return game.viewScore();
  }

  isAdmin() {
    return this.role === 'admin';
  }

  toJSON() {
    return { id: this.id, username: this.username, role: this.role };
  }
}

// Expose the Game constructor for tests/consumers that want a pure in-process model.
User.Game = Game;
User.GameStates = GameStates;

module.exports = { User };
