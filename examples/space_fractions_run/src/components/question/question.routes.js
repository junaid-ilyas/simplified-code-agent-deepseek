'use strict';

const express = require('express');
const { json } = require('../../infrastructure/http');
const { requireAuth, requireRole } = require('../user/auth.middleware');

/**
 * QuestionComponent REST routes: /questions (read) and /admin/questions (admin).
 */
function createQuestionRoutes(questionService, userService) {
  const router = express.Router();

  router.get('/', requireAuth(userService), async (req, res, next) => {
    try {
      json(res, 200, await questionService.listQuestions());
    } catch (err) {
      next(err);
    }
  });

  router.get('/:questionId', requireAuth(userService), async (req, res, next) => {
    try {
      json(res, 200, await questionService.getQuestion(req.params.questionId));
    } catch (err) {
      next(err);
    }
  });

  return router;
}

function createAdminQuestionRoutes(questionService, userService) {
  const router = express.Router();

  router.post('/', requireAuth(userService), requireRole('admin'), async (req, res, next) => {
    try {
      json(res, 201, await questionService.createQuestion(req.body || {}));
    } catch (err) {
      next(err);
    }
  });

  router.post('/bulk', requireAuth(userService), requireRole('admin'), async (req, res, next) => {
    try {
      const { questions } = req.body || {};
      if (!Array.isArray(questions)) {
        const { ValidationError } = require('../../errors');
        throw new ValidationError('questions array is required');
      }
      json(res, 200, await questionService.bulkUpsert(questions));
    } catch (err) {
      next(err);
    }
  });

  router.put('/:questionId', requireAuth(userService), requireRole('admin'), async (req, res, next) => {
    try {
      json(res, 200, await questionService.updateQuestion(req.params.questionId, req.body || {}));
    } catch (err) {
      next(err);
    }
  });

  router.delete('/:questionId', requireAuth(userService), requireRole('admin'), async (req, res, next) => {
    try {
      json(res, 200, await questionService.deleteQuestion(req.params.questionId));
    } catch (err) {
      next(err);
    }
  });

  return router;
}

module.exports = { createQuestionRoutes, createAdminQuestionRoutes };
