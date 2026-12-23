"""The resolver, the fetch step, the queue and the suite runner. Needs SUPERGIT; TYPESCRIPT for TS."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]/'skills/legis/scripts'
sys.path.insert(0, str(SCRIPTS))
import fetch
import keys
import run_suite
import work_queue


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)

    def write(self, name, text):
        path = self.dir/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path


class Resolver(Folder):
    def test_the_recorded_index_is_current_and_lists_every_script(self):
        self.assertEqual(json.loads((SCRIPTS/'index.json').read_text()), keys.script_index())

    def test_a_script_changed_without_a_new_key_is_refused(self):
        copy = self.dir/'scripts'
        shutil.copytree(SCRIPTS, copy, ignore=shutil.ignore_patterns('__pycache__'))
        reference, path = keys.script('fetch.py', copy)
        path.write_text(path.read_text() + '# edited\n')
        with self.assertRaisesRegex(LookupError, 'changed without a new key'):
            keys.script('fetch.py', copy)
        with self.assertRaisesRegex(LookupError, 'unlisted'):
            keys.script('other.py', copy)


class Fetch(Folder):
    def test_locked_bytes_are_written_and_others_refused(self):
        repo = self.dir/'mirror/patron'
        self.write('mirror/patron/SKILL.md', 'the procedure\n')
        git = ['git', '-C', str(repo), '-c', 'user.name=t', '-c', 'user.email=t@t',
               '-c', 'commit.gpgsign=false']
        for args in (['init', '-q'], ['add', '-A'], ['commit', '-qm', 'one']):
            subprocess.run(git + args, check=True)
        commit = subprocess.check_output(git + ['rev-parse', 'HEAD'], text=True).strip()
        item = dict(sha256=hashlib.sha256(b'the procedure\n').hexdigest(),
                    source_path='SKILL.md', path='references/patrons/patron/PROCEDURE.md')
        lock = dict(skills=dict(patron=dict(repo='someone/patron', commit=commit,
                                            files={'SKILL.md': item})))
        self.write('lock.json', json.dumps(lock))
        self.assertEqual(fetch.fetch(self.dir/'lock.json', self.dir/'pkg', self.dir/'mirror'), [])
        self.assertTrue((self.dir/'pkg/references/patrons/patron/PROCEDURE.md').is_file())
        item['sha256'] = '0' * 64
        self.write('lock.json', json.dumps(lock))
        self.assertEqual(len(fetch.fetch(self.dir/'lock.json', self.dir/'no', self.dir/'mirror')), 1)
        self.assertFalse((self.dir/'no').exists())


class Queue(Folder):
    def test_a_request_is_claimed_once_and_its_reply_returns(self):
        reply = {}
        asking = threading.Thread(target=lambda: reply.update(
            work_queue.ask(self.dir, 'do it', dict(op='x'), poll=0.01, deadline=5)))
        asking.start()
        rows = []
        while not rows:
            rows = work_queue.claim(self.dir)
        self.assertEqual(work_queue.claim(self.dir), [])
        (self.dir/'work'/f'{rows[0]["id"]}.json').write_text('{"ok": 1}')
        work_queue.finish(self.dir, rows[0]['id'], 7)
        asking.join()
        self.assertEqual(reply, dict(ok=1, _tokens=7))


PY = 'import unittest\nfrom feature import double\n\nclass T(unittest.TestCase):\n'
TS = ('import test from "node:test";\nimport assert from "node:assert";\n'
      'import { double } from "../src/feature.ts";\n')


class Suites(Folder):
    def verdict(self, suite_name, suite, source_name, source):
        self.write(f'{self.id()}/suite/{suite_name}', suite)
        self.write(f'{self.id()}/source/{source_name}', source)
        root = self.dir/self.id()
        normal = run_suite.run(root/'suite', root/'source', [source_name])
        blank = run_suite.run(root/'suite', root/'source', [source_name], blank=True)
        self.assertEqual((root/'source'/source_name).read_text(), source)
        return run_suite.verdict(normal, blank)

    def test_python(self):
        body = '    def test_double(self):\n        self.assertEqual(double(2), 4)\n'
        self.assertEqual(self.verdict('test_f.py', PY + body, 'feature.py',
                                      'def double(x):\n    return x * 2\n'), 'PASS')

    @unittest.skipUnless(os.environ.get('TYPESCRIPT'), 'needs TYPESCRIPT')
    def test_typescript(self):
        source = 'export function double(x: number): number {\n  return x * 2;\n}\n'
        good = TS + 'test("double", () => assert.strictEqual(double(2), 4));\n'
        blind = TS + 'test("nothing", () => assert.ok(true));\n'
        self.assertEqual(self.verdict('f.test.ts', good, 'feature.ts', source), 'PASS')
        (self.dir/self.id()/'suite/f.test.ts').unlink()
        self.assertEqual(self.verdict('f.test.ts', blind, 'feature.ts', source),
                         'suite still passes with its module blanked')


if __name__ == '__main__':
    unittest.main()
