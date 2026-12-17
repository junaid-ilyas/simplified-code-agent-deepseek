'use strict';

const { UserRepository } = require('../repository-interfaces');

class InMemoryUserRepository extends UserRepository {
  constructor() {
    super();
    this.users = new Map();
  }

  async create(user) {
    this.users.set(user.id, user);
    return user;
  }

  async findById(id) {
    return this.users.get(id) || null;
  }

  async findByUsername(username) {
    return [...this.users.values()].find((u) => u.username === username) || null;
  }

  async listAll() {
    return [...this.users.values()];
  }
}

module.exports = { InMemoryUserRepository };
