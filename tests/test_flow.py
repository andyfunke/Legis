"""Canary markers: laid where the sites are, removed to the original bytes, kept on a relay."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]/'skills/legis/scripts'
sys.path.insert(0, str(SCRIPTS))
import flow
from flow_samples import PY, TS

TYPESCRIPT = os.environ.get('TYPESCRIPT')


def where(placements):
    return [(p['function'], p['kind'], p['line']) for p in placements]


class Python(unittest.TestCase):
    def lay(self, text):
        out, placements, gaps = flow.lay(text, '.py', 'f001')
        return out, placements, gaps

    def test_sample(self):
        out, placements, gaps = self.lay(PY)
        self.assertEqual(gaps, [])
        self.assertEqual(where(placements), [
            ('total', 'enter', 12), ('total', 'arm', 14), ('total', 'loop', 18),
            ('checkout', 'enter', 24), ('checkout', 'arm', 27)])
        self.assertEqual(len({p['key'] for p in placements}), 5)
        self.assertEqual(flow.strip(out, '.py'), PY)

    def test_round_trip(self):
        odd = [
            PY, PY.replace('\n', '\r\n'), PY.rstrip('\n'), '\ufeff' + PY,
            '#!/usr/bin/env python\n"""Doc."""\nfrom __future__ import annotations\n\n' + PY,
            'import functools\n\n\n@functools.cache\ndef f(a):\n    @functools.wraps(f)\n'
            '    def g():\n        return a\n    return g\n',
            'class A:\n    async def f(self, a):\n        if a:\n            return 1\n'
            '        elif a is None:\n            return 2\n        else:\n            return 3\n',
            'def f(a):\n    try:\n        a()\n    except ValueError:\n        return 1\n'
            '    match a:\n        case 1:\n            return 2\n    while a:\n        a -= 1\n',
            'def f(a):\n    x = """\n_rha not a marker\n"""\n    return x\n',
        ]
        for text in odd:
            with self.subTest(text=text[:40]):
                out, placements, _ = self.lay(text)
                self.assertTrue(placements)
                compile(out.lstrip('\ufeff'), 'x', 'exec')
                self.assertEqual(flow.strip(out, '.py'), text)
                self.assertEqual(self.lay(out)[0], out)

    def test_gaps(self):
        out, placements, gaps = self.lay('def f(): return 1\n')
        self.assertEqual((placements, [g['why'] for g in gaps]), ([], ['one line']))
        self.assertEqual(out, 'def f(): return 1\n')
        many = 'def f(a):\n' + ''.join(f'    if a == {n}:\n        return {n}\n' for n in range(12))
        _, placements, gaps = self.lay(many)
        self.assertEqual(len(placements), 8)
        self.assertEqual({g['why'] for g in gaps}, {'limit'})
        taken = 'def _rha_f(x):\n    return x\n'
        out, placements, gaps = self.lay(taken)
        self.assertEqual((out, placements, gaps[0]['why']), (taken, [], 'name taken'))
        broken = 'def f(:\n'
        self.assertEqual(self.lay(broken)[2][0]['why'], 'does not parse')

    def test_damaged_marker_is_refused(self):
        out, placements, _ = self.lay(PY)
        key = placements[0]['key']
        with self.assertRaises(flow.Damaged):
            flow.strip(out.replace(f'("{key}")', f'("{key[::-1]}")', 1), '.py')
        self.assertEqual(flow.clean(out.replace(f'("{key}")', '("x")  ', 1), '.py'), PY)

    def test_relay_keeps_keys(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'src/cart.py'
            path.parent.mkdir()
            path.write_text(PY)
            first, _ = flow.relay(path, 'e001f001')
            marked = path.read_bytes()
            self.assertEqual(flow.relay(path)[0], first)
            self.assertEqual(path.read_bytes(), marked)
            path.write_text(path.read_text().replace(
                '    due = total(items)\n',
                '    due = total(items)\n    if due < 0:\n        raise ValueError(due)\n'))
            second, _ = flow.relay(path)
            old = {(p['function'], p['kind']): p['key'] for p in first}
            arms = [p['key'] for p in second if (p['function'], p['kind']) == ('checkout', 'arm')]
            self.assertEqual(arms[1], old['checkout', 'arm'])
            self.assertNotIn(arms[0], {p['key'] for p in first})

    def test_a_key_says_which_file_and_function_a_marker_is_in(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'one.py'
            path.write_text(PY)
            placements, _ = flow.relay(path, 'e002f003')
            stems = {}
            for p in placements:
                self.assertEqual(p['key'][:9], 'e002f003d')
                stems.setdefault(p['function'], set()).add(p['key'][:12])
            self.assertTrue(all(len(s) == 1 for s in stems.values()))
            self.assertEqual(len(set().union(*stems.values())), len(stems))
            path.write_text(PY)                           # the same place gives the same keys
            self.assertEqual(flow.relay(path, 'e002f003')[0], placements)

    def test_a_file_with_no_key_is_not_marked(self):
        self.assertEqual(flow.lay(PY, '.py')[2][0]['why'], 'no key for this file')

    def test_a_copied_file_gets_keys_of_its_own(self):
        with tempfile.TemporaryDirectory() as temp:
            first, copy = Path(temp)/'one.py', Path(temp)/'two.py'
            first.write_text(PY)
            old = {p['key'] for p in flow.relay(first, 'f001')[0]}
            copy.write_bytes(first.read_bytes())
            new = {p['key'] for p in flow.relay(copy, 'f002')[0]}
            self.assertEqual((len(new), new & old), (5, set()))

    def test_command(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'cart.py'
            path.write_bytes(PY.encode())

            def run(*args):
                return subprocess.run([sys.executable, '-B', str(SCRIPTS/'flow.py'), *args],
                                      capture_output=True, text=True).returncode
            self.assertEqual(run('lay', temp), 0)
            self.assertNotEqual(path.read_bytes(), PY.encode())
            self.assertEqual(run('strip', temp), 0)
            self.assertEqual(path.read_bytes(), PY.encode())
            run('lay', temp)
            damaged = path.read_bytes().replace(b'")#~f:', b'")#~f:0', 1)
            path.write_bytes(damaged)
            self.assertEqual(run('strip', temp), 2)
            self.assertEqual(path.read_bytes(), damaged)

    def test_product(self):
        yes = ['/w/src/cart.py', '/w/src/a/b.ts', 'x.tsx', '/a/tests/run/src/cart.py', '/w/cart.py']
        no = ['/w/src/tests/helper.py', 'tests/helper.py', '/w/tests/test_x.py', '/w/test_x.py', '/w/a.test.ts', '/w/a.d.ts', '/w/_flow.py',
              '/w/node_modules/a.ts', '/w/a.json']
        self.assertEqual([p for p in yes + no if flow.product(p)], yes)


@unittest.skipUnless(TYPESCRIPT, 'set TYPESCRIPT')
class TypeScript(unittest.TestCase):
    def test_sample(self):
        out, placements, gaps = flow.lay(TS, '.ts', 'f001')
        self.assertEqual(gaps, [])
        self.assertEqual(where(placements), [
            ('total', 'enter', 1), ('total', 'arm', 2), ('total', 'loop', 6),
            ('checkout', 'enter', 12), ('checkout', 'arm', 14)])
        self.assertEqual(out.count('\n'), TS.count('\n'))
        self.assertEqual(flow.strip(out, '.ts'), TS)
        self.assertEqual(flow.lay(out, '.ts', 'f001')[0], out)

    def test_round_trip_and_gaps(self):
        odd = [
            'export const f = (a: number) => {\n  return a;\n};\n',
            'export class A {\n  run(a?: string): string {\n    if (a) {\n      return a;\n'
            '    } else if (a === "") {\n      return "e";\n    }\n    try {\n      JSON.parse("x");\n'
            '    } catch {\n      return "bad";\n    }\n    return "";\n  }\n}\n',
            'export function f(a: string) {\n  const s = `{${a}`; /* 🎉 */ if (a) { return s; }\n  return "🎉";\n}\n',
            '\ufeffexport function f() {\r\n  return 1;\r\n}',
        ]
        for text in odd:
            with self.subTest(text=text[:40]):
                out, placements, _ = flow.lay(text, '.ts', 'f001')
                self.assertTrue(placements)
                self.assertEqual(flow.strip(out, '.ts'), text)
                with tempfile.TemporaryDirectory() as temp:
                    path = Path(temp)/'a.ts'
                    path.write_bytes(out.encode())
                    done = subprocess.run(['node', '--experimental-strip-types', '--no-warnings',
                                           '--input-type=module', '-e',
                                           f'await import({path.as_uri()!r})'],
                                          capture_output=True, text=True)
                    self.assertEqual(done.returncode, 0, done.stderr)
        _, placements, gaps = flow.lay(
            'export function f(a: number) {\n  if (a) return 1;\n  return 2;\n}\n'
            'export const g = (a: number) => a;\n'
            'export class B {\n  constructor() {\n    if (1) { this.x = 1; }\n  }\n  x = 0;\n}\n',
            '.ts', 'f001')
        self.assertEqual(sorted(g['why'] for g in gaps), ['constructor', 'no braces', 'no braces'])
        self.assertEqual(where(placements), [('f', 'enter', 1)])


if __name__ == '__main__':
    unittest.main()
