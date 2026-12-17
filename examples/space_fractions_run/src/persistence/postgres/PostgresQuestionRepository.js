'use strict';

const { QuestionRepository } = require('../repository-interfaces');
const { getPool } = require('../../db/postgres');
const { Question } = require('../../domain/Question');

class PostgresQuestionRepository extends QuestionRepository {
  async findAll() {
    const { rows } = await getPool().query('SELECT * FROM questions ORDER BY id');
    return rows.map((r) => this._rowToQuestion(r));
  }

  async findById(id) {
    const { rows } = await getPool().query('SELECT * FROM questions WHERE id = $1', [id]);
    return rows.length ? this._rowToQuestion(rows[0]) : null;
  }

  async create(question) {
    await getPool().query(
      `INSERT INTO questions (id, prompt, options, correct_answer_index, explanation)
       VALUES ($1, $2, $3::jsonb, $4, $5)`,
      [question.id, question.prompt, JSON.stringify(question.options), question.correctAnswerIndex, question.explanation],
    );
    return question;
  }

  async update(question) {
    const { rowCount } = await getPool().query(
      `UPDATE questions SET prompt = $2, options = $3::jsonb, correct_answer_index = $4,
       explanation = $5, updated_at = now() WHERE id = $1`,
      [question.id, question.prompt, JSON.stringify(question.options), question.correctAnswerIndex, question.explanation],
    );
    return rowCount ? question : null;
  }

  async delete(id) {
    const { rowCount } = await getPool().query('DELETE FROM questions WHERE id = $1', [id]);
    return rowCount > 0;
  }

  async upsertAll(questions) {
    const ids = [];
    for (const q of questions) {
      await getPool().query(
        `INSERT INTO questions (id, prompt, options, correct_answer_index, explanation)
         VALUES ($1, $2, $3::jsonb, $4, $5)
         ON CONFLICT (id) DO UPDATE
           SET prompt = EXCLUDED.prompt, options = EXCLUDED.options,
               correct_answer_index = EXCLUDED.correct_answer_index,
               explanation = EXCLUDED.explanation, updated_at = now()`,
        [q.id, q.prompt, JSON.stringify(q.options), q.correctAnswerIndex, q.explanation],
      );
      ids.push(q.id);
    }
    return { updated: questions.length, questionIds: ids };
  }

  _rowToQuestion(row) {
    return new Question({
      id: row.id,
      prompt: row.prompt,
      options: row.options,
      correctAnswerIndex: row.correct_answer_index,
      explanation: row.explanation,
    });
  }
}

module.exports = { PostgresQuestionRepository };
