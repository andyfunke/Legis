"""The shared types and ports of a specification, written out by script."""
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
| Notes | a | - | `get(id: Id): Note; drop(id: Id): void` |
'''


class Contracts(unittest.TestCase):
    def test_both_languages_get_every_type_and_operation(self):
        with tempfile.TemporaryDirectory() as temp:
            spec = Path(temp)/'spec.md'
            spec.write_text(SPEC)
            done = subprocess.run([sys.executable, '-B', str(SCRIPT), str(spec), temp],
                                  capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertIn('missing 0', done.stdout)
            python = (Path(temp)/'contracts/__init__.py').read_text()
            typed = (Path(temp)/'contracts/index.ts').read_text()
            self.assertIn('from_: str', python)
            self.assertIn('export interface Notes', typed)


if __name__ == '__main__':
    unittest.main()
