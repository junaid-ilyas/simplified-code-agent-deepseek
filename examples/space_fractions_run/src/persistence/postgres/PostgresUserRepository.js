'use strict';

const { UserRepository } = require('../repository-interfaces');
const { getPool } = require('../../db/postgres');

class PostgresUserRepository extends UserRepository {
  async create(user) {
    await getPool().query(
      'INSERT INTO users (id, username, password_hash, role) VALUES ($1, $2, $3, $4)',
      [user.id, user.username, user.passwordHash, user.role],
    );
    return user;
  }

  async findById(id) {
    const { rows } = await getPool().query('SELECT * FROM users WHERE id = $1', [id]);
    return rows.length ? this._rowToUser(rows[0]) : null;
  }

  async findByUsername(username) {
    const { rows } = await getPool().query('SELECT * FROM users WHERE username = $1', [username]);
    return rows.length ? this._rowToUser(rows[0]) : null;
  }

  async listAll() {
    const { rows } = await getPool().query('SELECT * FROM users ORDER BY username');
    return rows.map((r) => this._rowToUser(r));
  }

  _rowToUser(row) {
    return {
      id: row.id,
      username: row.username,
      passwordHash: row.password_hash,
      role: row.role,
    };
  }
}

module.exports = { PostgresUserRepository };
