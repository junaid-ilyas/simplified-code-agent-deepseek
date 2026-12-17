'use strict';

const { QuestionService } = require('./question.service');
const { createQuestionRoutes, createAdminQuestionRoutes } = require('./question.routes');

module.exports = { QuestionService, createQuestionRoutes, createAdminQuestionRoutes };
