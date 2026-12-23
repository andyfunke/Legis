"""Needs SUPERGIT: the path of Supergit's hashing.py from the pinned Patron."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skills/legis/scripts'))
import slices
from keys import Store

SPEC = '''# Toy

R01 • Root • maker. Build the toy. Uses R02.
R02 • Order • all epochs. Keep order.
R03 • Painting • painter. Paint as the Rest section says.

### Epoch table

| Epoch | Contract |
|---|---|
| maker | none ~ WidgetId ~ make ~ Maker |
| painter | maker ~ WidgetId ~ paint ~ Painter |

### Shared types

| Type | Definition |
|---|---|
| WidgetId | `string` |
| Colour | `enum` |
| Unused | `int` |

### Typed ports

| Port | Producer | Operations |
|---|---|---|
| Maker | maker | `make(): WidgetId` |
| Painter | painter | `paint(id: WidgetId, c: Colour): void` |

### Interface use

| Consumer | Producer | Port |
|---|---|---|
| painter | maker | Maker |

### Ownership

| Epoch | Path | Rules |
|---|---|---|
| maker | src/maker/ | R02 |
| painter | src/painter/ | R02 R03 |

### Rubric rows

| Row | Decision |
|---|---|
| RB-01-maker | made |
| RB-02-painter | painted |

### Rest

Let it dry.
'''


class Slices(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)

    def admit(self, text=SPEC, name='a', **more):
        return slices.admit(text, self.dir/name, 'toy', **more)

    def text(self, epoch, name='a'):
        return slices.packet(self.dir/name, epoch)[1]

    def test_pieces_rebuild_the_spec_and_every_one_is_used_or_listed(self):
        index = self.admit()
        store = Store(self.dir/'a')
        self.assertEqual(''.join(store.get(r) for r in index['pieces']), SPEC)
        used = {r for refs in index['packets'].values() for r in refs}
        self.assertEqual(used | set(index['unassigned']), set(index['pieces']))
        self.assertEqual(index['gaps'], [])

    def test_a_packet_holds_what_the_epoch_reaches_and_not_the_whole_spec(self):
        self.admit()
        maker, painter = self.text('maker'), self.text('painter')
        for part in ('| maker | src/maker/', '| WidgetId |', 'R02 •', '| RB-01-maker |'):
            self.assertIn(part, maker)
        for part in ('| Colour |', 'R03 •', 'RB-02', 'Let it dry', '| Unused |'):
            self.assertNotIn(part, maker)
        for part in ('| Maker | maker |', '| Colour |', 'R03 •', 'Let it dry', '| RB-02-painter |'):
            self.assertIn(part, painter)
        for name in ('maker', 'painter', 'ROOT'):
            self.assertLess(len(self.text(name)), len(SPEC))

    def test_the_manifest_comes_from_the_epoch_table(self):
        found = slices.manifest(SPEC, 'toy')
        self.assertEqual(found['cards'], ['maker', 'painter'])
        self.assertEqual([c['id'] for c in found['crossings']], ['maker:painter'])

    def test_a_removed_rule_stops_dispatch(self):
        index = self.admit(SPEC.replace('R02 • Order • all epochs. Keep order.\n', ''))
        self.assertIn('missing rule R02', index['gaps'])
        with self.assertRaisesRegex(LookupError, 'missing rule R02'):
            self.text('maker')

    def test_a_missing_type_rubric_row_or_epoch_is_a_gap(self):
        gaps = self.admit(SPEC.replace('| RB-02-painter | painted |\n', ''), required=['ghost'])['gaps']
        self.assertEqual(gaps, ['ghost: no epoch row in the specification', 'painter: no rubric row'])

    def test_an_edit_changes_only_the_keys_and_epochs_that_use_the_piece(self):
        a = self.admit()
        b = self.admit(SPEC.replace('Let it dry.', 'Let it dry twice.'), name='b')
        # The root position holds every rule, so it reaches what R03 names as well.
        self.assertEqual(slices.changed(self.dir/'a', self.dir/'b'), ['ROOT', 'painter'])
        moved = set(a['pieces']) ^ set(b['pieces'])
        self.assertEqual(len(moved), 2)
        self.assertEqual(len({r.split('@')[0] for r in moved}), 1, 'same key, new revision')

    def test_altered_stored_piece_is_refused(self):
        index = self.admit()
        revision = index['pieces'][1].split('@')[1]
        (self.dir/'a/objects'/revision).write_text('something else')
        with self.assertRaisesRegex(LookupError, 'content changed'):
            Store(self.dir/'a').get(index['pieces'][1])

    def test_doctrine_is_cut_to_the_operator(self):
        path = self.dir/'PROCEDURE.md'
        path.write_text('# P\nintro\n## 1. Admit a charter\nx\n## 2. Reduce\ny\n'
                        '## Hard rules\nz\n## CC-01.1 · Convergence recovery\nw\n')
        cut = lambda op: slices.doctrine(path, 'p', op, self.dir/'d')[1]
        self.assertNotIn('Reduce', cut('hecate.enumerate'))
        self.assertIn('Hard rules', cut('hecate.enumerate'))
        self.assertIn('Reduce', cut('megistus.code'))
        self.assertNotIn('Convergence recovery', cut('megistus.code'))
        self.assertIn('Convergence recovery', cut('horus.intervene'))


if __name__ == '__main__':
    unittest.main()
