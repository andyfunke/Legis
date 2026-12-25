"""English tests to rows, with stand-ins for the agents: right halves freeze, a wrong half is found by the blind answers, what no
row says is left to English."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'skills/legis/scripts'))
import declarants
import english
import holes
import mechanical

SPEC = '''# A small shop

R01 • Shelf • store. The store starts empty and keeps items by their id.

### Epoch table

| Epoch | Contract |
|---|---|
| clock | none ~ tells the day |
| store | clock ~ keeps |

### Shared types

Identifiers are nonempty strings.

| Type | Definition |
|---|---|
| Id | `string` |
| Item | `{id: Id; size: int; day: int}` |
| RefusalCode | `enum{invalid, gone}` |
| Refusal | `{code: RefusalCode; detail: string}` |
| LaunchOptions | `{dataDir: string; test: bool}` |

### Typed ports

| Port | Producer | Consumer | Operations |
|---|---|---|---|
| Clock | clock | store | `today(place: string): int` |
| Store | store | user | `put(id: Id, size: int): int; get(id: Id): Item; print(id: Id): void` |

### Interface use

| Consumer | Producer | Port | Operations used |
|---|---|---|---|
| store | clock | Clock | today |

### Ownership

| Epoch | Language | Exclusive writable path |
|---|---|---|
| clock | python | src/shop/clock/ |
| store | python | src/shop/store/ |
'''
PUT, DAY = "put('a', 2) -> 1", ["today('here') -> 5"]
TESTS = (   # operation, sentence, its rule, its examples
    ('', 'The store starts empty.', ('-', 'Kept thing', '-', 'items = {}'),
     ("put('a', 2); get('a') -> Item(id='a', size=2, day=5)", "get('a') -> Refusal(code='gone')", "put('b', 1); put('a', 2); get('a') -> Item(id='a', size=2, day=5)")),
    ('put', '`put(id, size)` refuses a size smaller than 1 as `invalid`.', ('put(id, size)', 'Refusal', 'size < 1', "Refusal(code='invalid')"),
     ("put('a', 0) -> Refusal(code='invalid')", "put('a', 1) -> 1", "put('b', 0) -> Refusal(code='invalid')")),
    ('put', '`put(id, size)` keeps the item under its id with the day the clock tells for here.',
     ('put(id, size)', 'Transition', '-', "items = {**items, id: Item(id=id, size=size, day=today('here'))}"),
     ("put('a', 2); get('a') -> Item(id='a', size=2, day=5)", "put('a', 3); get('a') -> Item(id='a', size=3, day=5)", "put('a', 1); put('a', 2); get('a') -> Item(id='a', size=2, day=5)")),
    ('put', '`put(id, size)` answers how many items there are.', ('put(id, size)', 'Calculation', '-', 'result = len(items)'),
     ("put('a', 2); put('b', 2) -> 2", "put('a', 2); put('a', 2) -> 1", "put('b', 2); put('a', 1) -> 2")),
    ('get', '`get(id)` refuses an id nobody put as `gone`.', ('get(id)', 'Refusal', 'id not in items', "Refusal(code='gone')"),
     ("get('a') -> Refusal(code='gone')", "put('a', 2); get('a') -> Item(id='a', size=2, day=5)", "get('b') -> Refusal(code='gone')")),
    ('get', '`get(id)` answers the item.', ('get(id)', 'Calculation', '-', 'result = items[id]'),
     ("put('a', 2); get('a') -> Item(id='a', size=2, day=5)", "put('a', 3); get('a') -> Item(id='a', size=3, day=5)", "put('b', 9); put('a', 2); get('a') -> Item(id='a', size=2, day=5)")),
    ('print', '`print(id)` sends the item to the printer.', None, None))


class Agents:
    """Stand-ins. twist: sentence -> another rule, from the first agent; stubborn: it gives the same again when asked again."""

    def __init__(self, twist=None, stubborn=False, tests=TESTS):
        self.twist, self.stubborn, self.told, self.tests = twist or {}, stubborn, [], tests

    def __call__(self, step, text, folder):
        self.told.append((step, text))
        if step == 'sentences':
            return dict(sentences=[dict(operation=o, text=t) for o, t, _, _ in self.tests], dropped=[dict(text='It is a store.', why='it asks nothing')])
        if step == 'rules':
            twist = self.twist if self.stubborn or 'What is wrong' not in text else {}
            return dict(rows=[dict(sentence=i, none='it talks to a printer') if not rule else dict(
                zip(('operation', 'kind', 'when', 'declares'), twist.get(i, rule)), sentence=i) for i, (_, _, rule, _) in enumerate(self.tests, 1)])
        if step == 'cases':
            return dict(cases=[dict(sentence=i, none='it talks to a printer') if not three else dict(
                zip(('positive', 'adverse', 'invariant'), three), sentence=i, given=DAY) for i, (*_, three) in enumerate(self.tests, 1)])
        rows = {}                                                    # the true rules stand in for reading the sentences
        for i, q in enumerate(english.load(folder, 'ask')['questions'], 1):
            rows[i] = self.by_hand(q['calls'])
        return dict(answers=[dict(run=i, answers=a) for i, a in rows.items()])

    def by_hand(self, calls):
        items, out = {}, []
        for c in calls:
            name, *given = declarants.case(c + ' -> 0')[0][0]
            if name == 'put':
                if given[1] < 1:
                    out.append("Refusal(code='invalid')")
                    continue
                items[given[0]] = given[1]
                out.append(str(len(items)))
            else:
                out.append(f"Item(id={given[0]!r}, size={items[given[0]]}, day=5)" if given[0] in items else "Refusal(code='gone')")
        return out


class English(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.at = Path(temp.name)
        (self.at / 'spec.md').write_text(SPEC)

    def drive(self, agents, folder='store', feature='store'):
        """As Horus does it."""
        folder, went = self.at / folder, []
        while steps := english.next(feature, folder, self.at / 'spec.md'):
            went.append(steps)
            self.assertLess(len(went), 12, went)
            for step in steps:
                if step in ('ask', 'rows'):
                    told = english.perform(dict(do=step, folder=str(folder), spec=str(self.at / 'spec.md'), feature=feature))
                    self.assertIsNone(told.get('error'))
                    self.assertTrue(Path(told['value']).exists())
                else:
                    english.take(step, feature, folder, json.dumps(agents(step, english.tell(step, feature, folder), folder)))
        return english.load(folder, 'rows'), went

    def test_right_halves_are_frozen_and_give_code_and_a_closed_suite(self):
        agents = Agents()
        told, went = self.drive(agents)
        self.assertEqual(went, [['sentences'], ['rules', 'cases'], ['ask'], ['answers'], ['rows']])
        self.assertEqual(told['left'], [dict(sentence='`print(id)` sends the item to the printer.', operation='print', why='it talks to a printer')])
        made = holes.settle(SPEC, Path(told['rows']).read_text())
        self.assertEqual({o['name']: o['by'] for o in made['features']['store']['operations']}, dict(put='row', get='row', print='open'))
        self.assertEqual(made['features']['store']['opens'], "create(LaunchOptions(dataDir='data', test=True), Clock)")
        out = self.at / 'suite'
        for do in ('cases', 'inventory', 'write'):
            if do == 'inventory':
                mechanical.inventory
                (out / 'record.json').write_text(json.dumps(mechanical.inventory('card:store', json.loads((out / 'cases.json').read_text()), 'x')))
                continue
            done = mechanical.perform(dict(do=do, folder=str(out), store=told['store'], scope='card:store', cases=str(out / 'record.json'),
                                           script=dict(path=mechanical.__file__)), self.at / 'tests')
            self.assertIsNone(done.get('error'))
        self.assertEqual(json.loads((out / 'enclosure.json').read_text())['verdict'], 'closed', (out / 'enclosure.json').read_text())
        self.assertTrue([*(self.at / 'tests').glob('test_*.py')])

    def test_the_holes_step_asks_for_no_feature(self):
        told = english.perform(dict(do='holes', folder=str(self.at / 'whole'), spec=str(self.at / 'spec.md')))
        self.assertIsNone(told.get('error'))
        self.assertIn('store', json.loads(Path(told['value']).read_text())['features'])

    def test_neither_writer_nor_the_blind_answers_see_the_other_half(self):
        agents = Agents()
        self.drive(agents)
        text = dict(agents.told)
        self.assertNotIn('len(items)', text['cases'] + text['answers'])
        self.assertNotIn("put('a', 2)", text['rules'].partition('The sentences:')[2])
        self.assertNotIn('want', text['answers'])
        self.assertNotIn(' -> ', text['answers'])

    def test_a_wrong_rule_is_found_and_asked_for_once_more(self):
        """Its own examples can't tell this one: `size < 0` agrees with none of them but the positive one, `>` with all."""
        for i, rule in ((2, ('put(id, size)', 'Refusal', 'size < 0', "Refusal(code='invalid')")),
                        (2, ('put(id, size)', 'Refusal', 'size < 1 or size > 40', "Refusal(code='invalid')")),
                        (4, ('put(id, size)', 'Calculation', '-', 'result = min(len(items), 2)')),
                        (5, ('get(id)', 'Refusal', "id not in items or id == 'c'", "Refusal(code='gone')")),
                        (6, ('get(id)', 'Calculation', '-', 'result = result'))):
            agents = Agents({i: rule})
            told, went = self.drive(agents, f'store-{rule[2]}-{rule[3][:22]}'.replace('/', '_'))
            again = [t for s, t in agents.told if s == 'rules' and 'What is wrong' in t]
            self.assertEqual((len(again), [s for steps in went for s in steps].count('cases')), (1, 2), rule)
            self.assertEqual(len(told['left']), 1, rule)

    def test_what_stays_wrong_takes_its_whole_operation_out(self):
        told, went = self.drive(Agents({6: ('get(id)', 'Calculation', '-', 'result = Item(id=id, size=1, day=5)')}, stubborn=True))
        self.assertIsNone(told['rows'])                              # every example of the rest needs get, and none is left
        self.assertEqual(len(told['left']), 7)
        self.assertEqual(sum('rules' in s for s in went), 2)

    def test_an_operation_is_told_whole_or_not_at_all(self):
        tests = [t if i != 3 else (*t[:2], None, None) for i, t in enumerate(TESTS, 1)]
        told, _ = self.drive(Agents(tests=tests))
        self.assertEqual({s['operation'] for s in told['left']} & {'put'}, {'put'})
        self.assertNotIn('`put(', Path(told['rows']).read_text().partition('## Epochs')[0] if told['rows'] else '')

    def test_a_sentence_about_no_single_operation_stays_open_in_the_rows(self):
        told, _ = self.drive(Agents(tests=[*TESTS[:6], ('', 'Every answer is written down.', None, None)]))
        self.assertEqual(told['left'], [])
        made = holes.settle(SPEC, Path(told['rows']).read_text())
        self.assertEqual([s['words'] for s in made['spots'] if '/words/' in s['spot']], ['Every answer is written down.'])

    def test_a_feature_in_another_language_gives_rows_and_keeps_its_tests_in_english(self):
        (self.at / 'spec.md').write_text(SPEC.replace('| store | python | src/shop/store/ |', '| store | typescript | web/src/store/ |'))
        told, _ = self.drive(Agents(tests=TESTS[:6]))
        self.assertTrue(told['rows'])
        self.assertIsNone(told['store'])
        self.assertEqual(len(told['left']), 6)

    def test_a_reply_in_the_wrong_form_is_refused_with_the_reason(self):
        folder = self.at / 'store'
        english.next('store', folder, self.at / 'spec.md')
        for reply, why in (('no', 'one JSON object'), ('{"sentences": []}', 'no sentence'), ('{"sentences": [{"text": "a | b"}]}', 'bar'),
                           ('{"sentences": [{"text": "a", "operation": "fly"}]}', 'none of the operations')):
            with self.assertRaisesRegex(ValueError, why):
                english.take('sentences', 'store', folder, reply)
        english.take('sentences', 'store', folder, 'Here it is:\n{"sentences": [{"text": "It starts empty"}]}\nDone.')
        self.assertEqual(english.next('store', folder), ['rules', 'cases'])
        with self.assertRaisesRegex(ValueError, 'sentence 1 is missing'):
            english.take('rules', 'store', folder, '{"rows": []}')
        with self.assertRaisesRegex(ValueError, 'the kind is one of'):
            english.take('rules', 'store', folder, '{"rows": [{"sentence": 1, "kind": "Idea", "declares": "x = 1"}]}')
        english.take('rules', 'store', folder, '{"rows": [{"sentence": 1, "none": "no"}]}')
        self.assertEqual(english.next('store', folder), ['cases'])


if __name__ == '__main__':
    unittest.main()
