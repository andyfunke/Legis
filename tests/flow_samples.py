"""The two canary samples: one small cart in Python and in TypeScript, with a good and a bad run."""

PY = '''def total(items):
    """Sum of prices."""
    if not items:
        return 0
    result = 0
    for price in items:
        result += price
    return result


def checkout(items, balance):
    due = total(items)
    if due > balance:
        raise ValueError('declined')
    return balance - due
'''
PY_TEST = '''import unittest
from cart import checkout


class Cart(unittest.TestCase):
    def test_buy(self):
        self.assertEqual(checkout([2, 3], 10), 5)

    def test_exact(self):
        self.assertEqual(checkout([5, 5], 10), 0)
'''
TS = '''export function total(items: number[]): number {
  if (items.length === 0) {
    return 0;
  }
  let result = 0;
  for (const price of items) {
    result += price;
  }
  return result;
}

export function checkout(items: number[], balance: number): number {
  const due = total(items);
  if (due > balance) {
    throw new Error('declined');
  }
  return balance - due;
}
'''
TS_TEST = '''import test from 'node:test';
import assert from 'node:assert';
import { checkout } from '../src/cart.ts';

test('buy', () => { assert.equal(checkout([2, 3], 10), 5); });
test('exact', () => { assert.equal(checkout([5, 5], 10), 0); });
'''
SPEC = '''| Epoch | Contract |
|---|---|
| cart | checkout(items, balance) ~ the remaining balance; refuses only a total larger than the balance |
'''
GOOD, BUG = 'due > balance', 'due >= balance'


def write(root, language, bug=False):
    """The sample on disk under root/src and root/tests; returns the source and tests folders."""
    source, tests = root/'src', root/'tests'
    source.mkdir(parents=True, exist_ok=True)
    tests.mkdir(exist_ok=True)
    code, name, test, test_name = (PY, 'cart.py', PY_TEST, 'test_cart.py') if language == 'py' \
        else (TS, 'cart.ts', TS_TEST, 'cart.test.ts')
    (source/name).write_text(code.replace(GOOD, BUG) if bug else code)
    (tests/test_name).write_text(test)
    return source, tests
