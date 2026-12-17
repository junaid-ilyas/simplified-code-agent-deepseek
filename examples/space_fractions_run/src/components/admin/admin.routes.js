'use strict';

const express = require('express');
const { createAdminQuestionRoutes } = require('../question/question.routes');
const { createAdminRoutes } = require('../user/user.routes');

/**
 * AdminComponent: aggregates the admin surface for questions and users.
 * Diagram: Admin -> Question: update() (SequenceDiagram2).
 */
function createAdminRouter({ questionService, userService }) {
  const router = express.Router();
  router.use('/questions', createAdminQuestionRoutes(questionService, userService));
  router.use('/', createAdminRoutes(userService));
  return router;
}

module.exports = { createAdminRouter };
