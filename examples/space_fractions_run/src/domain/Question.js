'use strict';

/**
 * Question domain model (Class Diagram: Question).
 */
class Question {
  /**
   * @param {Object} params
   * @param {string} params.id
   * @param {string} params.prompt
   * @param {string[]} params.options
   * @param {number} params.correctAnswerIndex
   * @param {string} [params.explanation]
   */
  constructor({ id, prompt, options = [], correctAnswerIndex = 0, explanation = '' }) {
    this.id = id;
    this.prompt = prompt;
    this.options = options;
    this.correctAnswerIndex = correctAnswerIndex;
    this.explanation = explanation;
  }

  /** Class Diagram: + getPrompt(): string */
  getPrompt() {
    return this.prompt;
  }

  /** Class Diagram: + getOptions(): List<string> */
  getOptions() {
    return this.options.slice();
  }

  /**
   * Sequence Diagram: Game -> Question: check answer.
   * Accepts either the selected option text or a numeric index.
   */
  checkAnswer(answer) {
    let index;
    if (typeof answer === 'number') {
      index = answer;
    } else {
      index = this.options.findIndex((opt) => opt === String(answer));
    }
    const correct = index === this.correctAnswerIndex;
    return {
      correct,
      correctAnswer: this.options[this.correctAnswerIndex],
      explanation: this.explanation,
    };
  }

  toJSON() {
    return {
      id: this.id,
      prompt: this.prompt,
      options: this.options,
      correctAnswerIndex: this.correctAnswerIndex,
      explanation: this.explanation,
    };
  }
}

module.exports = { Question };
