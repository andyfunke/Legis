"""Planted faults in both languages. TypeScript needs TYPESCRIPT: the installed package path."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skills/legis/scripts'))
import spot_heal

# total() is planted with an off-by-one; report() reads it and relies on it returning an int.
PYTHON = {
    'app/money.py': 'def helper(x):\n    return x\n\n\ndef total(items):\n    result = 0\n'
                    '    for item in items[1:]:\n        result += helper(item)\n    return result\n'
                    '\n\ndef report(items):\n    return "%d items cost %d" % (len(items), total(items))\n',
    'tests/test_total.py': 'import unittest\nfrom app.money import total\n\n\nclass T(unittest.TestCase):\n'
                           '    def test_total(self):\n        self.assertEqual(total([1, 2]), 3)\n',
    'tests/test_report.py': 'import unittest\nfrom app.money import report\n\n\nclass R(unittest.TestCase):\n'
                            '    def test_report(self):\n        self.assertEqual(report([]), "0 items cost 0")\n',
}
TYPESCRIPT = {
    'app/money.ts': 'export function helper(x: number): number {\n  return x;\n}\n\n'
                    'export function total(items: number[]): number {\n  let result = 0;\n'
                    '  for (const item of items.slice(1)) result += helper(item);\n  return result;\n}\n\n'
                    'export function report(items: number[]): string {\n'
                    '  return items.length + " items cost " + total(items).toFixed(0);\n}\n',
    'tests/total.test.ts': 'import test from "node:test";\nimport assert from "node:assert";\n'
                           'import { total } from "../app/money.ts";\n'
                           'test("total", () => assert.strictEqual(total([1, 2]), 3));\n',
    'tests/report.test.ts': 'import test from "node:test";\nimport assert from "node:assert";\n'
                            'import { report } from "../app/money.ts";\n'
                            'test("report", () => assert.strictEqual(report([]), "0 items cost 0"));\n',
}
PATCHES = dict(
    python=dict(
        wrong='def total(items):\n    result = 0\n    for item in items:\n        result -= item\n    return result\n',
        same='def total( items ):\n    # reformatted and renamed\n    acc = 0\n    for thing in items:\n        acc -= thing\n    return acc\n',
        breaks='def total(items):\n    return str(sum(items)) if not items else sum(items)\n',
        right='def total(items):\n    return sum(helper(item) for item in items)\n',
        extra='def total(items):\n    return sum(items)\n\ndef helper(x):\n    return 0\n'),
    typescript=dict(
        wrong='export function total(items: number[]): number {\n  let result = 0;\n  for (const item of items) result -= item;\n  return result;\n}',
        same='export function total(items: number[]): number {\n  // reformatted and renamed\n  let acc = 0;\n  for (const thing of items)\n    acc -= thing;\n  return acc\n}',
        breaks='export function total(items: number[]): number {\n  return (items.length ? items.reduce((a, b) => a + b, 0) : "0") as number;\n}',
        right='export function total(items: number[]): number {\n  return items.reduce((a, b) => a + helper(b), 0);\n}',
        extra='export function total(items: number[]): number {\n  return 3;\n}\nexport function helper(x: number) { return 0; }'))


class Planted:
    language = files = failing = suite = None

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.root = self.dir/'project'
        for name, text in self.files.items():
            path = self.root/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        (self.root/'package.json').write_text('{"type": "module"}')

    def heal(self, *rounds, cap=3, pick=True):
        """A fake model: round n returns the named patches; a pick names total()."""
        script = self.dir/'propose.py'
        (self.dir/'rounds.json').write_text(json.dumps(
            [[PATCHES[self.language][n] for n in names] for names in rounds]))
        script.write_text(
            'import json, sys\nfrom pathlib import Path\nhere = Path(__file__).parent\n'
            'asked = here/"asked.json"\nseen = json.loads(asked.read_text()) if asked.exists() else []\n'
            'seen.append(json.load(sys.stdin)); asked.write_text(json.dumps(seen))\n'
            'rounds = json.loads((here/"rounds.json").read_text())\n'
            'print(json.dumps(dict(patches=rounds[min(len(seen), len(rounds)) - 1])))\n')
        chooser = self.dir/'pick.py'
        chooser.write_text('import json, sys\nnames = [c["node"] for c in json.load(sys.stdin)["candidates"]]\n'
                           'print(json.dumps(dict(node=next(n for n in names if n.endswith("::total")))))\n')
        return spot_heal.heal(self.root, self.failing, self.suite, ['tests'],
                              f'"{sys.executable}" "{script}"',
                              pick=f'"{sys.executable}" "{chooser}"' if pick else None, cap=cap)

    def asked(self):
        return json.loads((self.dir/'asked.json').read_text())

    def dispositions(self, record):
        return [a['disposition'] for r in record['rounds'] for a in r['attempts']]

    def source(self):
        return (self.root/next(iter(self.files))).read_text()

    def test_heals_the_right_node_and_nothing_outside_it(self):
        before = self.source()
        record = self.heal(['wrong', 'same', 'breaks', 'extra', 'right'])
        self.assertEqual(record['status'], 'healed', record)
        self.assertTrue(record['node'].endswith('::total'), record['node'])
        self.assertEqual(self.dispositions(record),
                         ['failed', 'repeat', 'failed', 'refused', 'accepted'])
        why = [a.get('why', '') for a in record['rounds'][0]['attempts']]
        self.assertTrue(why[2].startswith('suite failed'), 'fixed the test but broke a reader')
        head = before[:before.index('total(items')].rsplit('\n', 1)[0]
        tail = before[before.index('report(items'):]
        self.assertTrue(self.source().startswith(head) and self.source().endswith(tail))
        for name, text in self.files.items():
            if name.startswith('tests/'):
                self.assertEqual((self.root/name).read_text(), text)

    def test_next_round_sees_only_failed_patches_and_why(self):
        record = self.heal(['wrong'], ['same', 'right'])
        self.assertEqual(record['status'], 'healed')
        first, second = self.asked()
        self.assertEqual(first['failed'], [])
        self.assertEqual([f['patch'] for f in second['failed']], [PATCHES[self.language]['wrong']])
        self.assertIn('helper', ''.join(second['callees']))
        self.assertIn('report', ''.join(second['readers']))
        self.assertEqual(self.dispositions(record), ['failed', 'repeat', 'accepted'])

    def test_cap_sets_the_node_aside_and_leaves_it_unchanged(self):
        before = self.source()
        record = self.heal(['wrong'], ['breaks'], ['right'], cap=2)
        self.assertEqual((record['status'], record['why']), ('set_aside', 'cap of 2 rounds'))
        self.assertEqual(self.source(), before)

    def test_a_round_of_repeats_closes_the_route(self):
        record = self.heal(['wrong'], ['same'], ['right'])
        self.assertEqual((record['status'], record['why']),
                         ('set_aside', 'only repeats: no changed premise'))
        self.assertEqual(len(self.asked()), 2)

    def test_without_a_pick_an_assertion_in_the_test_names_no_node(self):
        record = self.heal(['right'], pick=False)
        self.assertEqual(record['status'], 'no_node', record)
        self.assertEqual({c.split('::')[1] for c in record['candidates']}, {'total', 'helper'})


class Python(Planted, unittest.TestCase):
    language, files = 'python', PYTHON
    failing = f'"{sys.executable}" -B -m unittest tests.test_total'
    suite = f'"{sys.executable}" -B -m unittest tests.test_total tests.test_report'

    def test_an_error_raised_inside_the_node_locates_it_without_a_pick(self):
        path = self.root/'app/money.py'
        path.write_text(path.read_text().replace('result = 0\n', 'result = None\n'))
        record = self.heal(['right'], pick=False)
        self.assertEqual((record['status'], record['located_by']), ('healed', 'trace'), record)

    def test_importing_a_module_does_not_count_as_running_its_first_function(self):
        path = self.root/'app/money.py'
        path.write_text(path.read_text().replace('helper(item)\n', 'item\n'))
        record = self.heal(['right'], pick=False)
        self.assertEqual((record['status'], record['located_by']),
                         ('healed', 'only node touched'), record)

    def test_a_parse_error_still_lands_on_its_function(self):
        path = self.root/'app/money.py'
        path.write_text(path.read_text().replace('helper(item)\n', 'helper(item\n'))
        record = self.heal(['right'], pick=False)
        self.assertEqual((record['status'], record['node']), ('healed', 'app/money.py::total'), record)


class PythonWindows(Python):
    """The same planted fault in a file that uses Windows line endings."""

    def setUp(self):
        super().setUp()
        for name, text in self.files.items():
            (self.root/name).write_bytes(text.replace('\n', '\r\n').encode())

    def test_a_repair_keeps_every_line_ending(self):
        path = self.root/'app/money.py'
        record = self.heal(['right'])
        self.assertEqual(record['status'], 'healed', record)
        data = path.read_bytes()
        self.assertIn(b'sum(helper(item) for item in items)', data)
        self.assertEqual(data.count(b'\n'), data.count(b'\r\n'), 'a bare line feed was left in the file')
        self.assertEqual(data.count(b'\r'), data.count(b'\r\n'))


@unittest.skipUnless(os.environ.get('TYPESCRIPT') and shutil.which('node'), 'needs node and TYPESCRIPT')
class TypeScript(Planted, unittest.TestCase):
    language, files = 'typescript', TYPESCRIPT
    node = 'node --experimental-strip-types --no-warnings --test'
    failing = node + ' tests/total.test.ts'
    suite = node + ' tests/total.test.ts tests/report.test.ts'

    def test_an_error_thrown_inside_the_node_locates_it_without_a_pick(self):
        path = self.root/'app/money.ts'
        path.write_text(path.read_text().replace('let result = 0;', 'let result = 0; (null as any).x;'))
        record = self.heal(['right'], pick=False)
        self.assertEqual((record['status'], record['located_by']), ('healed', 'trace'), record)


if __name__ == '__main__':
    unittest.main()
