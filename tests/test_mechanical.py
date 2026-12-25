"""Mechanical Testgen with the live enclosure: what it hands on, what it leaves open, and how English closes a row."""
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_enclosure import READY, ROOT
from test_built import CARD
if READY:
    import mechanical
    import slices
SCRIPT = ROOT/'skills/legis/scripts/mechanical.py'


@unittest.skipUnless(READY, 'Supergit and Horus are not beside Legis')
class Mechanical(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.at = Path(folder.name)

    def admit(self, spec, *change):
        text = (ROOT/'tests/rows'/f'{spec}.md').read_text()
        self.assertTrue(not change or change[0] in text)
        slices.admit(text.replace(*change) if change else text, self.at/'ast', 'test')

    def run_(self, *args, **more):
        done = subprocess.run([sys.executable, '-B', SCRIPT, *map(str, args)], capture_output=True, text=True, **more)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def cases(self, scope):
        self.run_('cases', self.at/'ast', scope, '--out', self.at/'out')
        return [json.loads((self.at/'out'/f'{n}.json').read_text()) for n in ('cases', 'open', 'enclosure', 'suite')]

    def test_a_closed_scope_leaves_nothing_open_and_its_suite_is_green_on_a_right_card(self):
        self.admit('ride-card')
        tree, open_, sieve, suite = self.cases('card:Card')
        self.assertEqual((open_, sieve['verdict'], sieve['alive']), ([], 'closed', []))
        self.assertEqual(len(sieve['same']), 2)
        (self.at/'card.py').write_text(CARD)
        inventory = mechanical.inventory('card:Card', tree, 'source')
        (self.at/'record.json').write_text(json.dumps(inventory))
        self.run_('write', self.at/'ast', 'card:Card', '--cases', self.at/'record.json', '--out', self.at/'tests')
        for text, code in ((CARD, 0), (CARD.replace('        raise OverflowError\n    balance +=', '        global count\n        count = 0\n        raise OverflowError\n    balance +='), 1)):
            text = text.replace('        global count\n', '').replace('    global balance\n', '    global balance, count\n', 1)
            (self.at/'card.py').write_text(text)
            done = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', self.at/'tests'],
                                  env={**os.environ, 'PYTHONPATH': str(self.at)}, capture_output=True, text=True)
            self.assertEqual(done.returncode, code, done.stderr[-500:])

    def test_rows_about_tables_lists_and_text_get_their_suite(self):
        self.admit('drawer')
        for name, module, swap in (('Name', 'name', ("' (2)'", "' (3)'")), ('Pick', 'pick', ('>= least', '> least')),
                                   ('Store', 'store', ('size < 0', 'size < -1'))):
            scope = 'card:' + name
            tree, open_, sieve, _ = self.cases(scope)
            self.assertEqual((open_, sieve['verdict']), ([], 'closed'), name)
            (self.at/'record.json').write_text(json.dumps(mechanical.inventory(scope, tree, 'source')))
            self.run_('write', self.at/'ast', scope, '--cases', self.at/'record.json', '--out', self.at/name)
            right = mechanical.versions.module(mechanical.opened(self.at/'ast', scope), name)
            self.assertIn(swap[0], right)
            for text, code in ((right, 0), (right.replace(*swap), 1)):
                (self.at/f'{module}.py').write_text(text)
                done = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', self.at/name],
                                      env={**os.environ, 'PYTHONPATH': str(self.at)}, capture_output=True, text=True)
                self.assertEqual(done.returncode, code, done.stderr[-900:])

    def test_a_faulty_row_is_open_by_name_and_goes_on_with_its_key_and_sentence(self):
        self.admit('parking', '150 * ceil(minutes / 30)', '100 * ceil(minutes / 30)')
        _, open_, sieve, _ = self.cases('card:Fee')
        self.assertEqual(sieve['verdict'], 'open')
        row = next(r for r in open_ if r['row'] == 'R04.1-Fee')
        self.assertTrue(row['key'] and row['epoch'])
        self.assertIn('150 cents for each started block', row['sentence'])

    def test_a_search_that_is_stopped_leaves_its_survivors_open_with_their_modules(self):
        self.admit('ride-card')
        book = mechanical.opened(self.at/'ast', 'card:Card')
        found = mechanical.suite(book, 'card:Card', stop=lambda: True)
        rows = mechanical.left(book, 'card:Card', found)
        alive = [s for r in rows for s in r['survivors']]
        self.assertTrue(alive and all(s['right'].keys() == s['wrong'].keys() and s['right'] != s['wrong'] for s in alive))
        self.assertEqual({w for w, e in found['endings'].items() if e == 'open'}, {s['why'] for s in alive})
        self.assertTrue(found['tests'])                                     # what it had found is kept

    def test_a_terminated_search_still_writes_what_it_has(self):
        self.admit('ride-card')
        work = subprocess.Popen([sys.executable, '-B', SCRIPT, 'cases', self.at/'ast', 'card:Card', '--out', self.at/'out'],
                                stderr=subprocess.PIPE, text=True)
        while not (self.at/'out/enclosure.json').exists() and work.poll() is None:
            time.sleep(.01)
        work.send_signal(signal.SIGTERM)
        self.assertEqual((work.wait(60), work.stderr.read()), (0, ''))
        work.stderr.close()
        self.assertIn(json.loads((self.at/'out/enclosure.json').read_text())['verdict'], ('open', 'closed'))
        self.assertTrue((self.at/'out/open.json').exists())

    def test_english_closes_a_row_only_with_a_test_that_strikes_its_survivor_off(self):
        right, wrong = 'def fee(m):\n    return min(m, 9)\n', 'def fee(m):\n    return min(m, 10)\n'
        (self.at/'open.json').write_text(json.dumps([dict(row='R05', survivors=[dict(
            why='9 becomes 10', right={'fee.py': right}, wrong={'fee.py': wrong})])]))
        (self.at/'tests').mkdir()
        for given, left in ((8, {'R05': ['9 becomes 10']}), (10, {}), (11, {})):
            (self.at/'tests/test_fee.py').write_text(
                f'import unittest\nimport fee\n\n\nclass F(unittest.TestCase):\n    def test_a(self):\n'
                f'        self.assertEqual(fee.fee({given}), {min(given, 9)})\n')
            self.assertEqual(json.loads(self.run_('closes', self.at/'open.json', self.at/'tests')), left)

    def test_a_row_whose_case_contradicts_its_code_leaves_the_tests_of_its_operation_out(self):
        self.admit('parking', '150 * ceil(minutes / 30)', '100 * ceil(minutes / 30)')
        tree, open_, _, _ = self.cases('card:Fee')
        with self.assertRaisesRegex(ValueError, 'no case'):                 # a wrong expectation is never frozen
            mechanical.inventory('card:Fee', tree, 'source')
        self.assertTrue(open_)

    def test_the_rubric_rows_of_an_epoch_are_not_rows_as_code(self):
        row = dict(kind='row', row=['RB-01-Fee', 'R04'])
        self.assertFalse(mechanical.coded(dict(row, columns=['Row', 'Identity', 'Scope', 'Positive'])))
        self.assertTrue(mechanical.coded(dict(row, columns=['Row', 'Operation', 'Kind', 'When', 'Declares'])))

    def test_the_whole_application_reads_its_own_rows_and_english_reads_what_it_read_before(self):
        self.admit('parking')
        st = slices.Store(self.at/'ast')
        own = {p['row'][0] for p in mechanical.packet(st, 'ROOT') if mechanical.coded(p) and p['row'][0].endswith('-ROOT')}
        self.assertTrue(own)
        self.assertFalse(own & {p['row'][0] for p in slices.packet(st, 'ROOT')[1] if p['kind'] == 'row'})
        self.assertEqual(mechanical.packet(st, 'Fee'), slices.packet(st, 'Fee')[1])

    def test_a_step_runs_from_its_frame_and_a_failure_is_an_answer(self):
        self.admit('parking')
        frame = dict(do='cases', store=str(self.at/'ast'), scope='card:Fee', folder=str(self.at/'step'), script=dict(path=str(SCRIPT)))
        beats = []
        done = mechanical.perform(frame, active=beats.append)
        self.assertTrue(beats and set(beats) == {'tool'})
        record = mechanical.inventory('card:Fee', json.loads(Path(done['value']).read_text()), 'source')
        (self.at/'record.json').write_text(json.dumps(record))
        laid = mechanical.perform(dict(frame, do='write', cases=str(self.at/'record.json')), self.at/'laid')
        self.assertEqual({Path(f).parent for f in laid['files']}, {(self.at/'laid').resolve()})
        lost = mechanical.perform(dict(frame, scope='card:Nobody'))
        self.assertIsNone(lost['value'])
        self.assertTrue(lost['error'])

    def test_no_fixed_number_bounds_the_search(self):
        text = SCRIPT.read_text() + SCRIPT.with_name('enclosure.py').read_text()
        for word in ('SEARCH', 'WALKS', 'RUNS', 'WIDER', '20000', 'range(4)'):
            self.assertNotIn(word, text)


if __name__ == '__main__':
    unittest.main()
