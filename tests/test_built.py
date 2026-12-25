"""The check of a built feature: planted additions are found, a harmless rewrite is not, nothing in the feature changes."""
import dataclasses
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_enclosure import READY, scope
if READY:
    import built

FEE = '''def fee_cents(minutes):
    if type(minutes) is not int or minutes < 0:
        raise ValueError('minutes')
    charge = -(-minutes // 30) * 150
    return min(charge, 2000)
'''
CARD = '''balance, count, last = 0, 0, None


def top_up(cents):
    global balance
    if type(cents) is not int or cents < 100 or cents > 5000:
        raise ValueError
    if balance + cents > 10000:
        raise OverflowError
    balance += cents
    return balance


def ride(price):
    global balance, count, last
    if type(price) is not int or price < 1:
        raise ValueError
    if price > balance:
        raise PermissionError
    balance, count, last = balance - price, count + 1, price
    return balance


def refund():
    global balance, last
    if last is None:
        raise LookupError
    if balance + last > 10000:
        raise OverflowError
    balance, last = balance + last, None
    return balance


def reset():
    global balance, count, last
    had, balance, count, last = balance, 0, 0, None
    return had


def rides():
    return count
'''
SUITE = '''import unittest
import fee


class Fee(unittest.TestCase):
    def test_a(self):
        for minutes, cents in ((0, 0), (1, 150), (30, 150), (31, 300), (390, 1950), (391, 2000), (1439, 2000)):
            self.assertEqual(fee.fee_cents(minutes), cents)

    def test_b(self):
        for minutes in (-1, True, 1.0):
            with self.assertRaises(ValueError):
                fee.fee_cents(minutes)
'''


@unittest.skipUnless(READY, 'Supergit and Horus are not beside Legis')
class Built(unittest.TestCase):
    def beside(self, spec, name, source, *change):
        rows = scope(spec, name)[1]
        self.assertTrue(not change or change[0] in source)
        return built.beside(rows, source.replace(*change, 1) if change else source)

    def test_a_right_feature_differs_nowhere(self):
        self.assertIsNone(self.beside('parking', 'Fee', FEE))
        self.assertIsNone(self.beside('ride-card', 'Card', CARD))

    def test_an_addition_that_changes_an_answer_comes_with_a_failing_call(self):
        end = '    return min(charge, 2000)'
        for new in ('    if minutes == 777: return 0\n' + end, '    return {777: 0}.get(minutes, min(charge, 2000))',
                    '    return min(charge, 2000 + minutes // 14400)'):
            found = self.beside('parking', 'Fee', FEE, end, new)
            self.assertNotEqual(found['want'], found['got'], new)

    def test_what_shows_only_after_many_calls_is_found(self):
        for old, new in (('count + 1, price', '(count + 1) & 255, price'),
                         ('    balance, count, last = b', '    if count == 49: price = 0\n    balance, count, last = b'),
                         ('    if balance + last', '    if count > 20: raise LookupError\n    if balance + last')):
            self.assertGreater(self.beside('ride-card', 'Card', CARD, old, new)['step'], 20)

    def test_a_whole_number_of_another_kind_is_not_let_through(self):
        found = self.beside('parking', 'Fee', FEE, 'type(minutes) is not int', 'not isinstance(minutes, int) or isinstance(minutes, bool)')
        self.assertIs(type(found['run'][0][1]), built.Whole)

    def test_the_surface_names_what_no_row_names(self):
        asked = scope('parking', 'Fee')[1].source()
        self.assertEqual(built.surface(FEE, asked), [])
        more = FEE.replace('(minutes):', '(minutes, rate=150):') + '    open("log")\n\n\ndef fee_euros(minutes):\n    import time\n'
        self.assertEqual(built.surface(more, asked), [('call', 'fee_cents(minutes, rate)'), ('call', 'fee_euros(minutes)'),
                                                      ('outside', 'open'), ('outside', 'time')])

    def test_a_feature_that_is_opened_first_is_asked_through_its_opening(self):
        import mechanical
        import slices
        rows = Path(__file__).resolve().parent/'rows'
        feature = (rows/'weaving.py').read_text()
        with tempfile.TemporaryDirectory() as at:
            slices.admit((rows/'weaving-simulator.md').read_text(), Path(at)/'ast', 'test')
            book = mechanical.opened(Path(at)/'ast', 'card:weaving')
        contracts = types.ModuleType('contracts')
        for name, fields in dict(LaunchOptions=['dataDir', 'seed'], Deck=['hooks', 'name', 'rows'], Refusal=['code', ('detail', str, '')],
                                 WeaveState=['broken', 'deck', 'hooks', 'nextRow', 'passes', 'picks', 'stops']).items():
            setattr(contracts, name, dataclasses.make_dataclass(name, fields, frozen=True))
        with mock.patch.dict(sys.modules, contracts=contracts):
            of = lambda source: built.beside(built.enclosure.Rows(book, 'weaving'), source, built.opener(book, 'weaving', source))
            self.assertIsNone(of(feature))
            self.assertEqual(of(feature.replace('count > 10000', 'count > 9999'))['run'][-1], ('weave', 10000))

    def test_an_open_piece_is_named_and_the_feature_stays_as_it_is(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, text in (('fee.py', FEE), ('test_fee.py', SUITE)):
                (Path(folder)/name).write_text(text)
            clean = built.open_pieces(f'{folder}/fee.py', folder, [folder])
            self.assertEqual((clean['tests'], clean['red'], clean['never_run']), (2, [], []))
            more = FEE.replace('    return min', '    if minutes == 777:\n        return 0\n    return min')
            found = built.open_pieces(f'{folder}/fee.py', folder, [folder], more)
            words = {w for _, w in found['open'] + found['never_run']} - {w for _, w in clean['open']}
            self.assertIn('taken out: return 0', words)
            self.assertIn('never: minutes == 777', words)
            self.assertEqual((Path(folder)/'fee.py').read_text(), FEE)


if __name__ == '__main__':
    unittest.main()
