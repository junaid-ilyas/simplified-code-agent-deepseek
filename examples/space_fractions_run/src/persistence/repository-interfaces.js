'use strict';

/**
 * Persistence repository contracts. Each backend (in-memory, postgres)
 * implements these interfaces so tests and local runs need no external services.
 */
class GameRepository {
  async create(game) { throw new Error('Not implemented'); }
  async findById(id) { throw new Error('Not implemented'); }
  async update(game) { throw new Error('Not implemented'); }
  async listByUser(userId) { throw new Error('Not implemented'); }
}

class QuestionRepository {
  async findAll() { throw new Error('Not implemented'); }
  async findById(id) { throw new Error('Not implemented'); }
  async create(question) { throw new Error('Not implemented'); }
  async update(question) { throw new Error('Not implemented'); }
  async delete(id) { throw new Error('Not implemented'); }
  async upsertAll(questions) { throw new Error('Not implemented'); }
}

class UserRepository {
  async create(user) { throw new Error('Not implemented'); }
  async findById(id) { throw new Error('Not implemented'); }
  async findByUsername(username) { throw new Error('Not implemented'); }
  async listAll() { throw new Error('Not implemented'); }
}

module.exports = { GameRepository, QuestionRepository, UserRepository };
