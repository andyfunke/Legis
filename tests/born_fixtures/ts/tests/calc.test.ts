import { test } from 'node:test';
import assert from 'node:assert/strict';
import { add } from '../src/calc.ts';

test('good: adds', () => {
  assert.equal(add(2, 3), 5);
});
test('bad: always true', () => {
  assert.ok(true);
});
test('bad: only a function', () => {
  assert.equal(typeof add, 'function');
});
test('bad: swallows', () => {
  try { assert.equal(add(2, 3), 5); } catch (e) { /* ignore */ }
});
test('bad: skipped', { skip: true }, () => {
  assert.equal(add(2, 3), 5);
});
test('bad: wrong reason', () => {
  assert.equal(add(2, 3), 6);
});
test('bad: weak type only', () => {
  assert.equal(typeof add(2, 3), 'number');
});
