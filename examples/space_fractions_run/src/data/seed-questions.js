'use strict';

// Seed questions used by the in-memory persistence layer and by tests.
const SEED_QUESTIONS = [
  {
    id: 'q-001',
    prompt: 'What is 1/2 + 1/4?',
    options: ['1/6', '2/6', '3/4', '1/8'],
    correctAnswerIndex: 2,
    explanation: '1/2 = 2/4, so 2/4 + 1/4 = 3/4.',
  },
  {
    id: 'q-002',
    prompt: 'What is 2/3 of 12?',
    options: ['8', '6', '4', '9'],
    correctAnswerIndex: 0,
    explanation: '2/3 * 12 = 24/3 = 8.',
  },
  {
    id: 'q-003',
    prompt: 'Which fraction is equivalent to 3/6?',
    options: ['1/3', '1/2', '2/3', '3/4'],
    correctAnswerIndex: 1,
    explanation: '3/6 reduces to 1/2.',
  },
  {
    id: 'q-004',
    prompt: 'What is 3/5 - 1/5?',
    options: ['4/5', '2/5', '1/5', '3/5'],
    correctAnswerIndex: 1,
    explanation: '3/5 - 1/5 = 2/5.',
  },
  {
    id: 'q-005',
    prompt: 'What is 1/3 + 1/6?',
    options: ['2/9', '1/2', '2/6', '3/6'],
    correctAnswerIndex: 1,
    explanation: '1/3 = 2/6, so 2/6 + 1/6 = 3/6 = 1/2.',
  },
];

module.exports = { SEED_QUESTIONS };
