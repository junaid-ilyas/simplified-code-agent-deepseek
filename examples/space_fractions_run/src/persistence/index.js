'use strict';

const { config } = require('../config');
const { InMemoryGameRepository, InMemoryQuestionRepository, InMemoryUserRepository } = require('./in-memory');
const { PostgresGameRepository, PostgresQuestionRepository, PostgresUserRepository } = require('./postgres');
const { metrics } = require('../infrastructure/metrics');

/**
 * Repository factory selected by PERSISTENCE env var.
 *   memory   -> in-process repositories (no external services required)
 *   postgres -> PostgreSQL repositories
 */
function createRepositories() {
  if (config.persistence === 'postgres') {
    return {
      gameRepository: new PostgresGameRepository(),
      questionRepository: new PostgresQuestionRepository(),
      userRepository: new PostgresUserRepository(),
    };
  }

  metrics.inc('persistence_mode', { mode: 'memory' });
  return {
    gameRepository: new InMemoryGameRepository(),
    questionRepository: new InMemoryQuestionRepository(),
    userRepository: new InMemoryUserRepository(),
  };
}

module.exports = { createRepositories };
