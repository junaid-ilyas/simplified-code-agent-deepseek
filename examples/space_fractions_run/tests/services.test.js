'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');

const { InMemoryGameRepository, InMemoryQuestionRepository, InMemoryUserRepository } = require('../src/persistence/in-memory');
const { QuestionService } = require('../src/components/question');
const { UserService } = require('../src/components/user');
const { GameService } = require('../src/components/game');
const { GameStates } = require('../src/domain');
const { User } = require('../src/domain/User');

function buildServices() {
  const questionRepository = new InMemoryQuestionRepository();
  const userRepository = new InMemoryUserRepository();
  const gameRepository = new InMemoryGameRepository();
  const questionService = new QuestionService({ questionRepository });
  const userService = new UserService({ userRepository });
  const gameService = new GameService({ gameRepository, questionService, userService });
  return { questionService, userService, gameService };
}

test('QuestionService getPrompt/checkAnswer follows SequenceDiagram1', async () => {
  const { questionService } = buildServices();
  const questions = await questionService.listQuestions();
  assert.ok(questions.length >= 5);
  const prompt = await questionService.getPrompt(questions[0].id);
  assert.ok(prompt.prompt);
  assert.ok(Array.isArray(prompt.options));
  const result = await questionService.checkAnswer(questions[0].id, questions[0].options[questions[0].correctAnswerIndex]);
  assert.equal(result.correct, true);
});

test('QuestionService admin update flow follows SequenceDiagram2', async () => {
  const { questionService } = buildServices();
  const created = await questionService.createQuestion({
    prompt: 'What is 1/2 of 8?',
    options: ['2', '4', '8'],
    correctAnswerIndex: 1,
  });
  assert.ok(created.id);
  const updated = await questionService.updateQuestion(created.id, { prompt: 'What is 1/2 of 8?', options: ['2', '4', '8'], correctAnswerIndex: 1, explanation: 'half' });
  assert.equal(updated.explanation, 'half');
  const deleted = await questionService.deleteQuestion(created.id);
  assert.deepEqual(deleted, { deleted: true, questionId: created.id });
});

test('UserService register/login/authenticate', async () => {
  const { userService } = buildServices();
  const reg = await userService.register({ username: 'alice', password: 'secret123' });
  assert.ok(reg.token);
  assert.equal(reg.user.username, 'alice');

  const login = await userService.login({ username: 'alice', password: 'secret123' });
  assert.ok(login.token);
  await assert.rejects(() => userService.login({ username: 'alice', password: 'wrong' }));

  const authUser = await userService.authenticate(login.token);
  assert.equal(authUser.username, 'alice');
});

test('GameService play -> submit one answer -> score flow (SequenceDiagram1 + Activity)', async () => {
  const { gameService, userService, questionService } = buildServices();
  const { user } = await userService.register({ username: 'bob', password: 'secret123' });
  const started = await gameService.play(new User(user));
  assert.equal(started.state, GameStates.Playing);
  assert.equal(started.score, 0);
  assert.ok(started.prompt);

  const questions = await questionService.listQuestions();
  const first = questions[0];
  const result = await gameService.submitAnswer(started.gameId, new User(user), first.options[first.correctAnswerIndex]);
  assert.equal(result.correct, true);
  assert.equal(result.score, 1);
});

test('GameService submitAnswer increments score and completes game', async () => {
  const questionRepository = new InMemoryQuestionRepository();
  const userRepository = new InMemoryUserRepository();
  const gameRepository = new InMemoryGameRepository();
  const questionService = new QuestionService({ questionRepository });
  const userService = new UserService({ userRepository });
  const gameService = new GameService({ gameRepository, questionService, userService });

  const { user } = await userService.register({ username: 'carol', password: 'secret123' });
  const started = await gameService.play(new User(user));
  const questions = await questionService.listQuestions();

  let last;
  for (let i = 0; i < questions.length; i += 1) {
    const correctAnswer = questions[i].options[questions[i].correctAnswerIndex];
    last = await gameService.submitAnswer(started.gameId, new User(user), correctAnswer);
    if (i < questions.length - 1) assert.equal(last.correct, true);
  }

  assert.equal(last.gameOver, true);
  assert.equal(last.state, GameStates.GameOver);
  assert.equal(last.score, questions.length);

  const score = await gameService.viewScore(started.gameId, new User(user));
  assert.equal(score.score, questions.length);
  assert.equal(score.state, GameStates.GameOver);
});

test('GameService pause/resume uses explicit state machine', async () => {
  const questionRepository = new InMemoryQuestionRepository();
  const userRepository = new InMemoryUserRepository();
  const gameRepository = new InMemoryGameRepository();
  const questionService = new QuestionService({ questionRepository });
  const userService = new UserService({ userRepository });
  const gameService = new GameService({ gameRepository, questionService, userService });

  const { user } = await userService.register({ username: 'dave', password: 'secret123' });
  const started = await gameService.play(new User(user));
  const paused = await gameService.pause(started.gameId, new User(user));
  assert.equal(paused.state, GameStates.Paused);
  const resumed = await gameService.resume(started.gameId, new User(user));
  assert.equal(resumed.state, GameStates.Playing);
  const completed = await gameService.complete(started.gameId, new User(user));
  assert.equal(completed.state, GameStates.GameOver);
});
