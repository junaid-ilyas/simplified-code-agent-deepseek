'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');

const { Game, Question, User, Admin, GameStates } = require('../src/domain');

test('Question getPrompt/getOptions and checkAnswer (Class Diagram)', () => {
  const q = new Question({
    id: 'q-1',
    prompt: '1/2 + 1/4?',
    options: ['1/6', '2/6', '3/4'],
    correctAnswerIndex: 2,
    explanation: '2/4 + 1/4 = 3/4',
  });

  assert.equal(q.getPrompt(), '1/2 + 1/4?');
  assert.deepEqual(q.getOptions(), ['1/6', '2/6', '3/4']);
  assert.deepEqual(q.checkAnswer('3/4'), { correct: true, correctAnswer: '3/4', explanation: '2/4 + 1/4 = 3/4' });
  assert.equal(q.checkAnswer('1/6').correct, false);
  assert.equal(q.checkAnswer(2).correct, true);
});

test('Game play/viewScore and progression (Class Diagram)', () => {
  const game = new Game({
    id: 'g-1',
    userId: 'u-1',
    questionIds: ['q-1', 'q-2'],
    state: GameStates.Playing,
  });

  assert.equal(game.viewScore(), 0);
  assert.equal(game.totalQuestions, 2);
  assert.equal(game.currentQuestionId, 'q-1');
  game.play();
  assert.equal(game.state, GameStates.Playing);
  game.addPoints(1);
  assert.equal(game.viewScore(), 1);
  game.advance();
  assert.equal(game.currentQuestionId, 'q-2');
  assert.equal(game.isGameOver(), false);
});

test('User playGame/viewScore and role (Class Diagram)', () => {
  const user = new User({ id: 'u-1', username: 'alice' });
  const game = new Game({ id: 'g-1', userId: 'u-1', questionIds: ['q-1'] });

  user.playGame(game);
  assert.equal(game.state, GameStates.Playing);
  assert.equal(user.viewScore(game), 0);
  assert.equal(user.isAdmin(), false);
});

test('Admin updateQuestions (Class Diagram + SequenceDiagram2)', () => {
  const admin = new Admin({ id: 'a-1', username: 'admin' });
  const q = new Question({ id: 'q-1', prompt: 'x', options: ['a', 'b'], correctAnswerIndex: 0 });
  const result = admin.updateQuestions([q]);
  assert.equal(result.updated, 1);
  assert.deepEqual(result.questions[0].id, 'q-1');
  assert.equal(admin.isAdmin(), true);
});
