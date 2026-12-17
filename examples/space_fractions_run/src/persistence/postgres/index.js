'use strict';

const { PostgresGameRepository } = require('./PostgresGameRepository');
const { PostgresQuestionRepository } = require('./PostgresQuestionRepository');
const { PostgresUserRepository } = require('./PostgresUserRepository');

module.exports = {
  PostgresGameRepository,
  PostgresQuestionRepository,
  PostgresUserRepository,
};
