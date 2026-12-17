'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');

const { InMemoryGameRepository, InMemoryQuestionRepository, InMemoryUserRepository } = require('../src/persistence/in-memory');
const { Game } = require('../src/domain/Game');
const { Question } = require('../src/domain/Question');

test('InMemoryGameRepository create/find/update/listByUser', async () => {
  const repo = new InMemoryGameRepository();
  const game = new Game({ id: 'g-1', userId: 'u-1', questionIds: ['q-1', 'q-2'] });
  await repo.create(game);
  const found = await repo.findById('g-1');
  assert.equal(found.userId, 'u-1');
  found.score = 5;
  await repo.update(found);
  assert.equal((await repo.findById('g-1')).score, 5);
  const games = await repo.listByUser('u-1');
  assert.equal(games.length, 1);
  assert.equal(await repo.findById('missing'), null);
});

test('InMemoryQuestionRepository create/update/delete/upsertAll', async () => {
  const repo = new InMemoryQuestionRepository([]);
  const q = new Question({ id: 'q-1', prompt: 'p', options: ['a', 'b'], correctAnswerIndex: 0 });
  assert.ok(await repo.create(q));
  assert.equal(await repo.create(q), null); // duplicate
  q.prompt = 'p2';
  assert.ok(await repo.update(q));
  const bulk = await repo.upsertAll([
    new Question({ id: 'q-2', prompt: 'p2', options: ['a', 'b'], correctAnswerIndex: 0 }),
    new Question({ id: 'q-1', prompt: 'p3', options: ['a', 'b'], correctAnswerIndex: 1 }),
  ]);
  assert.deepEqual(bulk.questionIds, ['q-2', 'q-1']);
  assert.equal(await repo.delete('q-1'), true);
  assert.equal(await repo.delete('q-1'), false);
});

test('InMemoryUserRepository create/find/list', async () => {
  const repo = new InMemoryUserRepository();
  await repo.create({ id: 'u-1', username: 'alice', passwordHash: 'x', role: 'user' });
  assert.equal((await repo.findByUsername('alice')).id, 'u-1');
  assert.equal((await repo.findByUsername('missing')), null);
  assert.equal((await repo.findById('u-1')).username, 'alice');
  assert.equal((await repo.listAll()).length, 1);
});
