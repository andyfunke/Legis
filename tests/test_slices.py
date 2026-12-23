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


TOY = '''# Toy two

## I. Promise

Says nothing a worker needs.

## II. Rules

TY-R01 • Root • TY-P01 TY-P03. Join it.
TY-R02 • Import • TY-P01 to TY-P03. Apply uberspec 1.2 R05 and P21 (closure).
TY-R03 • Frozen rows • TY-P02. Use the table.

| Case | Total |
|---|---|
| one | 7 |

## III. Capability contracts

| Epoch | Contract |
|---|---|
| TY-P01 | - ~ a ~ first ~ A |
| TY-P02 | 01 ~ b ~ second ~ B |
| TY-P03 | 01,TY-P02 ~ c ~ third ~ C |

## IV. Wire and storage

- Everything is UTF-8.
'''

OTHER = '''# Other • 1.2

R05 • Spool • P21. Spool it.
R06 • Unused • P21. Never cited.

| Epoch | Contract |
|---|---|
| P21 | - ~ x ~ close ~ X |
'''


class Prefixed(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def admit(self, spec=TOY, cite=OTHER, name='s'):
        return slices.admit(spec, self.dir/name, 'toy', cite=cite)

    def sent(self, index, name):
        return ''.join(Store(self.dir/'s').get(r) for r in index['packets'][name])

    def test_each_epoch_holds_its_rules_and_only_the_cited_ones(self):
        index = self.admit()
        self.assertEqual(index['gaps'], [])
        one, two = self.sent(index, 'TY-P01'), self.sent(index, 'TY-P02')
        for text in ('TY-R01', 'TY-R02', 'R05 • Spool', '| P21 |', 'UTF-8'):
            self.assertIn(text, one)
        for text in ('TY-R03', 'Never cited', 'Says nothing'):
            self.assertNotIn(text, one)
        self.assertIn('| one | 7 |', two)
        self.assertIn('TY-R03', self.sent(index, 'ROOT'))
        self.assertNotIn('Says nothing', self.sent(index, 'ROOT'))
        self.assertTrue(slices.packet(self.dir/'s', 'TY-P02'))

    def test_short_numbers_are_prerequisites(self):
        edges = slices.manifest(TOY, 'toy')['crossings']
        self.assertEqual([c['id'] for c in edges],
                         ['TY-P01:TY-P02', 'TY-P01:TY-P03', 'TY-P02:TY-P03'])

    def test_unresolved_items_are_refused_by_name(self):
        def refused(item, spec=TOY, cite=OTHER, name='s'):
            gaps = self.admit(spec, cite, name)['gaps']
            self.assertTrue(any(item in g for g in gaps), (item, gaps))
            with self.assertRaises(LookupError):
                slices.packet(self.dir/name, 'TY-P01')
        refused('unresolved citation R99', TOY.replace('R05 and', 'R99 and'), name='a')
        refused('--cite', cite=None, name='b')
        refused('TY-P09', TOY.replace('TY-P01 TY-P03. Join', 'TY-P09. Join'), name='c')
        refused('unresolved prerequisite 08', TOY.replace('| 01 ~ b', '| 08 ~ b'), name='d')
        refused('missing rule TY-R04', TOY.replace('Join it.', 'Join it as TY-R05 says.'), name='e')
        with self.assertRaises(ValueError):
            slices.manifest(TOY.replace('| 01 ~ b', '| 08 ~ b'), 'toy')

    def test_an_epoch_with_no_rule_is_refused(self):
        spec = TOY.replace('TY-P01 to TY-P03. Apply', 'TY-P03. Apply').replace(
            'TY-P01 TY-P03. Join', 'TY-P03. Join')
        self.assertIn('TY-P01: no rule reaches it', self.admit(spec)['gaps'])


if __name__ == '__main__':
    unittest.main()
