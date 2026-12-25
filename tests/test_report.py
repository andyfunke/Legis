"""The central report: planted code faults and one planted wrong test. Stub workers, no model."""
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

# Each proposer logs its packet, so the checks can see what a model would have been sent.
PROPOSE = '''
import json, sys
p = json.load(sys.stdin)
open(LOG, 'a').write(json.dumps(dict(kind='propose', packet=p)) + '\\n')
fix = {'sum': 'export function sum(a: number, b: number): number {\\n  return a + b;\\n}', 'add': 'def add(a, b):\\n    return a + b', 'double': 'def double(a):\\n    return a * 2'}
name = p['node'].split('::')[1]
print(json.dumps(dict(patches=[fix[name]] if name in fix else [p['source']])))
'''
CORRECT = '''
import json, sys
p = json.load(sys.stdin)
open(LOG, 'a').write(json.dumps(dict(kind='correct', packet=p)) + '\\n')
text = p['test_file'].replace(WRONG, RIGHT)
print(json.dumps(dict(contradicts=True, spec_key='spec/b', test_file=text, author=AUTHOR,
                      why='the rule says three times')))
'''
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
        self.log = self.dir/'calls.jsonl'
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

    def script(self, name, body, **values):
        path = self.dir/name
        head = f'LOG = {str(self.log)!r}\n' + ''.join(f'{k} = {v!r}\n' for k, v in values.items())
        path.write_text(head + body)
        return f'"{sys.executable}" -B {path}'

    def calls(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()] \
            if self.log.exists() else []

    def run_report(self, propose=True, correct=None, **values):
        options = Namespace(
            propose=self.script('propose.py', PROPOSE) if propose else None, pick=None,
            correct=self.script('correct.py', CORRECT, **values) if correct else None,
            author='coder', jobs=4, cap=2)
        return report.report(self.plan, self.dir/'out', options)

    def green_pair(self, add='a + b', twice='add(a, a)', wanted='self.assertEqual(double(2), 4)'):
        self.feature('a', 'adds', 'add', f'def add(a, b):\n    return {add}\n',
                     [('sum', 'self.assertEqual(add(2, 3), 5)')])
        self.feature('b', 'twice', 'double',
                     f'from toy.adds import add\n\n\ndef double(a):\n    return {twice}\n',
                     [('two', wanted)], after=['a'])

    def test_all_green_calls_no_model(self):
        self.green_pair()
        found = self.run_report()
        self.assertTrue(found['green'], found['rows'])
        self.assertEqual((found['model_calls'], self.calls()), (0, []))
        self.assertIn('green 3', (self.dir/'out/report.md').read_text())

    def test_a_red_under_an_open_ruling_is_not_healed(self):
        self.green_pair(add='a - b')
        self.write(self.dir/'out/audits/001-a.json',
                   json.dumps(dict(subject='Build/card:a', repair_allowed=False, open=['Class'],
                              hold=dict(lifts='a newer ruling'))))
        found = self.run_report()
        self.assertEqual(self.calls(), [c for c in self.calls() if 'adds' not in str(c)])
        self.assertIn('barred', [h['status'] for h in found['heals'] if h['feature'] == 'a'])

    def test_only_the_reds_are_sent_and_healed_and_a_wrong_test_is_corrected_by_another(self):
        self.green_pair(add='a - b', twice='a + 1')
        self.feature('c', 'third', 'triple', 'def triple(a):\n    return a * 3\n',
                     [('one', 'self.assertEqual(triple(1), 3)'),
                      ('wrong', 'self.assertEqual(triple(2), 4)')])
        self.plan['features'][-1]['keys'] = ['spec/b']
        first = self.run_report(propose=False)
        self.assertEqual(first['summary']['red'], 3)
        self.assertEqual(self.calls(), [])
        found = self.run_report(correct=True, WRONG='triple(2), 4', RIGHT='triple(2), 6',
                                AUTHOR='second author')
        self.assertTrue(found['green'], found['rows'])
        sent = {c['packet']['test'] if c['kind'] == 'correct' else c['packet']['node']
                for c in self.calls()}
        self.assertEqual(sent, {'src/toy/adds.py::add', 'src/toy/twice.py::double',
                                'src/toy/third.py::triple', 'test_third.T.test_wrong'})
        for call in self.calls():
            self.assertNotIn('def test_one', json.dumps(call['packet'].get('test', ''))
                             if call['kind'] == 'propose' else '')
        [change] = found['changes']
        self.assertEqual((change['taken'], change['spec_key']), (True, 'spec/b'))
        self.assertIn('6', change['after'])

    def test_a_loosened_or_self_written_correction_is_refused(self):
        self.feature('c', 'third', 'triple', 'def triple(a):\n    return a * 3\n',
                     [('wrong', 'self.assertEqual(triple(2), 4)')])
        self.plan.update(edges=[])
        self.plan['features'][0]['keys'] = ['spec/b']
        for values, why in ((dict(WRONG='self.assertEqual(triple(2), 4)', RIGHT='triple(2)',
                                  AUTHOR='x'), 'loosens'),
                            (dict(WRONG='4)', RIGHT='6)', AUTHOR='coder'), 'other than')):
            found = self.run_report(correct=True, **values)
            self.assertFalse(found['green'])
            self.assertIn(why, found['changes'][0]['why'])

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
                for r in self.run_report(propose=False)['rows']}
        self.assertEqual(rows['a', 'test_skip.S.test_later'], 'not_run')
        self.assertEqual(rows['a', 'test_gone.G.test_gone'], 'not_run')
        self.assertEqual(rows['d', 'test_hollow.T.test_true'], 'hollow')
        self.assertEqual(rows['e', 'test_absent.T.test_g'], 'not_run')

    @unittest.skipUnless(os.environ.get('TYPESCRIPT'), 'needs TYPESCRIPT')
    def test_a_typescript_red_is_reported_with_its_error_and_healed(self):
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
        [first] = self.run_report(propose=False)['rows']
        self.assertEqual(first['status'], 'red')
        self.assertTrue(first['error'])
        found = self.run_report()
        self.assertTrue(found['green'], found)
        self.assertIn('a + b', (self.dir/'t/src/sum.ts').read_text())

    def test_one_edited_frozen_test_and_one_red_are_exactly_two_faults(self):
        self.green_pair(add='a - b', twice='a * 2')
        report.freeze(self.plan, self.dir/'out')
        path = self.dir/'b/tests/test_twice.py'
        path.write_text(path.read_text().replace('double(2), 4', 'double(3), 6'))
        self.plan['edits'] = [dict(file=str(path), by='judge-7', step='build_gate')]
        found = self.run_report(propose=False)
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
        row = next(r for r in self.run_report(propose=False)['rows'] if r['status'] == 'red')
        self.assertEqual((row['feature'], row['file'], row['line']), ('b', 'toy/twice.py', 4), row)
        self.assertEqual(row['trail'], ['toy/adds.py::add', 'toy/twice.py::double'])

    def test_only_admitted_tests_and_no_open_sentence_make_a_green_report(self):
        self.green_pair()
        record = self.dir/'a-born.json'
        def run(marks, left):
            record.write_text(json.dumps(dict(marks=marks, open=left)))
            self.plan['features'][0]['born'] = str(record)
            return self.run_report(propose=False)
        names = [r['test'] for r in self.run_report(propose=False)['rows'] if r['feature'] == 'a']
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
        [row] = self.run_report(propose=False)['rows']
        self.assertEqual((row['file'], row['line']), ('toy/words.py', 2))
        (self.dir/'w/src/toy/words.py').write_text('def word():\n    return "ok"\n')
        self.assertTrue(self.run_report(propose=False)['green'])


if __name__ == '__main__':
    unittest.main()
