"""The loom check names one step or says it cannot; never-built needs a missing declared operation."""
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]/'skills/legis/scripts'
sys.path.insert(0, str(SCRIPTS))
import backup
from test_audit import SLICE

LANE = 'Build/card:a'


def step(at, op='x', status='settled', out=(), lane=LANE, **more):
    paths = {name: name + '.py' for name in out}
    return dict(step=f'e1/{lane}/{at}#1', op=op, status=status, paths=paths,
                out=[n + '@1' for n in out], **more)


class Loom(unittest.TestCase):
    def test_one_writer_before_a_red_test_run_is_named(self):
        path = [step('05', out=['m']), step('06', 'horus.run_suite', 'failed')]
        found = backup.loom(path, [], set())
        self.assertEqual((found['verdict'], found['node'], found['mechanical']),
                         ('located', f'e1/{LANE}/05#1', True))

    def test_a_gate_pass_does_not_clear_a_writer_a_test_then_refutes(self):
        path = [step('05', out=['m']), step('08'), step('09', 'horus.run_suite', 'failed')]
        self.assertEqual(backup.loom(path, [], {LANE + '/08'})['node'], f'e1/{LANE}/05#1')

    def test_two_writers_and_no_check_between_them_cannot_be_told_apart(self):
        path = [step('03', out=['m']), step('05', out=['n']),
                step('06', 'horus.run_suite', 'failed')]
        found = backup.loom(path, [], set())
        self.assertEqual((found['verdict'], found['node']), ('cannot tell', None))
        self.assertIn('any of', found['why'])

    def test_nodes_with_no_check_of_their_own_cannot_tell(self):
        found = backup.loom([step('03', out=['m']), step('05', out=['n'])], [], set())
        self.assertEqual(found['verdict'], 'cannot tell')

    def test_all_parts_pass_and_the_crossing_fails_cannot_tell(self):
        lane = 'Build/edge:a-b'
        path = [step('05', out=['m']), step('06', 'horus.run_suite'),
                step('02', 'horus.run_suite', 'failed', lane=lane)]
        found = backup.loom(path, [], set())
        self.assertEqual((found['verdict'], found['why']),
                         ('cannot tell', 'a crossing failed while its parts passed'))

    def test_a_gap_in_the_record_cannot_tell(self):
        self.assertEqual(backup.loom([], ['unresolved ref'], set())['verdict'], 'cannot tell')

    def test_only_a_mechanical_build_failure_with_no_spec_gap_may_be_repaired(self):
        path = [step('05', out=['m']), step('06', 'horus.run_suite', 'failed')]
        found = backup.loom(path, [], set())
        self.assertTrue(backup.repairable(found, []))
        self.assertFalse(backup.repairable(found, [dict(address=LANE + '/09')]))  # any step of it
        judged = backup.loom([step('05', out=['m']), step('09', status='failed')], [], set())
        self.assertFalse(backup.repairable(judged, []))


class NeverBuilt(unittest.TestCase):
    def decide(self, product, test='import a\nassert a.ping() == 1\n', suffix='.py', sliced=SLICE):
        with tempfile.TemporaryDirectory() as temp:
            t, p = Path(temp)/'test_a.py', Path(temp)/('a' + suffix)
            t.write_text(test)
            p.write_text(product)
            nodes = dict(d=step('03', lane='Testgen/card:a', scope='card:a'),
                         n=step('09', 'megistus.code', scope='card:a'))
            nodes['d']['paths'], nodes['n']['paths'] = dict(k=str(t)), dict(m=str(p))
            return backup.never_built(nodes, 'a', sliced)

    def test_the_file_exists_and_the_operation_is_missing(self):
        self.assertTrue(self.decide('def send(note):\n    pass\n'))

    def test_the_operation_exists_but_is_wrong(self):
        self.assertFalse(self.decide('def ping():\n    return 2\n'))

    def test_the_test_asks_for_something_no_declared_type_has(self):
        self.assertFalse(self.decide('X = 1\n', 'import a\nassert a.ping().colour\n'))

    def test_a_language_the_check_cannot_read_stays_locked(self):
        self.assertFalse(self.decide('export const x = 1', suffix='.ts'))

    def test_a_lane_that_never_reached_code_stays_locked(self):
        nodes = dict(d=step('03', lane='Testgen/card:a', scope='card:a'))
        self.assertFalse(backup.never_built(nodes, 'a', SLICE))

    def test_no_keyed_slice_stays_locked(self):
        self.assertFalse(self.decide('X = 1\n', sliced=None))


if __name__ == '__main__':
    unittest.main()
