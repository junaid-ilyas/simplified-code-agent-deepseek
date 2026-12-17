'use strict';

const crypto = require('crypto');
const { Question } = require('../../domain/Question');
const { NotFoundError, ValidationError } = require('../../errors');
const { getCache } = require('../../infrastructure/cache');
const { getBroker } = require('../../infrastructure/messaging');
const { metrics } = require('../../infrastructure/metrics');

const QUESTION_CACHE_TTL = 300;

/**
 * QuestionComponent service: question management and data persistence.
 * Sequence Diagram 1: Game -> Question: getPrompt(); Game -> Question: check answer().
 * Sequence Diagram 2: Admin -> Question: update().
 */
class QuestionService {
  constructor({ questionRepository }) {
    this.questionRepository = questionRepository;
  }

  async listQuestions() {
    const cached = await (await getCache()).get('questions:list');
    if (cached) return cached;
    const records = await this.questionRepository.findAll();
    const questions = records.map((r) => (r instanceof Question ? r : new Question(r)).toJSON());
    await (await getCache()).set('questions:list', questions, QUESTION_CACHE_TTL);
    return questions;
  }

  async getQuestion(id) {
    const cache = await getCache();
    const cached = await cache.get(`question:${id}`);
    if (cached) return cached;
    const record = await this.questionRepository.findById(id);
    if (!record) throw new NotFoundError(`Question ${id} not found`);
    const question = record instanceof Question ? record : new Question(record);
    await cache.set(`question:${id}`, question.toJSON(), QUESTION_CACHE_TTL);
    return question.toJSON();
  }

  async getPrompt(id) {
    const question = await this.getQuestion(id);
    return { questionId: question.id, prompt: question.prompt, options: question.options };
  }

  async checkAnswer(id, answer) {
    const question = await this.getQuestion(id);
    const model = new Question(question);
    const result = model.checkAnswer(answer);
    metrics.inc('answers_submitted');
    if (result.correct) metrics.inc('answer_correct');
    return result;
  }

  async createQuestion(input) {
    const question = this._normalize(input);
    const created = await this.questionRepository.create(question);
    if (!created) throw new ValidationError(`Question ${question.id} already exists`);
    await (await getCache()).del('questions:list');
    return created.toJSON();
  }

  async updateQuestion(id, input) {
    const question = this._normalize(input, id);
    const updated = await this.questionRepository.update(question);
    if (!updated) throw new NotFoundError(`Question ${id} not found`);
    const cache = await getCache();
    await cache.del('questions:list');
    await cache.del(`question:${id}`);
    return updated.toJSON();
  }

  async deleteQuestion(id) {
    const deleted = await this.questionRepository.delete(id);
    if (!deleted) throw new NotFoundError(`Question ${id} not found`);
    const cache = await getCache();
    await cache.del('questions:list');
    await cache.del(`question:${id}`);
    return { deleted: true, questionId: id };
  }

  async bulkUpsert(inputs) {
    const questions = inputs.map((input) => this._normalize(input));
    const result = await this.questionRepository.upsertAll(questions);
    const cache = await getCache();
    await cache.del('questions:list');
    await Promise.all(questions.map((q) => cache.del(`question:${q.id}`)));

    // Publish an event for observability / future async consumers (RabbitMQ).
    await (await getBroker()).publish('spacefractions.questions', 'questions.updated', {
      updated: result.updated,
      questionIds: result.questionIds,
    });
    return result;
  }

  _normalize(input, forceId = null) {
    const id = forceId || input.id || `q-${crypto.randomUUID()}`;
    const options = Array.isArray(input.options) ? input.options : [];
    const correctAnswerIndex = Number(input.correctAnswerIndex);
    if (!input.prompt || options.length < 2) {
      throw new ValidationError('prompt and at least 2 options are required');
    }
    if (!Number.isInteger(correctAnswerIndex) || correctAnswerIndex < 0 || correctAnswerIndex >= options.length) {
      throw new ValidationError('correctAnswerIndex must be a valid option index');
    }
    return new Question({
      id,
      prompt: input.prompt,
      options,
      correctAnswerIndex,
      explanation: input.explanation || '',
    });
  }
}

module.exports = { QuestionService };
