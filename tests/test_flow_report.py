"""The canary box and the report section: a good run, a bad run, a fixed run."""
import json
import os
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest import mock
import sys

SCRIPTS = Path(__file__).resolve().parents[1]/'skills/legis/scripts'
sys.path.insert(0, str(SCRIPTS))
import flow
import report
import spot_heal
import tombstone
import flow_samples

OPTIONS = dict(jobs=2, propose=None, correct=None, author='code author', rulings=None,
               tombstones=None, pick=None, cap=3, canary_box=None)


OLD = bool(os.environ.get('CANARY'))          # the old canary table is another Patron's


class Box(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def feature(self, language, bug=False, mark=True):
        source, tests = flow_samples.write(self.dir/language, language, bug)
        if mark:
            for n, path in enumerate(sorted(source.iterdir()), 1):
                flow.relay(path, f'f{n:03x}')
        spec = self.dir/language/'spec.md'
        spec.write_text(flow_samples.SPEC)
        return dict(features=[dict(name='cart', source=[str(source)], tests=str(tests),
                                   modules=['cart.' + language], spec=str(spec))])

    def rewrite(self, language, bug):
        """What a later code return does: the worker edits the marked file, the rail lays again."""
        path = self.dir/language/'src'/f'cart.{language}'
        old, new = (flow_samples.GOOD, flow_samples.BUG) if bug else (flow_samples.BUG,
                                                                      flow_samples.GOOD)
        path.write_text(path.read_text().replace(old, new))
        flow.relay(path)

    def run_report(self, plan, language):
        out = self.dir/f'out-{language}'
        result = report.report(plan, out, Namespace(**OPTIONS))
        return result, out

    def three_runs(self, language, ids, last_line, error_line):
        buy, exact = ids
        plan = self.feature(language)
        first, out = self.run_report(plan, language)
        counts = first['flow']['counts']
        self.assertEqual([counts[k] for k in ('laid', 'fired', 'never_fired', 'newly_firing',
                                              'gone_quiet', 'red', 'not_run', 'changed_tests')],
                         [5, 3, 2, None, None, 0, 0, 0], first['flow'])
        self.assertTrue(first['green'])

        self.rewrite(language, bug=True)
        second, _ = self.run_report(plan, language)
        counts = second['flow']['counts']
        self.assertEqual([counts[k] for k in ('laid', 'fired', 'never_fired', 'newly_firing',
                                              'gone_quiet', 'red')], [5, 4, 1, 1, 0, 1])
        self.assertFalse(second['green'])
        rows = {r['test']: r for r in second['rows']}
        self.assertEqual(rows[exact]['line'], error_line)
        self.assertEqual(rows[exact]['flow']['path'],
                         'checkout:enter, total:enter, total:loop ×2, checkout:arm')
        self.assertEqual(rows[buy]['flow']['path'], 'checkout:enter, total:enter, total:loop ×2')
        last = rows[exact]['flow']['last']
        self.assertEqual((last['function'], last['kind'], last['line']), ('checkout', 'arm', last_line))
        self.assertTrue(rows[exact]['flow']['spec'].endswith('spec.md:3'))
        page = (out/'report.md').read_text()
        self.assertIn('## Canary flow', page)
        self.assertIn('laid 5 · fired 4 · never fired 1 · newly firing 1 · gone quiet 0 · red 1 · '
                      'not run 0 · changed tests 0', page)
        self.assertIn(f'### cart/{exact} (red)', page)
        self.assertNotIn(f'### cart/{buy}', page)
        self.assertIn(f'- cart/{buy}: checkout:enter, total:enter, total:loop ×2', page)

        # Both graphs, from the same firings.
        box = out/'canary-box'
        run = json.loads((box/'runs/0002/run.json').read_text())
        self.assertEqual(sum(n for _, _, n in run['graph']), 7)
        if OLD:
            said = {(t, d) for t, _, d in run['old']}
            self.assertIn((f'cart/{exact}', 'unexpected'), said)
            self.assertEqual(sum(d in ('unqualified', 'matched') for _, _, d in run['old']), 6)
            self.assertTrue((box/'old/canary.sqlite').is_file())
        else:
            self.assertEqual(second['flow']['old_table'], 'not available')

        self.rewrite(language, bug=False)
        third, _ = self.run_report(plan, language)
        counts = third['flow']['counts']
        self.assertEqual([counts[k] for k in ('fired', 'never_fired', 'newly_firing', 'gone_quiet')],
                         [3, 2, 0, 1])
        self.assertEqual(third['flow']['study'], dict(
            faults=1, traversal=dict(credited=1, named=2),
            old=dict(credited=int(OLD), named=int(OLD))))
        return box

    def test_python(self):
        box = self.three_runs('py', ('test_cart.Cart.test_buy', 'test_cart.Cart.test_exact'), 27, 28)
        lines = flow.counts(box)
        self.assertEqual(len(lines), 5)
        self.assertEqual(sorted(line['fired'] for line in lines), [0, 0, 2, 2, 4])
        self.assertEqual([c['distance'] for c in flow.near(box, 'cart')], [0] * 5)

    @unittest.skipUnless(os.environ.get('TYPESCRIPT'), 'set TYPESCRIPT')
    def test_typescript(self):
        self.three_runs('ts', ('buy', 'exact'), 14, 15)

    def test_a_key_in_two_files_is_said(self):
        plan = self.feature('py')
        source = Path(plan['features'][0]['source'][0])
        (source/'again.py').write_bytes((source/'cart.py').read_bytes())
        result, out = self.run_report(plan, 'py')
        self.assertEqual(len(result['flow']['shared_keys']), 5)
        self.assertIn('Keys found in more than one file (5)', (out/'report.md').read_text())

    def test_feature_names_that_slug_alike_keep_their_own_logs(self):
        self.assertNotEqual(flow.log_of('r', 'Foo Bar'), flow.log_of('r', 'foo-bar'))

    def test_a_product_module_named_like_the_runtime_is_left_alone(self):
        plan = self.feature('py')
        source = Path(plan['features'][0]['source'][0])
        tests = Path(plan['features'][0]['tests'])
        (source/'_flow.py').write_text('VALUE = 7\n')
        (tests/'test_own.py').write_text(
            'import unittest\nfrom _flow import VALUE\n'
            'class Own(unittest.TestCase):\n'
            '    def test_value(self): self.assertEqual(VALUE, 7)\n')
        result, out = self.run_report(plan, 'py')
        self.assertTrue(result['green'], result)
        self.assertEqual(result['flow']['not_recorded'], ['cart'])
        self.assertIn('Not recorded, the product has its own _flow.py: cart',
                      (out/'report.md').read_text())

    @unittest.skipUnless(os.environ.get('TYPESCRIPT'), 'set TYPESCRIPT')
    def test_a_nested_typescript_function_has_one_name_in_both_graphs(self):
        source = self.dir/'nest'
        source.mkdir()
        (source/'a.ts').write_text('export function outer() {\n  function inner() {\n    return 1;\n'
                                   '  }\n  return inner();\n}\n')
        marked = {p['function'] for p in flow.relay(source/'a.ts', 'f001')[0]}
        seen = flow.fingerprints(dict(features=[dict(name='x', source=[str(source)])]))
        self.assertEqual({name.split('::')[1] for name in seen}, marked)

    def test_no_canaries_is_said_loudly(self):
        result, out = self.run_report(self.feature('py', mark=False), 'py')
        self.assertEqual(result['flow']['counts']['laid'], 0)
        self.assertIn('**CANARIES LAID: 0**', (out/'report.md').read_text())
        self.assertTrue(result['green'])

    def test_a_broken_box_or_runtime_changes_no_result(self):
        plan = self.feature('py')
        with mock.patch.object(flow, 'record', side_effect=RuntimeError('broken on purpose')):
            result, out = self.run_report(plan, 'py')
        self.assertTrue(result['green'])
        self.assertIn('broken on purpose', result['flow']['error'])
        self.assertIn('broken on purpose', (out/'report.md').read_text())
        with mock.patch.object(flow, 'open_run', side_effect=OSError('no room')):
            self.assertTrue(self.run_report(plan, 'py')[0]['green'])
        broken = self.dir/'flow_py.py'
        broken.write_text('import os\ndef _rha_f(key):\n    raise RuntimeError(key)\n')
        import run_suite
        with mock.patch.object(run_suite, 'RUNTIME', broken):
            result, _ = self.run_report(plan, 'py')
        self.assertTrue(result['green'], result['rows'])
        broken.write_text('this is not python\n')
        with mock.patch.object(run_suite, 'RUNTIME', broken):
            self.assertTrue(self.run_report(plan, 'py')[0]['green'])

    @unittest.skipUnless(os.environ.get('TYPESCRIPT'), 'set TYPESCRIPT')
    def test_a_broken_typescript_runtime_changes_no_result(self):
        import run_suite
        plan = self.feature('ts')
        broken = self.dir/'flow_ts.mjs'
        for text in ('globalThis.__rha_flow = () => { throw new Error("broken"); };\n',
                     'throw new Error("broken on load");\n', 'this is not javascript\n'):
            broken.write_text(text)
            with self.subTest(text=text), mock.patch.object(run_suite, 'RUNTIME_TS', broken):
                result, _ = self.run_report(plan, 'ts')
                self.assertTrue(result['green'], result['rows'])

    def test_markers_are_not_a_change_of_code(self):
        source, _ = flow_samples.write(self.dir/'x', 'py')
        before = tombstone.nodes(source), tombstone.tree_revision(source)
        flow.relay(source/'cart.py', 'f001')
        self.assertEqual((tombstone.nodes(source), tombstone.tree_revision(source)), before)

    def test_a_healed_file_stays_marked_and_keeps_its_keys(self):
        plan = self.feature('py')
        self.rewrite('py', bug=True)
        source = Path(plan['features'][0]['source'][0])
        keys = {p['key'] for p in flow.scan([source])}
        proposer = self.dir/'propose.py'
        proposer.write_text(
            'import json, sys\np = json.load(sys.stdin)\nassert "_rha_f" not in p["source"]\n'
            'print(json.dumps(dict(patches=[p["source"].replace(">=", ">")])))\n')
        out = self.dir/'out-heal'
        result = report.report(plan, out, Namespace(
            **dict(OPTIONS, propose=f'"{sys.executable}" "{proposer}"')))
        self.assertTrue(result['green'], result['heals'])
        self.assertEqual({p['key'] for p in flow.scan([source])}, keys)
        self.assertNotIn('>=', (source/'cart.py').read_text())


if __name__ == '__main__':
    unittest.main()
