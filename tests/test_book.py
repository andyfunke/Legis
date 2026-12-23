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
