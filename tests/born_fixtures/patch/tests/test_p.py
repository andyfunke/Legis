import unittest
from pkg.calc import add, sub


class P(unittest.TestCase):
    def test_keep_good(self):
        self.assertEqual(sub(5, 2), 3)

    def test_keep_vacuous(self):
        self.assertTrue(True)

    def test_keep_fails_base(self):
        self.assertEqual(sub(5, 2), 4)

    def test_change_good(self):
        self.assertEqual(add(1, 2, 3), 6)

    def test_change_green_on_base(self):
        self.assertEqual(add(1, 2), 3)

    def test_change_crash_unnamed(self):
        self.assertEqual(add(1, 2, 3), 6)
