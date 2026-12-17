'use strict';

const { GameStates } = require('./GameStateMachine');

/**
 * Game domain model (Class Diagram: Game).
 * Owns the game state data, score, and question progression.
 */
class Game {
  /**
   * @param {Object} params
   * @param {string} params.id
   * @param {string} params.userId
   * @param {string[]} [params.questionIds]
   * @param {string} [params.state]
   * @param {number} [params.score]
   * @param {number} [params.currentQuestionIndex]
   * @param {Date|string} [params.createdAt]
   */
  constructor({ id, userId, questionIds = [], state = GameStates.Playing, score = 0, currentQuestionIndex = 0, createdAt = new Date() }) {
    this.id = id;
    this.userId = userId;
    this.questionIds = questionIds;
    this.state = state;
    this.score = score;
    this.currentQuestionIndex = currentQuestionIndex;
    this.createdAt = createdAt instanceof Date ? createdAt : new Date(createdAt);
  }

  /** Class Diagram: + play(): void */
  play() {
    this.state = GameStates.Playing;
  }

  /** Class Diagram: + viewScore(): int */
  viewScore() {
    return this.score;
  }

  get totalQuestions() {
    return this.questionIds.length;
  }

  get currentQuestionId() {
    return this.questionIds[this.currentQuestionIndex] || null;
  }

  advance() {
    this.currentQuestionIndex += 1;
  }

  addPoints(points) {
    this.score += points;
  }

  isGameOver() {
    return this.state === GameStates.GameOver;
  }

  toJSON() {
    return {
      id: this.id,
      userId: this.userId,
      state: this.state,
      score: this.score,
      currentQuestionIndex: this.currentQuestionIndex,
      totalQuestions: this.totalQuestions,
      questionIds: this.questionIds,
      createdAt: this.createdAt.toISOString(),
    };
  }
}

module.exports = { Game };
