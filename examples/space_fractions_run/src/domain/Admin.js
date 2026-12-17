'use strict';

const { User } = require('./User');

/**
 * Admin domain model (Class Diagram: Admin).
 * Extends User with question-management behavior.
 */
class Admin extends User {
  constructor({ id, username, role = 'admin' }) {
    super({ id, username, role });
  }

  /**
   * Class Diagram: + updateQuestions(questions: List<Question>): void.
   * Returns a normalized update descriptor for the QuestionComponent.
   */
  updateQuestions(questions) {
    return {
      updated: questions.length,
      questions: questions.map((q) => q.toJSON()),
    };
  }
}

module.exports = { Admin };
