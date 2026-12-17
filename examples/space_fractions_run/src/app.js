'use strict';

const { createApp, json } = require('./infrastructure/http');
const { createRepositories } = require('./persistence');
const { QuestionService } = require('./components/question');
const { UserService } = require('./components/user');
const { GameService } = require('./components/game');
const { createGameRoutes } = require('./components/game');
const { createQuestionRoutes } = require('./components/question');
const { createUserRoutes } = require('./components/user');
const { createAdminRouter } = require('./components/admin');
const { metrics } = require('./infrastructure/metrics');
const { AppError } = require('./errors');
const logger = require('./infrastructure/logger');

function buildApp() {
  const app = createApp();
  const { gameRepository, questionRepository, userRepository } = createRepositories();

  const questionService = new QuestionService({ questionRepository });
  const userService = new UserService({ userRepository });
  const gameService = new GameService({ gameRepository, questionService, userService });

  app.locals.services = { gameService, questionService, userService };

  app.get('/health', (req, res) => {
    json(res, 200, { status: 'ok', uptimeSeconds: Math.floor(process.uptime()) });
  });

  app.get('/ready', (req, res) => {
    const { config } = require('./config');
    json(res, 200, { status: 'ready', persistence: config.persistence });
  });

  app.get('/metrics', (req, res) => {
    res.type('text/plain').send(metrics.render());
  });

  app.use('/', createGameRoutes(gameService, userService));
  app.use('/questions', createQuestionRoutes(questionService, userService));
  app.use('/auth', createUserRoutes(userService));
  app.use('/admin', createAdminRouter({ questionService, userService }));

  app.use((req, res) => {
    json(res, 404, { error: { code: 'NOT_FOUND', message: `No route for ${req.method} ${req.path}` } });
  });

  // Central error handler.
  // eslint-disable-next-line no-unused-vars
  app.use((err, req, res, next) => {
    const status = err instanceof AppError ? err.status : 500;
    const code = err instanceof AppError ? err.code : 'INTERNAL_ERROR';
    const message = status === 500 ? 'Internal server error' : err.message;
    if (status === 500) logger.error('unhandled_error', { err: err.message, stack: err.stack });
    json(res, status, { error: { code, message } });
  });

  return app;
}

module.exports = { buildApp };
