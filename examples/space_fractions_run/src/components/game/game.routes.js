'use strict';

const express = require('express');
const { json } = require('../../infrastructure/http');
const { requireAuth } = require('../user/auth.middleware');

const HELP_TEXT = {
  message: 'Welcome to Space Fractions!',
  howToPlay: [
    'Start a game with GET /play.',
    'Read the fraction prompt and choose the correct answer.',
    'Submit your answer with POST /games/{gameId}/answers.',
    'Pause and resume anytime. Finish all questions to view your score.',
  ],
  states: ['Playing', 'Paused', 'GameOver'],
};

/**
 * GameComponent REST routes: /play, /games, /help.
 */
function createGameRoutes(gameService, userService) {
  const router = express.Router();

  router.get('/play', requireAuth(userService), async (req, res, next) => {
    try {
      json(res, 200, await gameService.play(req.user));
    } catch (err) {
      next(err);
    }
  });

  router.get('/help', (req, res) => {
    json(res, 200, HELP_TEXT);
  });

  router.get('/games/:gameId', requireAuth(userService), async (req, res, next) => {
    try {
      json(res, 200, await gameService.getGame(req.params.gameId, req.user));
    } catch (err) {
      next(err);
    }
  });

  router.get('/games/:gameId/score', requireAuth(userService), async (req, res, next) => {
    try {
      json(res, 200, await gameService.viewScore(req.params.gameId, req.user));
    } catch (err) {
      next(err);
    }
  });

  router.post('/games/:gameId/answers', requireAuth(userService), async (req, res, next) => {
    try {
      json(res, 200, await gameService.submitAnswer(req.params.gameId, req.user, (req.body || {}).answer));
    } catch (err) {
      next(err);
    }
  });

  router.post('/games/:gameId/pause', requireAuth(userService), async (req, res, next) => {
    try {
      json(res, 200, await gameService.pause(req.params.gameId, req.user));
    } catch (err) {
      next(err);
    }
  });

  router.post('/games/:gameId/resume', requireAuth(userService), async (req, res, next) => {
    try {
      json(res, 200, await gameService.resume(req.params.gameId, req.user));
    } catch (err) {
      next(err);
    }
  });

  router.post('/games/:gameId/complete', requireAuth(userService), async (req, res, next) => {
    try {
      json(res, 200, await gameService.complete(req.params.gameId, req.user));
    } catch (err) {
      next(err);
    }
  });

  return router;
}

module.exports = { createGameRoutes, HELP_TEXT };
