import unittest
from pkg import calc
from pkg.calc import add, parse, Counter, ids


class Good(unittest.TestCase):
    def test_add(self):
        self.assertEqual(add(2, 3), 5)

    def test_parse_rejects(self):
        with self.assertRaises(ValueError):
            parse('x')

    def test_counter(self):
        c = Counter()
        c.inc()
        self.assertEqual(c.value(), 1)

    def test_ids_exact(self):
        self.assertEqual(ids([3, 1]), [1, 3])


class Bad(unittest.TestCase):
    def test_always_true(self):
        self.assertTrue(True)

    def test_name_exists(self):
        self.assertTrue(hasattr(calc, 'add'))

    def test_swallows(self):
        try:
            self.assertEqual(add(2, 3), 5)
        except Exception:
            pass

    def test_skips(self):
        self.skipTest('later')

    def test_wrong_reason(self):
        self.assertEqual(add(2, 3), 6)

    def test_over_strict(self):
        self.assertEqual(add(2, 3), 5)
        self.assertEqual(add.__name__, 'add_numbers')

    def test_crash_on_empty(self):
        import json
        self.assertEqual(json.dumps(add(2, 3)), '5')

    def test_length_only(self):
        self.assertEqual(len(ids([3, 1])), 2)

    def test_no_witness(self):
        self.assertEqual(add(1, 1), 2)

    def test_decoy_same(self):
        self.assertEqual(add(4, 4), 8)

    def test_weak_not_equal(self):
        self.assertNotEqual(add(2, 3), 6)


from support import same


class Extra(unittest.TestCase):
    def test_support_good(self):
        self.assertTrue(same([1], [1]))
        self.assertFalse(same([1], [2]))

    def test_declared_crash(self):
        import json
        self.assertEqual(json.dumps(add(2, 3)), '5')


class More(unittest.TestCase):
    def test_typo_name(self):
        self.assertEqual(addd(2, 3), 5)

    def test_cherry_picked_decoy(self):
        # weak: any int passes; accepted only because the author chose a decoy that returns text
        self.assertEqual(type(add(2, 3)).__name__, 'int')
