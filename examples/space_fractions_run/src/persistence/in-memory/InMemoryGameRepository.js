'use strict';

const { GameRepository } = require('../repository-interfaces');

class InMemoryGameRepository extends GameRepository {
  constructor() {
    super();
    this.games = new Map();
  }

  async create(game) {
    this.games.set(game.id, game);
    return game;
  }

  async findById(id) {
    return this.games.get(id) || null;
  }

  async update(game) {
    this.games.set(game.id, game);
    return game;
  }

  async listByUser(userId) {
    return [...this.games.values()].filter((g) => g.userId === userId);
  }
}

module.exports = { InMemoryGameRepository };
