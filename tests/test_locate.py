"""Planted faults in both languages: is the right function named. TypeScript needs TYPESCRIPT: the installed package path."""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skills/legis/scripts'))
import locate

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

class Planted:
    language = files = failing = None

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

    def placed(self, test='failing'):
        """(the function a message names or None, the functions the failing test entered)."""
        source = locate.Source(self.root, ['tests'])
        _, out, err = locate.command(getattr(self, test), self.root)
        named = next((source.at(*at) for at in locate.frames(source, out + err, self.root)), None)
        return named, locate.touched(source, self.failing, self.root)

    def edit(self, old, new):
        path = self.root/next(iter(self.files))
        self.assertIn(old, path.read_text())
        path.write_text(path.read_text().replace(old, new))

    def test_an_assertion_in_the_test_names_no_function_but_the_trace_has_them(self):
        named, entered = self.placed()
        self.assertIsNone(named)
        self.assertEqual({n.split('::')[1] for n in entered}, {'total', 'helper'})


class Python(Planted, unittest.TestCase):
    language, files = 'python', PYTHON
    failing = f'"{sys.executable}" -B -m unittest tests.test_total'

    def test_an_error_raised_inside_a_function_names_it(self):
        self.edit('result = 0\n', 'result = None\n')
        self.assertEqual(self.placed()[0], 'app/money.py::total')

    def test_importing_a_module_does_not_count_as_running_its_first_function(self):
        self.edit('helper(item)\n', 'item\n')
        self.assertEqual(self.placed()[1], ['app/money.py::total'])

    def test_a_parse_error_still_lands_on_its_function(self):
        self.edit('helper(item)\n', 'helper(item\n')
        self.assertEqual(self.placed()[0], 'app/money.py::total')


@unittest.skipUnless(os.environ.get('TYPESCRIPT') and shutil.which('node'), 'needs node and TYPESCRIPT')
class TypeScript(Planted, unittest.TestCase):
    language, files = 'typescript', TYPESCRIPT
    failing = 'node --experimental-strip-types --no-warnings --test tests/total.test.ts'

    def test_an_error_thrown_inside_a_function_names_it(self):
        self.edit('let result = 0;', 'let result = 0; (null as any).x;')
        self.assertEqual(self.placed()[0], 'app/money.ts::total')


if __name__ == '__main__':
    unittest.main()
