'use strict';

const { GameRepository } = require('../repository-interfaces');
const { getPool } = require('../../db/postgres');
const { Game } = require('../../domain/Game');

class PostgresGameRepository extends GameRepository {
  async create(game) {
    await getPool().query(
      `INSERT INTO games (id, user_id, game_state, score, current_question_index, total_questions, question_ids, created_at)
       VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb, $8)`,
      [
        game.id,
        game.userId,
        game.state,
        game.score,
        game.currentQuestionIndex,
        game.totalQuestions,
        JSON.stringify(game.questionIds),
        game.createdAt,
      ],
    );
    return game;
  }

  async findById(id) {
    const { rows } = await getPool().query('SELECT * FROM games WHERE id = $1', [id]);
    return rows.length ? this._rowToGame(rows[0]) : null;
  }

  async update(game) {
    await getPool().query(
      `UPDATE games
       SET game_state = $2, score = $3, current_question_index = $4, total_questions = $5,
           question_ids = $6::jsonb, updated_at = now()
       WHERE id = $1`,
      [
        game.id,
        game.state,
        game.score,
        game.currentQuestionIndex,
        game.totalQuestions,
        JSON.stringify(game.questionIds),
      ],
    );
    return game;
  }

  async listByUser(userId) {
    const { rows } = await getPool().query('SELECT * FROM games WHERE user_id = $1 ORDER BY created_at', [userId]);
    return rows.map((r) => this._rowToGame(r));
  }

  _rowToGame(row) {
    return new Game({
      id: row.id,
      userId: row.user_id,
      questionIds: row.question_ids,
      state: row.game_state,
      score: row.score,
      currentQuestionIndex: row.current_question_index,
      createdAt: row.created_at,
    });
  }
}

module.exports = { PostgresGameRepository };
