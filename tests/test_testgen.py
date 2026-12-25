"""Every rule of the two born filters, once each way, and the two-pass suite. Nothing is run."""
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]/'skills/legis/scripts'
sys.path.insert(0, str(SCRIPTS))
import testgen

FEE = dict(title='A visit of 390 minutes costs 1950 cents', spec='R05', given='A visit of 390 minutes',
           when='The fee is asked for', then='1950 cents comes back', values=[390, 1950])


def suite(*leaves, pieces=('R05', 'gate')):
    return testgen.suite(dict(title='parking', children=list(leaves)), 'card:fee', 'abc', pieces=pieces)


class English(unittest.TestCase):
    def mark(self, **changes):
        return testgen.words(suite(dict(FEE, **changes)))['P01']

    def test_a_whole_sentence_is_admitted(self):
        self.assertTrue(testgen.admitted(self.mark()))
        self.assertTrue(testgen.admitted(self.mark(spec='the row of gate, second column')))

    def test_a_sentence_that_only_forbids_is_a_corpse(self):
        for then in ('', '  ', None):
            mark = self.mark(then=then, absent='the password is in no file')
            self.assertEqual((mark['born_red'], mark['born_green']), (False, True))
        self.assertTrue(testgen.admitted(self.mark(absent='no fee above the cap')))

    def test_a_sentence_names_a_piece_on_the_list(self):
        for spec in ('', 'R5', 'R051', 'floodgate-2'):
            mark = self.mark(spec=spec)
            self.assertEqual((mark['born_red'], mark['born_green']), (False, False), spec)
        self.assertTrue(testgen.admitted(testgen.words(suite(dict(FEE, spec='any'), pieces=()))['P01']))

    def test_numbers_cases_and_cuts(self):
        found = suite(FEE, dict(title='group', children=[FEE, dict(title='rest', cut=True)]))
        self.assertEqual(list(found['sentences']), ['P01', 'P02'])
        self.assertEqual(len(found['cases']), 2, 'equal sentences stay two cases')
        self.assertEqual(found['cuts'], ['root/1/1'])

    def test_a_long_suite_is_kept_whole_and_an_empty_one_refused(self):
        found = testgen.suite(dict(title='x', children=[FEE]*250), 'ROOT', 'abc')
        self.assertEqual(len(found['sentences']), 250)
        with self.assertRaises(ValueError):
            testgen.suite(dict(title='x', children=[]), 'ROOT', 'abc')

    def test_the_second_pass_replaces_only_what_was_turned_back(self):
        tree = dict(title='x', children=[FEE, dict(FEE, then=''), dict(FEE, title='third')])
        reply = dict(title='x', children=[dict(FEE, number='P01', title='sneaked in'),
                                          dict(FEE, number='P02', title='mended')])
        new = testgen.second(tree, reply, {'P02': {}})
        self.assertEqual([c['title'] for c in new['children']], [FEE['title'], 'mended', 'third'])
        self.assertEqual(tree['children'][1]['then'], '')
        plain = testgen.second(tree, dict(title='x', children=[dict(FEE, title='mended')]), {'P02': {}})
        self.assertEqual([c['title'] for c in plain['children']], [FEE['title'], 'mended', 'third'])


class Lowered(unittest.TestCase):
    head = 'import unittest\nfrom parking.fee import fee\n\nLONG = 390\n\n\nclass T(unittest.TestCase):\n'
    good = 'self.assertEqual(fee(390), 1950)'

    def run_code(self, name, text, **leaf):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name)/name
        path.write_text(text)
        return testgen.code(suite(dict(FEE, **leaf)), [path])

    def python(self, body, name='test_p01_long_visit', head=None, **leaf):
        text = (head or self.head) + f'    def {name}(self):\n' + textwrap.indent(textwrap.dedent(body), ' '*8)
        return next(iter(self.run_code('test_fee.py', text + '\n', **leaf).values()))

    def red(self, mark, why):
        self.assertFalse(mark['born_red'])
        self.assertIn(why, ' '.join(mark['why']))

    def green(self, mark, why):
        self.assertTrue(mark['born_green'])
        self.assertIn(why, ' '.join(mark['why']))

    def test_a_working_test_is_admitted_with_the_name_the_report_uses(self):
        found = self.run_code('test_fee.py', self.head + '    def test_p01_x(self):\n        ' + self.good)
        self.assertEqual(list(found), ['test_fee.T.test_p01_x'])
        self.assertTrue(testgen.admitted(found['test_fee.T.test_p01_x']))
        self.assertTrue(testgen.admitted(self.python('self.assertEqual(fee(LONG), 1_950)')))

    def test_a_test_carries_a_number_from_the_list(self):
        self.red(self.python(self.good, name='test_long_visit'), 'no sentence number')
        self.red(self.python(self.good, name='test_p02_long_visit'), 'no sentence number')

    def test_every_value_is_in_the_test_itself(self):
        self.red(self.python('self.assertEqual(fee(390), 1900)'), '1950')
        self.red(self.python('"""1950"""\nself.assertEqual(fee(390), 1900)  # 1950',
                             name='test_p01_costs_1950'), '1950')
        self.assertTrue(testgen.admitted(self.python('self.assertIs(fee("a b"), False)',
                                                     values=['a b', False])))

    def test_the_test_uses_the_feature(self):
        self.red(self.python('x = 390\nself.assertEqual(x, 1950)', head=self.head.replace(
            'from parking.fee import fee\n', '')), 'never uses the feature')

    def test_corpses_are_turned_back(self):
        self.green(self.python('fee(390)\nx = 1950'), 'nothing in the test checks')
        self.green(self.python('fee(390)\nself.assertEqual(1950, 1950)'), 'nothing in the test checks')
        self.green(self.python('r = fee(390)\nself.assertEqual(r, r)'), 'nothing in the test checks')
        self.green(self.python('self.assertNotEqual(fee(390), 1950)'), 'only absence')
        self.green(self.python('self.assertIsNone(fee(390))'), 'only absence')
        self.green(self.python(f'try:\n    {self.good}\nexcept Exception:\n    pass'), 'swallowed')
        self.green(self.python(f'self.skipTest("later")\n{self.good}'), 'skipped')

    def test_a_check_in_a_helper_counts(self):
        head = self.head + '    def expect(self, minutes, cents):\n        self.assertEqual(fee(minutes), cents)\n\n'
        self.assertTrue(testgen.admitted(self.python('self.expect(390, 1950)', head=head)))

    def reached(self, name, text, helper, more):
        with tempfile.TemporaryDirectory() as temp:
            for file, body in {name: text, helper: more}.items():
                (Path(temp)/file).write_text(body)
            return next(iter(testgen.code(suite(FEE), [Path(temp)/name, Path(temp)/helper]).values()))

    def test_a_test_reaches_the_feature_through_its_own_support_file(self):
        head = 'import unittest\nfrom support import Shop\n\n\nclass T(unittest.TestCase):\n    def test_p01_x(self):\n'
        shop = 'class Shop:\n    def __init__(self):\n        self.take = {}\n\n    def price(self, m):\n        return {}(m)\n'
        body = head + '        self.assertEqual(Shop().price(390), 1950)\n'
        self.assertTrue(testgen.admitted(self.reached('test_fee.py', body, 'support.py',
                                                      'from parking.fee import fee\n\n\n' + shop.replace('{}', 'fee'))))
        self.red(self.reached('test_fee.py', body, 'support.py', shop.replace('{}', 'int')), 'never uses the feature')

    def test_words_of_the_sentence_need_not_be_in_the_test(self):
        self.assertTrue(testgen.admitted(self.python('self.assertEqual(fee(390), 1950)', values=['nonempty', 'FeePort', 1950])))

    def test_a_file_that_does_not_parse_and_one_without_a_test(self):
        self.red(self.run_code('test_fee.py', 'def (')['test_fee.py'], 'does not parse')
        self.green(self.run_code('test_fee.py', 'x = 1\n')['test_fee.py'], 'holds no test')


class TypeScript(Lowered):
    head = ("import { test } from 'node:test';\nimport assert from 'node:assert/strict';\n"
            "import { fee } from '../src/fee/index.ts';\nconst LONG = 390;\n")

    def ts(self, body, title='P01 long visit', head=None, call='test', **leaf):
        text = (head or self.head) + f"{call}('{title}', async () => {{ {body} }});\n"
        found = self.run_code('fee.test.ts', text, **leaf)
        self.assertEqual(list(found), [title])
        return found[title]

    python = None
    test_a_working_test_is_admitted_with_the_name_the_report_uses = None
    test_a_check_in_a_helper_counts = None
    test_words_of_the_sentence_need_not_be_in_the_test = None
    test_a_file_that_does_not_parse_and_one_without_a_test = None

    def test_a_working_test_is_admitted(self):
        self.assertTrue(testgen.admitted(self.ts('assert.equal(fee(390), 1950);')))
        self.assertTrue(testgen.admitted(self.ts('assert.equal(await fee(LONG), 1_950);')))
        head = self.head + 'function expect(m: number, c: number) {\n  assert.equal(fee(m), c);\n}\n'
        self.assertTrue(testgen.admitted(self.ts('expect(390, 1950);', head=head)))

    def test_a_test_reaches_the_feature_through_its_own_support_file(self):
        text = ("import { test } from 'node:test';\nimport assert from 'node:assert/strict';\nimport { price } from './support.ts';\n"
                "test('P01 long visit', async () => { assert.equal(price(390), 1950); });\n")
        helper = "import { fee } from '../src/fee/index.ts';\nexport function price(m: number) {\n  return fee(m);\n}\n"
        self.assertTrue(testgen.admitted(self.reached('fee.test.ts', text, 'support.ts', helper)))
        self.red(self.reached('fee.test.ts', text, 'support.ts', helper.replace('return fee(m)', 'return m')), 'never uses the feature')

    def test_a_test_carries_a_number_from_the_list(self):
        self.red(self.ts('assert.equal(fee(390), 1950);', title='long visit'), 'no sentence number')

    def test_every_value_is_in_the_test_itself(self):
        self.red(self.ts('assert.equal(fee(390), 1900); // 1950', title='P01 costs 1950'), '1950')

    def test_the_test_uses_the_feature(self):
        self.red(self.ts('const x = 390; assert.equal(x, 1950);', head=self.head.replace(
            "import { fee } from '../src/fee/index.ts';\n", '')), 'never uses the feature')

    def test_corpses_are_turned_back(self):
        good = 'assert.equal(fee(390), 1950);'
        self.green(self.ts('fee(390); const x = 1950;'), 'nothing in the test checks')
        self.green(self.ts('fee(390); assert.equal(1950, 1950); assert.ok(true);'), 'nothing in the test')
        self.green(self.ts('const r = fee(390); assert.equal(r, r);'), 'nothing in the test')
        self.green(self.ts('assert.notEqual(fee(390), 1950);'), 'only absence')
        self.green(self.ts(f'try {{ {good} }} catch {{ }}'), 'swallowed')
        self.green(self.ts(good, call='test.skip'), 'skipped')
        self.assertTrue(testgen.admitted(self.ts('const s = "// not a comment )"; ' + good)))


if __name__ == '__main__':
    unittest.main()
