"""Tombstones on planted defects. Stub workers, no model. Needs SUPERGIT."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
import unittest.mock
from argparse import Namespace
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]/'skills/legis/scripts'
sys.path.insert(0, str(SCRIPTS))
import report
import spot_heal
import tombstone
import walk

FIXED = 'def add(a, b):\n    return a + b\n'
BROKEN = 'def add(a, b):\n    return a - b\n'
TESTS = '''
import unittest
from toy.calc import add


class T(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(2, 3), 5)

    def test_zero(self):
        self.assertEqual(add(0, 0), 0)
'''
PROPOSE = '''
import json, sys
p = json.load(sys.stdin)
open(LOG, 'a').write(p['node'] + '\\n')
print(json.dumps(dict(patches=['def add(a, b):\\n    return a + b'])))
'''


class Planted(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.out, self.log = self.dir/'out', self.dir/'calls'
        self.home = self.out/'tombstones'
        self.write('a/src/toy/calc.py', BROKEN)
        self.write('a/tests/test_calc.py', TESTS)
        self.plan = dict(features=[self.feature('a', 'toy/calc.py')], edges=[])
        (self.dir/'propose.py').write_text(f'LOG = {str(self.log)!r}\n' + PROPOSE)

    def write(self, path, text):
        path = self.dir/path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(text))
        return path

    def feature(self, name, module, after=()):
        upstream = [str(self.dir/a/'src') for a in after]
        return dict(name=name, tests=str(self.dir/name/'tests'), after=list(after),
                    keys=['spec/' + name], source=upstream + [str(self.dir/name/'src')],
                    modules=[module])

    def run_report(self, heal=True):
        propose = f'"{sys.executable}" -B {self.dir/"propose.py"}' if heal else None
        return report.report(self.plan, self.out, Namespace(
            propose=propose, pick=None, correct=None, author='coder', jobs=4, cap=2))

    def source(self, text):
        self.write('a/src/toy/calc.py', text)

    def calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def book(self):
        return tombstone.Book(self.home)

    def one(self, result):
        self.assertEqual(len(result['tombstones']), 1, result['tombstones'])
        return result['tombstones'][0]

    def armed(self):
        result = self.run_report()
        stone = self.one(result)
        self.assertEqual((stone['state'], stone['verdict']), ('armed', 'clear'), stone)
        self.assertTrue(result['green'])
        return result, stone

    # 1
    def test_a_fixed_defect_stays_fixed_and_costs_no_model_call(self):
        first, stone = self.armed()
        case = self.book().cases()[stone['case']]
        self.assertEqual((case['defect']['test'], case['neighbour']),
                         ('test_calc.T.test_add', 'test_calc.T.test_zero'))
        self.assertEqual(case['recipient']['nodes'], ['src/toy/calc.py::add'])
        self.assertIn('a - b', (self.home/'trees'/case['faulty']/'toy/calc.py').read_text())
        self.assertEqual(len(self.calls()), 1)
        second = self.run_report()
        again = self.one(second)
        self.assertEqual([again[k] for k in ('exposed', 'forbidden_absent', 'effect_received')],
                         ['yes', 'yes', 'yes'])
        self.assertEqual(again['record'], stone['record'])            # nothing changed, no new line
        self.assertEqual(len(self.calls()), 1)
        self.assertTrue(second['green'])

    def test_the_case_is_opened_before_the_patch_and_walks_to_the_spec(self):
        _, stone = self.armed()
        names = [x['transition'] for x in self.book().lines()]
        self.assertEqual(names, ['born', 'armed'])
        reached, breaks = walk.walk(self.home, stone['record'])
        self.assertEqual(breaks, [])
        self.assertEqual([n['op'] for n in reached], ['canary.armed', 'canary.born', 'spec'])

    # 2
    def test_the_same_defect_returning_reopens_the_case_and_its_readers(self):
        self.plan['features'].append(self.feature('b', 'toy/more.py', after=['a']))
        self.write('b/src/toy/more.py', 'def twice(a):\n    return a * 2\n')
        self.write('b/tests/test_more.py', 'import unittest\nfrom toy.more import twice\n\n\n'
                   'class T(unittest.TestCase):\n    def test_twice(self):\n'
                   '        self.assertEqual(twice(2), 4)\n')
        _, stone = self.armed()
        self.source(BROKEN)
        back = self.run_report(heal=False)
        again = self.one(back)
        self.assertEqual((again['state'], again['verdict'], again['forbidden_absent']),
                         ('reopened', 'recurred', 'no'))
        self.assertEqual(again['case'], stone['case'])                # no second case
        self.assertEqual(again['readers'], ['b'])
        self.assertIn('recurred', {c['kind'] for c in back['canaries']})
        self.assertFalse(back['green'])
        healed = self.run_report()
        self.assertEqual(self.one(healed)['state'], 'armed')
        self.assertEqual(self.one(healed)['recurrences'], 1)
        self.assertIn('born', [x['transition'] for x in self.book().lines()])
        self.assertIn('armed', [x['transition'] for x in self.book().lines()][:2])   # history kept

    def test_a_recurrence_is_seen_even_when_the_current_test_was_weakened(self):
        self.armed()
        self.source(BROKEN)
        self.write('a/tests/test_calc.py', TESTS.replace('add(2, 3), 5', 'add(2, 0), 2'))
        result = self.run_report(heal=False)
        self.assertEqual(self.one(result)['verdict'], 'recurred')
        self.assertFalse(result['green'])

    # 3
    def test_a_different_wrong_effect_opens_a_linked_case(self):
        _, stone = self.armed()
        self.source('def add(a, b):\n    return a * b\n')
        result = self.run_report(heal=False)
        first = next(t for t in result['tombstones'] if t['case'] == stone['case'])
        self.assertEqual((first['state'], first['verdict'], first['forbidden_absent']),
                         ('armed', 'collision', 'yes'))
        self.assertEqual(len(first['links']), 1)
        linked = self.book().cases()[first['links'][0]]
        self.assertEqual((linked['state'], linked['links']), ('pending', [stone['case']]))
        self.assertNotEqual(linked['defect']['wrong'],
                            self.book().cases()[stone['case']]['defect']['wrong'])
        self.assertFalse(result['green'])

    # 4
    def test_a_check_that_never_reaches_the_repaired_node_is_blocked(self):
        self.armed()
        self.source('TABLE = {(2, 3): 5, (0, 0): 0}\n\n\ndef raw(a, b):\n    return a + b\n\n\n'
                    'class Add:\n    def __call__(self, a, b):\n        return TABLE[a, b]\n\n\n'
                    'def add(a, b):\n    return a + b\n\n\nadd, kept = Add(), add\n')
        result = self.run_report(heal=False)
        stone = self.one(result)
        self.assertEqual((stone['verdict'], stone['exposed'], stone['effect_received']),
                         ('blocked', 'no', 'yes'), stone)
        self.assertFalse(result['green'])

    # 5
    def test_a_check_that_cannot_tell_good_from_broken_is_unverified(self):
        flag = self.dir/'flag'
        self.write('a/tests/test_calc.py', TESTS.replace(
            'self.assertEqual(add(2, 3), 5)',
            f'import os\n        self.assertEqual(add(2, 3), 5 if not os.path.exists({str(flag)!r}) '
            'else add(2, 3))'))
        self.armed()
        flag.write_text('now the check agrees with anything')
        result = self.run_report(heal=False)
        stone = self.one(result)
        self.assertEqual(stone['verdict'], 'unverified')
        self.assertIn('cannot tell good from broken', stone['why'])
        self.assertFalse(result['green'])

    def test_changed_frozen_evidence_is_unverified(self):
        _, stone = self.armed()
        case = self.book().cases()[stone['case']]
        (self.home/'trees'/case['faulty']/'toy/calc.py').write_text(FIXED)
        self.assertEqual(self.one(self.run_report(heal=False))['verdict'], 'unverified')

    # 6
    def test_an_unrelated_crash_leaves_a_pending_case_pending(self):
        self.run_report(heal=False)
        self.source('def add(a, b):\n    raise KeyError("elsewhere")\n')
        result = self.run_report(heal=False)
        states = {t['state'] for t in result['tombstones']}
        self.assertEqual(states, {'pending'}, result['tombstones'])
        self.assertFalse([c for c in self.book().cases().values() if c['state'] == 'armed'])

    def test_a_crash_that_stops_the_check_loading_is_blocked_not_recurred(self):
        self.armed()
        self.source('import not_there\n' + FIXED)
        stone = self.one(self.run_report(heal=False))
        self.assertEqual((stone['verdict'], stone['state']), ('blocked', 'armed'))

    # 7
    def test_moved_code_is_rebound_only_after_the_new_place_is_proven(self):
        _, stone = self.armed()
        self.write('a/src/toy/sums.py', FIXED)
        self.source('from toy.sums import add\n')
        result = self.run_report(heal=False)
        again = self.one(result)
        self.assertEqual((again['state'], again['verdict']), ('armed', 'clear'), again)
        case = self.book().cases()[stone['case']]
        self.assertEqual(case['recipient']['nodes'], ['src/toy/sums.py::add'])
        self.assertIn('rebound', [x['transition'] for x in self.book().lines()])
        self.write('a/src/toy/sums.py', BROKEN)
        self.assertEqual(self.one(self.run_report(heal=False))['verdict'], 'recurred')

    def test_a_move_that_breaks_the_frozen_check_waits_for_a_named_rebind(self):
        _, stone = self.armed()
        (self.dir/'a/src/toy/calc.py').unlink()
        self.write('a/src/toy/sums.py', 'def plus(a, b):\n    return a + b\n')
        self.write('a/tests/test_calc.py', TESTS.replace('from toy.calc import add',
                                                        'from toy.sums import plus as add'))
        self.plan['features'][0]['modules'] = ['toy/sums.py']
        result = self.run_report(heal=False)
        waiting = self.one(result)
        self.assertEqual((waiting['state'], waiting['verdict']), ('rebind_pending', 'blocked'))
        self.assertFalse(result['green'])
        lines = len(self.book().lines())
        self.run_report(heal=False)
        self.assertEqual(len(self.book().lines()), lines)             # no new line for no change
        plan = self.write('plan.json', json.dumps(self.plan))
        code = tombstone.main(['rebind', str(plan), stone['case'], '--home', str(self.home),
                               '--move', 'src/toy/calc.py::add=src/toy/sums.py::plus'])
        self.assertEqual(code, 0)
        self.assertEqual(self.one(self.run_report(heal=False))['verdict'], 'clear')

    # 8
    def test_a_retired_obligation_that_returns_is_reopened(self):
        _, stone = self.armed()
        plan = self.write('plan.json', json.dumps(self.plan))
        args = ['retire', str(plan), stone['case'], '--home', str(self.home),
                '--owner', 'owner', '--reason', 'addition is no longer offered']
        self.assertEqual(tombstone.main(args), 2)                     # still in the plan
        kept = self.plan['features']
        self.plan['features'] = []
        plan.write_text(json.dumps(self.plan))
        self.assertEqual(tombstone.main(args), 0)
        gone = self.run_report(heal=False)
        self.assertEqual(gone['tombstones'], [])
        self.assertEqual(self.book().cases()[stone['case']]['state'], 'retired')
        self.plan['features'] = kept
        self.source(BROKEN)
        result = self.run_report(heal=False)
        back = self.one(result)
        self.assertEqual((back['state'], back['verdict']), ('reopened', 'recurred'))
        self.assertIn('returned', [x['transition'] for x in self.book().lines()])

    # 9: the disappearing correction
    def test_two_pending_jobs_one_corrected_survives_restart(self):
        self.write('b/src/toy/other.py', 'def half(a):\n    return a\n')
        self.write('b/tests/test_other.py', 'import unittest\nfrom toy.other import half\n\n\n'
                   'class T(unittest.TestCase):\n    def test_half(self):\n'
                   '        self.assertEqual(half(4), 2)\n\n    def test_none(self):\n'
                   '        self.assertEqual(half(0), 0)\n')
        self.plan['features'].append(self.feature('b', 'toy/other.py'))
        self.run_report(heal=False)                                    # two pending jobs
        self.assertEqual(sorted(c['state'] for c in self.book().cases().values()),
                         ['pending', 'pending'])
        self.source(FIXED)                                             # one correction accepted
        partial = self.run_report(heal=False)
        self.assertEqual(sorted(t['state'] for t in partial['tombstones']), ['pending', 'pending'],
                         'the full run is still red, so nothing arms')
        self.plan['features'] = [self.plan['features'][0]]             # the accepted job alone
        done = self.run_report(heal=False)
        states = {c['owner']: c['state'] for c in self.book().cases().values()}
        self.assertEqual(states, dict(a='armed', b='pending'))         # the other is not cleared
        stale = [t for t in partial['tombstones'] if t['feature'] == 'a']
        self.assertEqual(self.book().obsolete(stale), stale)           # old success, obsolete view
        restarted = self.run_report()
        self.assertEqual({c['owner']: c['state'] for c in self.book().cases().values()}, states)
        self.assertEqual(restarted['model_calls'], 0)                  # nothing is redone
        self.assertEqual(self.calls(), [])
        shutil.rmtree(self.home)                                       # blanket clearing
        cleared = self.run_report()
        self.assertIn('lost', {c['kind'] for c in cleared['canaries']})
        self.assertFalse(cleared['green'])
        self.assertFalse(self.run_report()['green'], 'the loss is not forgotten')

    def test_a_shortened_log_is_refused(self):
        self.armed()
        log = self.home/'log.jsonl'
        log.write_text(log.read_text().splitlines()[0] + '\n')
        result = self.run_report(heal=False)
        self.assertFalse(result['green'])
        self.assertIn('lost', {c['kind'] for c in result['canaries']})

    # other limits
    def test_without_a_lawful_neighbour_a_case_stays_pending(self):
        self.write('a/tests/test_calc.py', TESTS.split('    def test_zero')[0])
        result = self.run_report()
        stone = self.one(result)
        self.assertEqual(stone['state'], 'pending')
        self.assertIn('no lawful neighbor was green at birth', stone['missing'])
        self.assertTrue(result['green'])

    def test_one_patch_does_not_merge_two_defects(self):
        self.write('a/tests/test_calc.py', TESTS + '\n    def test_more(self):\n'
                   '        self.assertEqual(add(4, 4), 8)\n')
        result = self.run_report()
        self.assertEqual(len(result['tombstones']), 2)
        self.assertEqual({t['state'] for t in result['tombstones']}, {'armed'})
        self.assertEqual(len(self.calls()), 1)

    def test_a_product_repository_holds_no_records(self):
        product = self.dir/'a'
        self.home = product/'state'
        self.plan['tombstones'] = str(self.home)
        git = lambda *a: subprocess.run(['git', '-C', str(product), *a], check=True,
                                        capture_output=True, text=True).stdout
        git('init', '-q')
        self.armed()
        self.assertTrue((self.home/'log.jsonl').exists())
        git('add', '-A')
        self.assertEqual([n for n in git('ls-files').splitlines() if n.startswith('state/')], [])

    def test_a_red_fixed_with_no_case_is_named(self):
        with unittest.mock.patch.object(report, 'graves', lambda *a: a[3].update(
                graves=dict(home='', error='off', kept=False))):
            self.run_report(heal=False)
        self.source(FIXED)
        result = self.run_report(heal=False)
        self.assertEqual(result['unguarded'], [dict(feature='a', test='test_calc.T.test_add')])

    def test_a_repair_by_hand_freezes_the_fault_first(self):
        work = self.dir/'work'
        shutil.copytree(self.dir/'a', work)
        python = f'PYTHONPATH="src:tests:$PYTHONPATH" "{sys.executable}" -B -m unittest test_calc'
        found = spot_heal.heal(work, python, python, ['tests'],
                               f'"{sys.executable}" -B {self.dir/"propose.py"}', before='false')
        self.assertEqual(found['status'], 'set_aside')
        self.assertIn('a - b', (work/'src/toy/calc.py').read_text())
        plan = self.write('plan.json', json.dumps(self.plan))
        before = (f'"{sys.executable}" -B "{SCRIPTS/"tombstone.py"}" born "{plan}" a '
                  f'test_calc.T.test_add --home "{self.home}"')
        found = spot_heal.heal(work, python, python, ['tests'],
                               f'"{sys.executable}" -B {self.dir/"propose.py"}', before=before)
        self.assertEqual(found['status'], 'healed', found)
        self.assertEqual([c['state'] for c in self.book().cases().values()], ['pending'])


@unittest.skipUnless(os.environ.get('TYPESCRIPT') and shutil.which('node'), 'needs node and TYPESCRIPT')
class TypeScript(unittest.TestCase):
    def test_a_typescript_defect_is_armed_and_its_return_is_seen(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        (root/'src').mkdir()
        (root/'tests').mkdir()
        broken = 'export function add(a: number, b: number): number {\n  return a - b;\n}\n'
        fixed = broken.replace('a - b', 'a + b')
        (root/'tests/calc.test.ts').write_text(
            "import { test } from 'node:test';\nimport assert from 'node:assert';\n"
            "import { add } from '../src/calc.ts';\n"
            "test('adds', () => assert.equal(add(2, 3), 5));\n"
            "test('zero', () => assert.equal(add(0, 0), 0));\n")
        plan = dict(features=[dict(name='a', tests=str(root/'tests'), source=[str(root/'src')],
                                   modules=['calc.ts'], keys=['spec/a'])], edges=[])
        options = Namespace(propose=None, pick=None, correct=None, author='coder', jobs=2, cap=1)

        def run(text):
            (root/'src/calc.ts').write_text(text)
            return report.report(plan, root/'out', options)

        self.assertEqual(run(broken)['tombstones'][0]['state'], 'pending')
        stone = run(fixed)['tombstones'][0]
        self.assertEqual((stone['state'], stone['exposed'], stone['verdict']),
                         ('armed', 'yes', 'clear'), stone)
        self.assertEqual(run(broken)['tombstones'][0]['verdict'], 'recurred')


class Readers(unittest.TestCase):
    def test_ariadne_reads_a_recurrence(self):
        import audit
        stone = dict(feature='a', test='t', verdict='recurred', case='a.t-1')
        status, why = audit.canary_status(dict(obligation='a/t'), dict(tombstones=[stone]), [])
        self.assertEqual(status, 'Valid-Red')
        self.assertIn('a.t-1', why)


if __name__ == '__main__':
    unittest.main()
