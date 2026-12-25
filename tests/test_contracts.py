"""The shared types and ports of a specification, written out by script.
The compiler tests need pyright and tsc on PATH and are skipped without them."""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1]/'skills/legis/scripts/contracts_gen.py'
SPEC = '''# Toy

### Shared types

| Type | Definition |
|---|---|
| Id | `string` |
| Kind | `enum{from, to}` |
| Note | `{id: Id; from: string; tags: string[]; due: int?}` |

### Typed ports

| Port | Producer | Note | Operations |
|---|---|---|---|
| Notes | a | - | `get(id: Id): Note; drop(id: Id): void; find(id: Id, tag: string?, limit: int): Note[]` |
'''
REFUSAL = '| Refusal | `{code: string; detail: string}` |\n'
REFUSING = SPEC.replace('| Note |', REFUSAL + '| Note |', 1)
USE = '''
### Interface use

| Consumer | Producer | Port | Operations used |
|---|---|---|---|
| b | a | Notes | get |
| c | a | Notes | get, drop |
| c | a | Notes | find |
'''
PYTHON = '''from contracts import Note, Notes, Refusal, is_refusal

def tags(notes: Notes) -> list[str] | Refusal:
    note = notes.get('1')
    %sreturn note.tags
'''
TYPED = '''import { isRefusal, type Notes, type Refusal } from './contracts/index.ts';

export function tags(notes: Notes): string[] | Refusal {
  const note = notes.get('1');
  %sreturn note.tags;
}
'''


class Contracts(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, text, code=0):
        spec = self.root/'spec.md'
        spec.write_text(text)
        done = subprocess.run([sys.executable, '-B', str(SCRIPT), str(spec), str(self.root)],
                              capture_output=True, text=True)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        out = self.root/'contracts'
        return (out/'__init__.py').read_text(), (out/'index.ts').read_text(), done.stdout

    def test_both_languages_get_every_type_and_operation(self):
        python, typed, said = self.write(SPEC)
        self.assertIn('missing 0', said)
        self.assertIn('from_: str', python)
        self.assertIn('export interface Notes', typed)

    def test_every_operation_may_be_refused(self):
        python, typed, _ = self.write(REFUSING)
        for line in ('def get(self, id: Id) -> Note | Refusal: ...', 'def drop(self, id: Id) -> None | Refusal: ...'):
            self.assertIn(line, python)
        for line in ('get(id: Id): Note | Refusal;', 'drop(id: Id): void | Refusal;'):
            self.assertIn(line, typed)

    def test_without_a_refusal_record_nothing_is_added(self):
        python, typed, _ = self.write(SPEC)
        self.assertNotIn('efusal', python + typed)

    def test_the_refusal_test_knows_a_refusal(self):
        self.write(REFUSING)
        spec = importlib.util.spec_from_file_location('toy_contracts', self.root/'contracts/__init__.py')
        toy = importlib.util.module_from_spec(spec)
        sys.modules['toy_contracts'] = toy
        self.addCleanup(sys.modules.pop, 'toy_contracts')
        spec.loader.exec_module(toy)
        self.assertTrue(toy.is_refusal(toy.Refusal('gone', 'no such note')))
        for other in (None, [], '', toy.Note('1', 'a', [], None)):
            self.assertFalse(toy.is_refusal(other))

    def test_a_record_shaped_like_a_refusal_is_named(self):
        said = self.write(REFUSING.replace('| Note |', '| Twin | `{code: string; detail: string}` |\n| Note |', 1), 1)[2]
        self.assertIn('a record that reads as a refusal: Twin', said)

    def test_a_record_with_more_fields_is_no_twin(self):
        self.write(REFUSING.replace('| Note |', '| Defect | `{code: string; detail: string; node: Id}` |\n| Note |', 1))

    def test_connections_list_each_port_once(self):
        self.write(REFUSING + USE)
        self.assertEqual(json.loads((self.root/'contracts/connections.json').read_text()),
                         {'b': [['a', 'Notes']], 'c': [['a', 'Notes']]})

    def test_a_connection_to_an_unknown_port_is_named(self):
        said = self.write(REFUSING + USE.replace('| b | a | Notes |', '| b | a | Nothing |'), 1)[2]
        self.assertIn('port Nothing used by b', said)

    @unittest.skipUnless(shutil.which('pyright'), 'needs pyright')
    def test_python_compiler_sees_an_unchecked_refusal(self):
        self.write(REFUSING)
        code = self.root/'feature.py'
        for guard, clean in (('', False), ('if is_refusal(note): return note\n    ', True)):
            code.write_text(PYTHON % guard)
            done = subprocess.run(['pyright', str(code)], cwd=self.root, capture_output=True, text=True)
            self.assertEqual(done.returncode == 0, clean, done.stdout)
            self.assertEqual('Cannot access attribute "tags" for class "Refusal"' in done.stdout, not clean, done.stdout)

    @unittest.skipUnless(shutil.which('tsc'), 'needs tsc')
    def test_typescript_compiler_sees_an_unchecked_refusal(self):
        self.write(REFUSING)
        code = self.root/'feature.ts'
        for guard, clean in (('', False), ('if (isRefusal(note)) return note;\n  ', True)):
            code.write_text(TYPED % guard)
            done = subprocess.run(['tsc', '--noEmit', '--strict', '--target', 'es2022', '--module', 'nodenext',
                                   '--allowImportingTsExtensions', str(code)], cwd=self.root, capture_output=True, text=True)
            self.assertEqual(done.returncode == 0, clean, done.stdout)
            self.assertEqual("Property 'tags' does not exist on type 'Refusal'" in done.stdout, not clean, done.stdout)


if __name__ == '__main__':
    unittest.main()
