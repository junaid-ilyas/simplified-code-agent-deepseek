'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');

const { GameStateMachine, GameStates } = require('../src/domain/GameStateMachine');
const { InvalidTransitionError } = require('../src/errors');

test('StateDiagram: initial state is Playing', () => {
  const machine = new GameStateMachine();
  assert.equal(machine.state, GameStates.Playing);
});

test('StateDiagram: Playing -> Paused via pause()', () => {
  const machine = new GameStateMachine();
  assert.equal(machine.transition('pause'), GameStates.Paused);
});

test('StateDiagram: Paused -> Playing via resume()', () => {
  const machine = new GameStateMachine(GameStates.Paused);
  assert.equal(machine.transition('resume'), GameStates.Playing);
});

test('StateDiagram: Playing -> GameOver via gameOver()', () => {
  const machine = new GameStateMachine();
  assert.equal(machine.transition('gameOver'), GameStates.GameOver);
});

test('StateDiagram: invalid transitions throw', () => {
  const machine = new GameStateMachine(GameStates.GameOver);
  assert.throws(() => machine.transition('pause'), InvalidTransitionError);
  assert.throws(() => machine.transition('resume'), InvalidTransitionError);
});

test('StateDiagram: can() reports valid transitions only', () => {
  const machine = new GameStateMachine();
  assert.equal(machine.can('pause'), true);
  assert.equal(machine.can('resume'), false);
  assert.equal(machine.can('gameOver'), true);
});
