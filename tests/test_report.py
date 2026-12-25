"""The central report: what is red, and whose it is. No model."""
import json
import os
import sys
import tempfile
import textwrap
import unittest
from argparse import Namespace
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]/'skills/legis/scripts'
sys.path.insert(0, str(SCRIPTS))
import report

TEST = '''
import unittest
from toy.{module} import {name}


class T(unittest.TestCase):
{methods}
'''


class Report(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.plan = dict(features=[], edges=[['a', 'b']])

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(text))

    def feature(self, name, module, function, body, cases, after=()):
        self.write(self.dir/name/'src/toy'/f'{module}.py', body)
        methods = ''.join(f'    def test_{n}(self):\n        {line}\n' for n, line in cases)
        self.write(self.dir/name/'tests'/f'test_{module}.py',
                   TEST.format(module=module, name=function, methods=methods))
        upstream = [str(self.dir/a/'src') for a in after]
        self.plan['features'].append(dict(
            name=name, tests=str(self.dir/name/'tests'), after=list(after), keys=['spec/' + name],
            source=upstream + [str(self.dir/name/'src')], modules=[f'toy/{module}.py']))

    def run_report(self):
        return report.report(self.plan, self.dir/'out', Namespace(author='coder', jobs=4))

    def green_pair(self, add='a + b', twice='add(a, a)', wanted='self.assertEqual(double(2), 4)'):
        self.feature('a', 'adds', 'add', f'def add(a, b):\n    return {add}\n',
                     [('sum', 'self.assertEqual(add(2, 3), 5)')])
        self.feature('b', 'twice', 'double',
                     f'from toy.adds import add\n\n\ndef double(a):\n    return {twice}\n',
                     [('two', wanted)], after=['a'])

    def test_all_green(self):
        self.green_pair()
        found = self.run_report()
        self.assertTrue(found['green'], found['rows'])
        self.assertIn('green 3', (self.dir/'out/report.md').read_text())

    def owners(self, found):
        return {(r['feature'], r['test']): (r['offender']['key'], r['offender']['epoch'], r['offender']['edge'])
                for r in found['rows'] if r['status'] != 'green'}

    def test_every_red_is_placed_at_the_epoch_whose_function_is_wrong(self):
        self.green_pair(add="a + b if a else None + b", twice='add(0, a) * 2')
        self.assertEqual(self.owners(self.run_report()),
                         {('b', 'test_twice.T.test_two'): ('toy/adds.py::add', 'a', None)})

    def test_a_broken_handoff_belongs_to_the_handoff_and_a_missing_module_to_its_epoch(self):
        self.green_pair()
        (self.dir/'a/src/toy/adds.py').write_text('def plus(a, b):\n    return a + b\n')
        found = self.owners(self.run_report())
        self.assertEqual(found['a-b', 'wiring'], (None, None, ['a', 'b']))
        (self.dir/'a/src/toy/adds.py').unlink()
        self.assertEqual(self.owners(self.run_report())['a', 'test_adds.T.test_sum'], (None, 'a', None))

    def test_a_part_leaves_the_full_report_alone(self):
        self.green_pair(add='a - b')
        full = self.run_report()
        before = (self.dir/'out/report.json').read_bytes()
        plan = self.dir/'plan.json'
        plan.write_text(json.dumps(self.plan))
        report.main([str(plan), '--out', str(self.dir/'out'), '--only', 'b'])
        rows = json.loads((self.dir/'out/part.json').read_text())['rows']
        self.assertEqual({r['feature'] for r in rows}, {'b', 'a-b'})
        self.assertEqual((self.dir/'out/report.json').read_bytes(), before)
        self.assertFalse(full['green'])

    def test_a_test_rewritten_after_a_ruling_is_named_with_its_author(self):
        self.green_pair(wanted='self.assertEqual(double(2), 5)')
        first = self.run_report()
        self.assertEqual(first['tombstones'][0]['state'], 'pending')
        path = self.dir/'b/tests/test_twice.py'
        path.write_text(path.read_text().replace('double(2), 5', 'double(2), 4'))
        self.plan['changes'] = [dict(feature='b', test='test_twice.T.test_two', file='test_twice.py',
                                     author='second author', reason='the rule says twice')]
        found = self.run_report()
        self.assertTrue(found['green'], found['rows'])
        self.assertEqual([(f['kind'], f['by']) for f in found['faults']], [('changed', 'second author')])

    def test_missing_skipped_hollow_and_unloadable_are_never_green(self):
        self.green_pair()
        a = self.dir/'a/tests'
        self.write(a/'test_skip.py', 'import unittest\nclass S(unittest.TestCase):\n'
                   "    @unittest.skip('later')\n    def test_later(self):\n        pass\n")
        self.write(a/'test_gone.py', 'import unittest\nfrom toy.nothing import x\n'
                   'class G(unittest.TestCase):\n    def test_gone(self):\n        pass\n')
        self.feature('d', 'hollow', 'f', 'def f():\n    return 1\n',
                     [('true', 'self.assertTrue(True)')])
        self.feature('e', 'absent', 'g', 'def g():\n    return 1\n', [('g', 'pass')])
        (self.dir/'e/src/toy/absent.py').unlink()
        rows = {(r['feature'], r['test']): r['status']
                for r in self.run_report()['rows']}
        self.assertEqual(rows['a', 'test_skip.S.test_later'], 'not_run')
        self.assertEqual(rows['a', 'test_gone.G.test_gone'], 'not_run')
        self.assertEqual(rows['d', 'test_hollow.T.test_true'], 'hollow')
        self.assertEqual(rows['e', 'test_absent.T.test_g'], 'not_run')

    @unittest.skipUnless(os.environ.get('TYPESCRIPT'), 'needs TYPESCRIPT')
    def test_a_typescript_red_is_reported_with_its_error_and_its_owner(self):
        self.write(self.dir/'t/src/sum.ts',
                   'export function sum(a: number, b: number): number {\n  return a - b;\n}\n')
        self.write(self.dir/'t/tests/sum.test.ts', """
            import { test } from 'node:test';
            import assert from 'node:assert/strict';
            import { sum } from '../src/sum.ts';
            test('adds two', () => { assert.equal(sum(2, 3), 5); });
            """)
        self.plan = dict(features=[dict(name='t', tests=str(self.dir/'t/tests'), after=[],
                                        source=[str(self.dir/'t/src')], modules=['sum.ts'])])
        [first] = self.run_report()['rows']
        self.assertEqual(first['status'], 'red')
        self.assertTrue(first['error'])
        self.assertEqual(first['offender']['epoch'], 't')

    def test_one_edited_frozen_test_and_one_red_are_exactly_two_faults(self):
        self.green_pair(add='a - b', twice='a * 2')
        report.freeze(self.plan, self.dir/'out')
        path = self.dir/'b/tests/test_twice.py'
        path.write_text(path.read_text().replace('double(2), 4', 'double(3), 6'))
        self.plan['edits'] = [dict(file=str(path), by='judge-7', step='build_gate')]
        found = self.run_report()
        got = sorted((c['kind'], c['feature'], c['by'], c['step']) for c in found['faults'])
        self.assertEqual(got, [('changed', 'b', 'judge-7', 'build_gate'),
                               ('red', 'a', 'coder', 'central report')])
        self.assertTrue(all(c['key'] for c in found['faults']))
        self.assertIn('Faults (2)', (self.dir/'out/report.md').read_text())

    def test_a_red_whose_error_names_no_product_line_is_placed_where_the_test_went_last(self):
        self.green_pair(twice='a + 1')
        path = self.dir/'b/tests/test_twice.py'
        path.write_text(path.read_text().replace('        self.assertEqual(double(2), 4)', '''\
        self.addCleanup(add, 1, 1)
        self.assertEqual(double(2), 4)''').replace('import double', 'import add, double'))
        row = next(r for r in self.run_report()['rows'] if r['status'] == 'red')
        self.assertEqual((row['feature'], row['file'], row['line']), ('b', 'toy/twice.py', 4), row)
        self.assertEqual(row['trail'], ['toy/adds.py::add', 'toy/twice.py::double'])

    def test_only_admitted_tests_and_no_open_sentence_make_a_green_report(self):
        self.green_pair()
        record = self.dir/'a-born.json'
        def run(marks, left):
            record.write_text(json.dumps(dict(marks=marks, open=left)))
            self.plan['features'][0]['born'] = str(record)
            return self.run_report()
        names = [r['test'] for r in self.run_report()['rows'] if r['feature'] == 'a']
        good = [dict(test=n, verdict='ADMITTED') for n in names]
        found = run(good, [])
        self.assertTrue(found['green'], found['summary'])
        self.assertEqual((found['summary']['unmarked'], found['summary']['open']), (0, 0))
        found = run([dict(m, verdict='CORPSE') for m in good], [])
        self.assertFalse(found['green'])
        self.assertEqual(found['summary']['unmarked'], len(good))
        found = run(good, [dict(number='P02', title='a late add', case='c'*64, why=['no test'])])
        self.assertFalse(found['green'])
        row, = [r for r in found['rows'] if r.get('born') == 'open']
        self.assertEqual((row['test'], row['status']), ('P02 a late add', 'not_run'))

    def test_workspace_files_sit_above_the_tests_and_a_red_names_its_source_line(self):
        self.feature('w', 'words', 'word', 'def word():\n    raise ValueError("boom")\n',
                     [('w', 'self.assertEqual(word(), (HERE.parent/"note.txt").read_text())')])
        path = self.dir/'w/tests/test_words.py'
        path.write_text('from pathlib import Path\nHERE = Path(__file__).parent\n'
                        + path.read_text())
        self.write(self.dir/'space/note.txt', 'ok')
        self.plan.update(edges=[])
        self.plan['features'][0]['workspace'] = str(self.dir/'space')
        [row] = self.run_report()['rows']
        self.assertEqual((row['file'], row['line']), ('toy/words.py', 2))
        (self.dir/'w/src/toy/words.py').write_text('def word():\n    return "ok"\n')
        self.assertTrue(self.run_report()['green'])


if __name__ == '__main__':
    unittest.main()
