"""The live enclosure: when it closes, what it leaves by name, and that it holds on any number of processors."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'skills/legis/scripts'))
READY = all((ROOT/'skills'/m/'scripts').is_dir() for m in ('supergit', 'horus'))
if READY:
    import enclosure
    import mechanical
    import slices


def scope(spec, name):
    store = Path(tempfile.mkdtemp())/'ast'
    slices.admit((ROOT/'tests/rows'/f'{spec}.md').read_text(), store, 'test')
    book = mechanical.opened(store, 'card:' + name)
    rows = enclosure.Rows(book, name)
    cases = [tuple(e['run']) if rows.kept else (tuple(e['run'][-1]),) for e in book['examples']]
    return book, rows, enclosure.rivals(book, name, rows), [*{repr(c): c for c in cases}.values()]


def named(wrong, found, *endings):
    return sorted(wrong[i][0] for i, e in found['endings'].items() if e in endings)


@unittest.skipUnless(READY, 'Supergit and Horus are not beside Legis')
class Enclosure(unittest.TestCase):
    def test_the_fee_and_the_fare_close_with_every_wrong_version_told(self):
        for spec, name in (('parking', 'Fee'), ('ride-card', 'Fare')):
            _, rows, wrong, cases = scope(spec, name)
            found = enclosure.enclose(rows, wrong, cases)
            self.assertEqual({*found['endings'].values()}, {'told'}, name)
            self.assertEqual(len(found['endings']), len(wrong))

    def test_rows_about_tables_lists_and_text_close_too(self):
        for name in ('Name', 'Pick', 'Store'):
            _, rows, wrong, cases = scope('drawer', name)
            found = enclosure.enclose(rows, wrong, cases)
            self.assertEqual({*found['endings'].values()}, {'told'}, name)

    def test_what_no_input_tells_apart_is_proven_so(self):
        _, rows, wrong, cases = scope('parking', 'Duration')
        found = enclosure.enclose(rows, wrong, cases)
        self.assertEqual(len(named(wrong, found, 'same')), 5)
        enclosure.prove(rows, wrong, found)
        self.assertEqual(len(named(wrong, found, 'proven')), 5)
        self.assertEqual(named(wrong, found, 'same', 'open'), [])

    def test_the_card_closes_and_finds_the_refused_top_up_that_clears_the_rides(self):
        _, rows, wrong, cases = scope('ride-card', 'Card')
        found = enclosure.enclose(rows, wrong, cases)
        self.assertIn('R03.2-Card: `raise OverflowError` count changes on a refusal', named(wrong, found, 'told'))
        self.assertEqual(named(wrong, found, 'same', 'proven', 'open'), [
            'R03.1-Card: `type(cents) not in (int,)` a bool is accepted',
            'R05.2-Card: `raise OverflowError` last changes on a refusal'])

    def test_the_trimmed_suite_still_tells_all_and_keeps_the_rows_own_cases(self):
        _, rows, wrong, cases = scope('ride-card', 'Card')
        found = enclosure.enclose(rows, wrong, cases)
        kept = enclosure.trimmed(rows, wrong, found)
        told = {i for i, e in found['endings'].items() if e == 'told'}
        self.assertEqual(set().union(*(shown for _, shown in kept)), told)
        self.assertLessEqual({*map(repr, cases)}, {repr(run) for run, _ in kept})
        self.assertLess(len(kept), len(found['runs']))

    def test_the_suite_is_the_same_on_any_number_of_processors(self):
        _, rows, wrong, cases = scope('ride-card', 'Card')
        one, more = (enclosure.enclose(rows, wrong, cases, cores=n) for n in (1, 3))
        self.assertEqual(one, more)

    def test_the_shared_run_strikes_off_what_separate_runs_strike_off(self):
        _, rows, wrong, _ = scope('ride-card', 'Card')
        sieve, marks = enclosure.Sieve(rows, wrong), enclosure.Marks(rows)
        texts = [code if hole is None else rows.source({hole: code}) for _, hole, code in wrong]
        alone, right = [enclosure.Alone(rows, t) for t in texts], enclosure.Alone(rows, rows.source())
        for seed in range(40):
            run = enclosure.tree(rows, marks, seed)
            self.assertEqual(sieve.feed(run), {i for i, a in enumerate(alone) if repr(a(*run)) != repr(right(*run))}, run)

    def test_every_change_of_the_sieve_is_told(self):
        _, rows, wrong, cases = scope('parking', 'Fee')
        states = []
        enclosure.enclose(rows, wrong, cases, tell=states.append)
        left = [len(s['alive']) for s in states]
        self.assertEqual((left, left[-1]), (sorted(left, reverse=True), 0))


if __name__ == '__main__':
    unittest.main()
