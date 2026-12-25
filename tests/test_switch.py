"""The deadman's switch between the two Testgens: which one writes what, and when it switches."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skills/legis/scripts'))
import switch


class Switch(unittest.TestCase):
    def test_a_scope_without_rows_goes_straight_to_english(self):
        r = switch.resolve(False, None, {'kept': ['P01']})
        self.assertEqual(r['route'], 'english')
        self.assertEqual(r['missing'], 'all')
        self.assertEqual(r['writers'], {'P01': 'english'})

    def test_a_clean_mechanical_run_is_kept_and_english_does_not_run(self):
        r = switch.resolve(True, {'cases': 3, 'cut': [], 'rejected': [], 'kept': ['t_a', 't_b']})
        self.assertEqual(r['route'], 'mechanical')
        self.assertEqual(r['writers'], {'t_a': 'mechanical', 't_b': 'mechanical'})

    def test_an_open_item_switches_and_keeps_the_finished_tests(self):
        mech = {'cases': 4, 'cut': ['R05'], 'rejected': ['t_c'], 'kept': ['t_a', 't_b']}
        r = switch.resolve(True, mech, {'kept': ['p03_fee']})
        self.assertEqual(r['route'], 'english')
        self.assertEqual(r['missing'], ['R05', 't_c'])
        self.assertEqual(r['writers'], {'t_a': 'mechanical', 't_b': 'mechanical', 'p03_fee': 'english'})
        self.assertIn('left 2 open', r['why'])

    def test_a_mechanical_error_switches_the_whole_scope(self):
        r = switch.resolve(True, {'error': 'write failed'}, {'kept': ['p01']})
        self.assertEqual((r['route'], r['missing']), ('english', 'all'))
        self.assertIn('write failed', r['why'])

    def test_no_answer_from_mechanical_switches_the_whole_scope(self):
        self.assertEqual(switch.resolve(True, None, {'kept': []})['route'], 'english')

    def test_english_failing_too_holds_the_scope_by_name(self):
        r = switch.resolve(True, {'cases': 2, 'cut': ['R01']}, {'error': 'no sentence admitted'})
        self.assertEqual(r['route'], 'held')
        self.assertIn('also failed', r['why'])

    def test_no_case_is_a_sign_of_trouble(self):
        self.assertEqual(switch.resolve(True, {'cases': 0})['route'], 'english')

    def test_turned_off_is_english_alone_whatever_the_rows_and_the_mechanical_run_say(self):
        mech = {'cases': 3, 'cut': [], 'rejected': [], 'kept': ['t_a']}
        r = switch.resolve(True, mech, {'kept': ['p01']}, enabled=False)
        self.assertEqual((r['route'], r['missing']), ('english', 'all'))
        self.assertEqual(r['writers'], {'p01': 'english'})
        self.assertIn('turned off', r['why'])

    def test_an_english_test_that_lets_a_survivor_through_leaves_its_row_open(self):
        mech = {'cases': 4, 'cut': ['R05', 'R06'], 'rejected': [], 'kept': ['t_a']}
        r = switch.resolve(True, mech, {'kept': ['p03_fee'], 'unclosed': {'R05': ['the cap is 2001']}})
        self.assertEqual((r['route'], r['missing']), ('held', ['R05']))
        self.assertEqual(r['writers'], {'t_a': 'mechanical', 'p03_fee': 'english'})
        self.assertIn('R05', r['why'])
        self.assertEqual(switch.resolve(True, mech, {'kept': ['p03_fee'], 'unclosed': {}})['route'], 'english')


if __name__ == '__main__':
    unittest.main()
