'use strict';

const crypto = require('crypto');
const { Game } = require('../../domain/Game');
const { GameStates, GameStateMachine } = require('../../domain/GameStateMachine');
const { NotFoundError, AuthorizationError, ConflictError, ValidationError } = require('../../errors');
const { getCache } = require('../../infrastructure/cache');
const { getBroker } = require('../../infrastructure/messaging');
const { metrics } = require('../../infrastructure/metrics');

const GAME_CACHE_TTL = 3600;

/**
 * GameComponent service: game logic and user interaction.
 *
 * SequenceDiagram1 flow:
 *   User -> Game: play()
 *   Game -> Question: getPrompt()
 *   Question -> Game: return prompt
 *   Game -> User: display prompt
 *   User -> Game: submit answer
 *   Game -> Question: check answer
 *   Question -> Game: return result
 *   Game -> User: display result
 */
class GameService {
  constructor({ gameRepository, questionService, userService }) {
    this.gameRepository = gameRepository;
    this.questionService = questionService;
    this.userService = userService;
  }

  /** Use Case "Play Game" — starts a new game and returns the first prompt. */
  async play(user) {
    const questions = await this.questionService.listQuestions();
    if (questions.length === 0) throw new ConflictError('No questions are available');

    const game = new Game({
      id: crypto.randomUUID(),
      userId: user.id,
      questionIds: questions.map((q) => q.id),
      state: GameStates.Playing,
    });
    await this.gameRepository.create(game);
    await (await getCache()).set(`game:${game.id}`, game.toJSON(), GAME_CACHE_TTL);
    metrics.inc('game_starts');

    const prompt = await this.questionService.getPrompt(game.currentQuestionId);

    await (await getBroker()).publish('spacefractions.games', 'game.started', {
      gameId: game.id,
      userId: user.id,
    });

    return {
      gameId: game.id,
      state: game.state,
      score: game.score,
      prompt: prompt.prompt,
      totalQuestions: game.totalQuestions,
    };
  }

  /** Use Case "View Score". */
  async viewScore(gameId, user) {
    const game = await this._authorizedGame(gameId, user);
    return {
      gameId: game.id,
      state: game.state,
      score: game.score,
      totalQuestions: game.totalQuestions,
    };
  }

  async getGame(gameId, user) {
    const game = await this._authorizedGame(gameId, user);
    return game.toJSON();
  }

  /** SequenceDiagram1: submit answer -> check answer -> display result. */
  async submitAnswer(gameId, user, answer) {
    const game = await this._authorizedGame(gameId, user);
    if (game.state !== GameStates.Playing) {
      throw new ConflictError(`Cannot submit an answer while the game is ${game.state}`);
    }
    if (answer === undefined || answer === null || answer === '') {
      throw new ValidationError('answer is required');
    }

    const currentQuestionId = game.currentQuestionId;
    if (!currentQuestionId) throw new ConflictError('No current question');

    const result = await this.questionService.checkAnswer(currentQuestionId, answer);
    if (result.correct) game.addPoints(1);

    game.advance();

    let gameOver = false;
    if (game.currentQuestionIndex >= game.totalQuestions) {
      const machine = new GameStateMachine(game.state);
      machine.transition('gameOver');
      game.state = machine.state;
      gameOver = true;
      metrics.inc('game_completions');
      await (await getBroker()).publish('spacefractions.games', 'game.completed', {
        gameId: game.id,
        userId: game.userId,
        score: game.score,
      });
    }

    await this.gameRepository.update(game);
    const cache = await getCache();
    await cache.set(`game:${game.id}`, game.toJSON(), GAME_CACHE_TTL);

    return {
      gameId: game.id,
      state: game.state,
      score: game.score,
      correct: result.correct,
      correctAnswer: result.correctAnswer,
      explanation: result.explanation,
      gameOver,
      remainingQuestions: Math.max(0, game.totalQuestions - game.currentQuestionIndex),
    };
  }

  async pause(gameId, user) {
    const game = await this._authorizedGame(gameId, user);
    const machine = new GameStateMachine(game.state);
    machine.transition('pause');
    game.state = machine.state;
    await this._persist(game);
    return { gameId: game.id, state: game.state };
  }

  async resume(gameId, user) {
    const game = await this._authorizedGame(gameId, user);
    const machine = new GameStateMachine(game.state);
    machine.transition('resume');
    game.state = machine.state;
    await this._persist(game);
    return { gameId: game.id, state: game.state };
  }

  async complete(gameId, user) {
    const game = await this._authorizedGame(gameId, user);
    const machine = new GameStateMachine(game.state);
    machine.transition('gameOver');
    game.state = machine.state;
    await this._persist(game);
    metrics.inc('game_completions');
    return {
      gameId: game.id,
      state: game.state,
      score: game.score,
      totalQuestions: game.totalQuestions,
    };
  }

  async _authorizedGame(gameId, user) {
    const cache = await getCache();
    let game = await cache.get(`game:${gameId}`);
    if (game) return new Game(game);

    const record = await this.gameRepository.findById(gameId);
    if (!record) throw new NotFoundError(`Game ${gameId} not found`);
    game = record;
    if (game.userId !== user.id && user.role !== 'admin') {
      throw new AuthorizationError('You cannot access this game');
    }
    await cache.set(`game:${gameId}`, game.toJSON(), GAME_CACHE_TTL);
    return game;
  }

  async _persist(game) {
    await this.gameRepository.update(game);
    await (await getCache()).set(`game:${game.id}`, game.toJSON(), GAME_CACHE_TTL);
  }
}

module.exports = { GameService };
