"""The marked samples, run by the suite runner: every firing is written with its test."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]/'skills/legis/scripts'
sys.path.insert(0, str(SCRIPTS))
import flow
import run_suite
import flow_samples

PY_BUY, PY_EXACT = 'test_cart.Cart.test_buy', 'test_cart.Cart.test_exact'
FOUR = [('checkout', 'enter'), ('total', 'enter'), ('total', 'loop'), ('total', 'loop')]


class Runtime(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)

    def marked(self, language, bug=False):
        source, tests = flow_samples.write(self.dir/language, language, bug)
        for n, path in enumerate(sorted(source.iterdir()), 1):
            flow.relay(path, f'f{n:03x}')
        names = {p['key']: (p['function'], p['kind']) for p in flow.scan([source])}
        return source, tests, names

    def fired(self, log, names):
        found = {}
        for line in Path(log).read_text().splitlines():
            order, ns, test, key = line.split('\t')
            found.setdefault(test, []).append(names[key])
        return found

    def check(self, language, ids):
        buy, exact = ids
        for bug, extra in ((False, []), (True, [('checkout', 'arm')])):
            source, tests, names = self.marked(language, bug)
            module = 'cart.' + language
            log = self.dir/f'{language}{int(bug)}.log'
            plain = run_suite.run(tests, source, [module])
            traced = run_suite.run(tests, source, [module], flow=str(log))
            self.assertEqual([(c['id'], c['result']) for c in plain],
                             [(c['id'], c['result']) for c in traced])
            self.assertEqual({c['id']: c['result'] for c in traced},
                             {buy: 'passed', exact: 'failed' if bug else 'passed'})
            self.assertEqual(self.fired(log, names), {buy: FOUR, exact: FOUR + extra})

    def test_python(self):
        self.check('py', (PY_BUY, PY_EXACT))

    @unittest.skipUnless(os.environ.get('TYPESCRIPT'), 'set TYPESCRIPT')
    def test_typescript(self):
        self.check('ts', ('buy', 'exact'))

    @unittest.skipUnless(os.environ.get('TYPESCRIPT'), 'set TYPESCRIPT')
    def test_concurrent_typescript_tests_keep_their_own_firings(self):
        source, tests = flow_samples.write(self.dir/'ts', 'ts')
        (source/'two.ts').write_text(
            'export async function left(ms: number) {\n  await new Promise((r) => setTimeout(r, ms));\n'
            '  if (ms > 0) {\n    return "l";\n  }\n  return "";\n}\n'
            'export async function right(ms: number) {\n  await new Promise((r) => setTimeout(r, ms));\n'
            '  if (ms > 0) {\n    return "r";\n  }\n  return "";\n}\n')
        (tests/'cart.test.ts').write_text(
            "import { beforeEach, describe, it } from 'node:test';\n"
            "import { left, right } from '../src/two.ts';\n"
            "describe('both', { concurrency: true }, () => {\n"
            "  beforeEach(async () => { await left(0); });\n"
            "  it('slow', async () => { await left(30); });\n"
            "  it('quick', async () => { await right(5); }); });\n")
        flow.relay(source/'two.ts', 'f001')
        names = {p['key']: (p['function'], p['kind']) for p in flow.scan([source])}
        log = self.dir/'c.log'
        run_suite.run(tests, source, ['two.ts'], flow=str(log))
        self.assertEqual(self.fired(log, names), {
            '': [('left', 'enter'), ('left', 'enter')],
            'slow': [('left', 'enter'), ('left', 'arm')],
            'quick': [('right', 'enter'), ('right', 'arm')]})

    def test_python_fixtures_between_tests_carry_no_test_name(self):
        source, tests = flow_samples.write(self.dir/'py', 'py')
        (source/'one.py').write_text('def step(n):\n    if n:\n        return n\n    return 0\n')
        (tests/'test_cart.py').write_text(
            'import unittest\nfrom one import step\n'
            'class A(unittest.TestCase):\n'
            '    @classmethod\n    def tearDownClass(cls): step(0)\n'
            '    def test_a(self): step(1)\n'
            'class B(unittest.TestCase):\n'
            '    @classmethod\n    def setUpClass(cls): step(0)\n'
            '    def test_b(self): step(1)\n')
        flow.relay(source/'one.py', 'f001')
        names = {p['key']: (p['function'], p['kind']) for p in flow.scan([source])}
        log = self.dir/'c.log'
        run_suite.run(tests, source, ['one.py'], flow=str(log))
        fired = self.fired(log, names)
        self.assertEqual(fired.pop(''), [('step', 'enter'), ('step', 'enter')])
        self.assertEqual({k.split('.')[-1]: v for k, v in fired.items()}, {
            'test_a': [('step', 'enter'), ('step', 'arm')],
            'test_b': [('step', 'enter'), ('step', 'arm')]})

    def test_shipped_code_runs_without_the_runtime(self):
        source, _, _ = self.marked('py')
        done = subprocess.run([sys.executable, '-B', '-c',
                               'from cart import checkout; print(checkout([2, 3], 10))'],
                              cwd=source, capture_output=True, text=True)
        self.assertEqual(done.stdout.strip(), '5', done.stderr)

    def test_a_broken_log_or_runtime_changes_no_result(self):
        source, tests, _ = self.marked('py')
        for log in (str(self.dir/'no/such/folder/x.log'), str(self.dir)):
            found = run_suite.run(tests, source, ['cart.py'], flow=log)
            self.assertEqual([c['result'] for c in found], ['passed', 'passed'])

    def test_limit(self):
        source, tests, _ = self.marked('py')
        log = self.dir/'x.log'
        os.environ['RHA_FLOW_LIMIT'] = '2'
        self.addCleanup(os.environ.pop, 'RHA_FLOW_LIMIT')
        run_suite.run(tests, source, ['cart.py'], flow=str(log))
        lines = log.read_text().splitlines()
        self.assertEqual((len(lines), lines[-1]), (3, 'truncated'))


if __name__ == '__main__':
    unittest.main()
