import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'skills/legis/scripts'))
import book                                                          # noqa: E402
from keys import Store                                               # noqa: E402

NODES = [
    dict(kind='op', name='make'), dict(kind='op', name='use'),
    dict(kind='out', name='make.value', op='make'),
    dict(kind='in', name='use.value', op='use'),
    dict(kind='out', name='use.result', op='use'),
    dict(kind='edge', name='make.value to use.value', **{'from': '@out make.value'},
         to='@in use.value', recipient='@op use'),
]


@unittest.skipUnless(os.environ.get('SUPERGIT'), 'set SUPERGIT to supergit hashing.py')
class Book(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.refs = book.build(NODES, self.root, 'demo')

    def test_every_hash_holds_and_the_loose_end_is_a_gap(self):
        self.assertEqual(book.check(self.root), ([], ['output with no recipient: use.result']))

    def test_one_line_checks_alone_and_resolves(self):
        ref = self.refs['in use.value']
        self.assertIn(ref + '\t', book.entry(self.root, 'use'))
        self.assertEqual(json.loads(Store(self.root).get(ref))['name'], 'use.value')

    def test_an_edited_line_is_a_fault(self):
        path = self.root/'book.txt'
        path.write_text(path.read_text().replace('"op":"use"', '"op":"usf"', 1))
        self.assertTrue(book.check(self.root)[0])

    def test_an_unknown_reference_is_refused(self):
        with self.assertRaises(LookupError):
            Store(self.root).get('demo:' + '0' * 20 + '@' + '0' * 64)

    def test_a_short_call_reads_into_steps_and_a_repeat(self):
        rules = [dict(kind='rule', name='a ^', subject='a', token='^', op='a.up'),
                 dict(kind='rule', name='a v', subject='a', token='v', op='a.down'),
                 dict(kind='rule', name='a look', subject='a', token='look', op=None),
                 dict(kind='rule', name='again', subject='*', token='><', max_rounds=4)]
        book.build(rules, self.root/'grammar', 'demo')
        read = book.parse(self.root/'grammar', 'a ^v><')
        self.assertEqual(read['steps'], ['a.up', 'a.down'])
        self.assertEqual(read['repeat'], dict(over=['a.up', 'a.down'], max_rounds=4))
        self.assertEqual(book.parse(self.root/'grammar', 'a look v')['undefined'], ['look'])
        with self.assertRaises(ValueError):
            book.parse(self.root/'grammar', 'a >< ^')

    def test_the_entry_of_a_rule_with_steps_carries_each_step(self):
        nodes = [dict(kind='op', name='a.up'), dict(kind='op', name='a.down'),
                 dict(kind='rule', name='both', steps=['a.up', 'a.down'])]
        book.build(nodes, self.root/'steps', 'demo')
        lines = book.entry(self.root/'steps', 'both').splitlines()
        self.assertEqual([json.loads(l.split('\t', 1)[1])['name'] for l in lines], ['both', 'a.up', 'a.down'])

    def test_marked_entries_cut_out_and_join_again_with_the_same_hashes(self):
        nodes = [dict(kind='op', name='a.up'), dict(kind='in', name='a.up.x', op='a.up', outside=['owner'])]
        book.build(nodes, self.root/'m', 'demo')
        marked = self.root/'book.md'
        self.assertEqual(book.mark(self.root/'m', marked), 2)
        refs = list(book.load(marked)[1])
        blocks = [book.cut(marked, r.partition('@')[0]) for r in refs]
        self.assertEqual(blocks, [book.cut(marked, r) for r in refs])
        joined = self.root/'joined.md'
        joined.write_text('<!-- namespace demo -->\n' + ''.join(reversed(blocks)), encoding='utf-8')
        self.assertEqual(book.load(joined)[2], book.load(marked)[2])
        self.assertEqual(book.check(joined), ([], []))
        joined.write_text(joined.read_text().replace('"owner"', '"other"'), encoding='utf-8')
        self.assertTrue(book.check(joined)[0])
        with self.assertRaises(LookupError):
            book.cut(joined, next(r for r in refs if book.load(marked)[1][r]['kind'] == 'in'))
        joined.write_text(joined.read_text().replace('<!-- end ', '<!-- ended ', 1), encoding='utf-8')
        with self.assertRaises(ValueError):
            book.load(joined)

    def test_the_shipped_pages_list_every_operator_once_and_match_the_entries(self):
        references = Path(__file__).resolve().parents[1]/'skills/legis/references'
        entries = references/'book.md'
        self.assertEqual(book.check_views(entries, references/'views.json', references), [])
        for name in ('by-stage.md', 'by-patron.md'):
            text = (references/name).read_text(encoding='utf-8')
            (self.root/name).write_text(text.replace('### ada.checkpoint', '### gone', 1), encoding='utf-8')
        self.assertTrue(book.check_views(entries, references/'views.json', self.root))

    def test_walk_reaches_the_piece_and_names_a_break(self):
        store = Store(self.root)
        piece = store.put('demo', 'piece', 'rule', 'the rule')
        made = store.put('demo', 'value', 'code', 'code')
        lost = store.put('demo', 'value', 'other', 'other')
        (self.root/'pieces.json').write_text(json.dumps([piece]))
        store.put('demo', 'transform', 'one', book.dump(
            {'in': [piece], 'out': [made], 'op': 'make', 'step': 'a#1'}))
        self.assertEqual(book.walk(self.root, made)[1], [])
        self.assertIn(lost, book.walk(self.root, lost)[1][0])


if __name__ == '__main__':
    unittest.main()
