"""Born red, born green: planted tests of every kind. Each bad one must be rejected for its own
reason, each good one kept, and a mark must stop fitting the moment anything it hashes changes."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]/'skills/legis/scripts'
sys.path.insert(0, str(SCRIPTS))
import born                                                           # noqa: E402

FIXTURES = Path(__file__).resolve().parent/'born_fixtures'
NODE = shutil.which('node') is not None

PYTHON = {
    'test_calc.Good.test_add': 'BORN_RED',
    'test_calc.Good.test_parse_rejects': 'BORN_RED',
    'test_calc.Good.test_counter': 'BORN_RED',
    'test_calc.Good.test_ids_exact': 'BORN_RED',
    'test_calc.Extra.test_support_good': 'BORN_GREEN',
    'test_calc.Extra.test_declared_crash': 'BORN_RED',
    'test_calc.Bad.test_crash_on_empty': 'BORN_RED',     # dies on nothing, passes right, fails wrong
    'test_calc.More.test_cherry_picked_decoy': 'BORN_RED',  # the known gap: a convenient decoy
    'test_calc.Bad.test_always_true': 'born_green',
    'test_calc.Bad.test_name_exists': 'born_green',
    'test_calc.Bad.test_swallows': 'born_green',
    'test_calc.Bad.test_weak_not_equal': 'born_green',
    'test_calc.Bad.test_skips': 'skips',
    'test_calc.Bad.test_wrong_reason': 'rejects_right',
    'test_calc.Bad.test_over_strict': 'rejects_right',
    'test_calc.Bad.test_length_only': 'passes_wrong',
    'test_calc.Bad.test_decoy_same': 'no_witness',
    'test_calc.Bad.test_no_witness': 'no_witness',
    'test_calc.More.test_typo_name': 'crash',
    'test_calc.Good.test_missing_case': 'unwritten',
    'case:a case nobody wrote': 'unwritten',
}
PATCH = {
    'test_p.P.test_keep_good': 'BORN_GREEN',
    'test_p.P.test_change_good': 'BORN_RED',
    'test_p.P.test_keep_vacuous': 'passes_wrong',
    'test_p.P.test_keep_fails_base': 'keep_not_green',
    'test_p.P.test_change_green_on_base': 'born_green',
    'test_p.P.test_change_crash_unnamed': 'crash',
}
TYPESCRIPT = {
    'good: adds': 'BORN_RED',
    'bad: always true': 'born_green',
    'bad: only a function': 'born_green',
    'bad: swallows': 'born_green',
    'bad: skipped': 'skips',
    'bad: wrong reason': 'rejects_right',
    'bad: weak type only': 'passes_wrong',
}


class Planted(unittest.TestCase):
    def run_fixture(self, name):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = Path(temp.name)/name
        shutil.copytree(FIXTURES/name, folder)
        subprocess.run([sys.executable, '-B', str(SCRIPTS/'born.py'), str(folder/'feature.json'),
                        '--out', str(folder/'out')], capture_output=True, check=False)
        report = json.loads(next((folder/'out').glob('born-*.json')).read_text())
        return folder, report

    @staticmethod
    def seen(report):
        return {m['test']: m['verdict'] if m['verdict'] != 'REJECT' else m['reason']
                for m in report['marks']}

    def test_python_planted_tests(self):
        _, report = self.run_fixture('planted')
        self.assertEqual(self.seen(report), PYTHON)

    def test_patch_mode_keeps_and_changes(self):
        _, report = self.run_fixture('patch')
        self.assertEqual(self.seen(report), PATCH)

    @unittest.skipUnless(NODE, 'node is not installed')
    def test_typescript_planted_tests(self):
        _, report = self.run_fixture('ts')
        self.assertEqual(self.seen(report), TYPESCRIPT)

    def test_marks_fit_only_the_files_they_were_made_from(self):
        folder, report = self.run_fixture('planted')
        files = [folder/'tests/test_calc.py', folder/'tests/support.py']
        witness = [folder/'witness.json']
        cases = ['adds two numbers', 'a case nobody wrote']
        self.assertEqual(born.check(files, witness, report, cases)['invalid'], [])
        self.assertIn('the report did not use the enumerated case list',
                      born.check(files, witness, report, ['adds two numbers'])['invalid'])
        # the test is edited after the mark
        text = (folder/'tests/test_calc.py').read_text()
        (folder/'tests/test_calc.py').write_text(text.replace('add(2, 3), 5)', 'add(2, 3), 5)  # x', 1))
        found = born.check(files, witness, report)['invalid']
        self.assertTrue(any('changed after the mark' in x for x in found), found)
        (folder/'tests/test_calc.py').write_text(text)
        # the wrong answer is edited after the mark
        data = json.loads(witness[0].read_text())
        data['tests']['test_calc.Good.test_add']['wrong'][0]['files']['pkg/calc.py'] += '# x\n'
        witness[0].write_text(json.dumps(data))
        found = born.check(files, witness, report)['invalid']
        self.assertTrue(any('witness file changed' in x for x in found), found)

    def test_a_missing_mark_or_missing_witness_is_invalid(self):
        folder, report = self.run_fixture('planted')
        files = [folder/'tests/test_calc.py']
        report['marks'] = [m for m in report['marks'] if m['test'] != 'test_calc.Good.test_add']
        found = born.check(files, [folder/'witness.json'], report)['invalid']
        self.assertTrue(any('test_add: no mark' in x for x in found), found)
        self.assertEqual(born.check(files, [], report)['invalid'], ['no witness file'])

    def test_a_test_that_stays_green_with_nothing_built_is_never_accepted(self):
        _, report = self.run_fixture('planted')
        accepted = {m['test'] for m in report['marks'] if m['verdict'] == 'BORN_RED'}
        for test in ('test_always_true', 'test_name_exists', 'test_swallows', 'test_skips'):
            self.assertNotIn('test_calc.Bad.' + test, accepted)


class InTheReport(unittest.TestCase):
    def test_a_test_without_an_accepted_mark_is_unmarked_and_blocks_green(self):
        import report
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/'src/pkg').mkdir(parents=True)
            (root/'src/pkg/calc.py').write_text('def add(a, b):\n    return a + b\n')
            (root/'tests').mkdir()
            (root/'tests/test_a.py').write_text(
                'import unittest\nfrom pkg.calc import add\n\n\nclass T(unittest.TestCase):\n'
                '    def test_one(self):\n        self.assertEqual(add(1, 2), 3)\n\n'
                '    def test_two(self):\n        self.assertEqual(add(2, 2), 4)\n')
            marks = dict(marks=[dict(test='test_a.T.test_one', verdict='BORN_RED')])
            (root/'born.json').write_text(json.dumps(marks))
            plan = dict(features=[dict(name='f', tests=str(root/'tests'), source=[str(root/'src')],
                                       modules=['pkg/calc.py'], born=str(root/'born.json'))])
            rows = report.attach_born(plan, [dict(feature='f', test='test_a.T.test_one'),
                                             dict(feature='f', test='test_a.T.test_two')])
            self.assertEqual([r['born'] for r in rows], ['BORN_RED', 'unmarked'])


if __name__ == '__main__':
    unittest.main()
