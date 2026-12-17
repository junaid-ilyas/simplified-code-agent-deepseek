'use strict';

const crypto = require('crypto');
const { User } = require('../../domain/User');
const { ConflictError, AuthenticationError } = require('../../errors');
const { hashPassword, verifyPassword, signToken } = require('../../infrastructure/security');

/**
 * UserComponent service: user authentication and authorization.
 */
class UserService {
  constructor({ userRepository }) {
    this.userRepository = userRepository;
  }

  async register({ username, password }) {
    const existing = await this.userRepository.findByUsername(username);
    if (existing) throw new ConflictError('Username already exists');
    const record = {
      id: crypto.randomUUID(),
      username,
      passwordHash: hashPassword(password),
      role: 'user',
    };
    await this.userRepository.create(record);
    const user = new User({ id: record.id, username: record.username, role: record.role });
    return { user: user.toJSON(), token: signToken({ sub: record.id, username, role: record.role }) };
  }

  async login({ username, password }) {
    const record = await this.userRepository.findByUsername(username);
    if (!record || !verifyPassword(password, record.passwordHash)) {
      throw new AuthenticationError('Invalid username or password');
    }
    const user = new User({ id: record.id, username: record.username, role: record.role });
    return { user: user.toJSON(), token: signToken({ sub: record.id, username, role: record.role }) };
  }

  async authenticate(token) {
    const { verifyToken } = require('../../infrastructure/security');
    const payload = verifyToken(token);
    if (!payload) throw new AuthenticationError('Invalid or expired token');
    const record = await this.userRepository.findById(payload.sub);
    if (!record) throw new AuthenticationError('User no longer exists');
    return new User({ id: record.id, username: record.username, role: record.role });
  }

  async findById(id) {
    const record = await this.userRepository.findById(id);
    return record ? new User({ id: record.id, username: record.username, role: record.role }) : null;
  }

  async listAll() {
    const records = await this.userRepository.listAll();
    return records.map((r) => new User({ id: r.id, username: r.username, role: r.role }));
  }
}

module.exports = { UserService };
