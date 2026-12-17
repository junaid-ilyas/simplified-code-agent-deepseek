'use strict';

const { QuestionRepository } = require('../repository-interfaces');
const { SEED_QUESTIONS } = require('../../data/seed-questions');

class InMemoryQuestionRepository extends QuestionRepository {
  constructor(questions = SEED_QUESTIONS) {
    super();
    this.questions = new Map();
    for (const q of questions) this.questions.set(q.id, q);
  }

  async findAll() {
    return [...this.questions.values()];
  }

  async findById(id) {
    return this.questions.get(id) || null;
  }

  async create(question) {
    if (this.questions.has(question.id)) return null;
    this.questions.set(question.id, question);
    return question;
  }

  async update(question) {
    if (!this.questions.has(question.id)) return null;
    this.questions.set(question.id, question);
    return question;
  }

  async delete(id) {
    return this.questions.delete(id);
  }

  async upsertAll(questions) {
    for (const q of questions) this.questions.set(q.id, q);
    return { updated: questions.length, questionIds: questions.map((q) => q.id) };
  }
}

module.exports = { InMemoryQuestionRepository };
