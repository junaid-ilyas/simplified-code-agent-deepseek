'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');

const { createTestContext } = require('./helpers');

test('health and ready endpoints', async (t) => {
  const ctx = await createTestContext();
  t.after(() => ctx.close());

  const health = await ctx.request('GET', '/health');
  assert.equal(health.status, 200);
  assert.equal(health.data.status, 'ok');

  const ready = await ctx.request('GET', '/ready');
  assert.equal(ready.status, 200);
  assert.equal(ready.data.status, 'ready');
});

test('metrics endpoint exposes Prometheus text format', async (t) => {
  const ctx = await createTestContext();
  t.after(() => ctx.close());

  const res = await ctx.request('GET', '/metrics');
  assert.equal(res.status, 200);
  assert.match(String(res.data), /game_starts_total/);
});

test('help endpoint is public', async (t) => {
  const ctx = await createTestContext();
  t.after(() => ctx.close());

  const res = await ctx.request('GET', '/help');
  assert.equal(res.status, 200);
  assert.ok(res.data.howToPlay.length > 0);
});

test('full game API flow (Use Case Play Game + View Score)', async (t) => {
  const ctx = await createTestContext();
  t.after(() => ctx.close());

  const token = await ctx.register('api-user');
  const play = await ctx.request('GET', '/play', { token });
  assert.equal(play.status, 200);
  assert.ok(play.data.gameId);
  assert.ok(play.data.prompt);
  assert.equal(play.data.state, 'Playing');

  const questions = await ctx.request('GET', '/questions', { token });
  assert.equal(questions.status, 200);
  assert.ok(questions.data.length >= 5);

  let last;
  for (let i = 0; i < questions.data.length; i += 1) {
    const q = questions.data[i];
    last = await ctx.request('POST', `/games/${play.data.gameId}/answers`, {
      token,
      body: { answer: q.options[q.correctAnswerIndex] },
    });
    assert.equal(last.status, 200);
    assert.equal(last.data.correct, true);
  }

  assert.equal(last.data.gameOver, true);
  assert.equal(last.data.state, 'GameOver');

  const score = await ctx.request('GET', `/games/${play.data.gameId}/score`, { token });
  assert.equal(score.status, 200);
  assert.equal(score.data.score, questions.data.length);
});

test('pause/resume state transitions over REST', async (t) => {
  const ctx = await createTestContext();
  t.after(() => ctx.close());

  const token = await ctx.register('pause-user');
  const play = await ctx.request('GET', '/play', { token });

  const paused = await ctx.request('POST', `/games/${play.data.gameId}/pause`, { token });
  assert.equal(paused.status, 200);
  assert.equal(paused.data.state, 'Paused');

  const resumed = await ctx.request('POST', `/games/${play.data.gameId}/resume`, { token });
  assert.equal(resumed.status, 200);
  assert.equal(resumed.data.state, 'Playing');
});

test('auth guard rejects missing/invalid tokens', async (t) => {
  const ctx = await createTestContext();
  t.after(() => ctx.close());

  const noToken = await ctx.request('GET', '/play');
  assert.equal(noToken.status, 401);

  const badToken = await ctx.request('GET', '/play', { token: 'not-a-real-token' });
  assert.equal(badToken.status, 401);
});

test('admin can create/update/delete questions; regular users cannot', async (t) => {
  const ctx = await createTestContext();
  t.after(() => ctx.close());

  const admin = await ctx.registerAdmin();
  const userToken = await ctx.register('regular-user');

  const createRes = await ctx.request('POST', '/admin/questions', {
    token: admin.token,
    body: { prompt: 'What is 3/4 of 16?', options: ['8', '10', '12'], correctAnswerIndex: 2 },
  });
  assert.equal(createRes.status, 201);
  const questionId = createRes.data.id;

  const updateRes = await ctx.request('PUT', `/admin/questions/${questionId}`, {
    token: admin.token,
    body: { prompt: 'What is 3/4 of 16?', options: ['8', '10', '12'], correctAnswerIndex: 2, explanation: '12' },
  });
  assert.equal(updateRes.status, 200);
  assert.equal(updateRes.data.explanation, '12');

  const forbidden = await ctx.request('POST', '/admin/questions', {
    token: userToken,
    body: { prompt: 'x', options: ['a', 'b'], correctAnswerIndex: 0 },
  });
  assert.equal(forbidden.status, 403);

  const del = await ctx.request('DELETE', `/admin/questions/${questionId}`, { token: admin.token });
  assert.equal(del.status, 200);
  assert.equal(del.data.deleted, true);
});

test('bulk upsert questions (SequenceDiagram2 bulk update)', async (t) => {
  const ctx = await createTestContext();
  t.after(() => ctx.close());

  const admin = await ctx.registerAdmin();
  const res = await ctx.request('POST', '/admin/questions/bulk', {
    token: admin.token,
    body: {
      questions: [
        { prompt: 'What is 1/2 of 10?', options: ['4', '5', '6'], correctAnswerIndex: 1 },
        { prompt: 'What is 1/4 of 8?', options: ['1', '2', '4'], correctAnswerIndex: 1 },
      ],
    },
  });
  assert.equal(res.status, 200);
  assert.equal(res.data.updated, 2);
});

test('admin can list users', async (t) => {
  const ctx = await createTestContext();
  t.after(() => ctx.close());

  await ctx.register('list-user');
  const admin = await ctx.registerAdmin();
  const res = await ctx.request('GET', '/admin/users', { token: admin.token });
  assert.equal(res.status, 200);
  assert.ok(Array.isArray(res.data));
  assert.ok(res.data.some((u) => u.username === 'list-user'));
});
