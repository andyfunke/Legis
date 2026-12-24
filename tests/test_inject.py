import json, os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'skills/legis/scripts'))
import inject as I


def ch(key, file, old, new):
    return dict(key=key, file=file, old=old, new=new)


class Inject(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)

    def tearDown(self):
        self.dir.cleanup()

    def put(self, name, data):
        (self.root/name).write_bytes(data)

    def get(self, name):
        return (self.root/name).read_bytes()

    def test_one_character(self):
        self.put('a.py', b'LIMIT = 80\nprint(LIMIT)\n')
        rec = I.apply_group(self.root, [ch('k1', 'a.py', 'LIMIT = 80', 'LIMIT = 81')])
        self.assertEqual(self.get('a.py'), b'LIMIT = 81\nprint(LIMIT)\n')
        self.assertEqual((rec[0]['edits'], rec[0]['deleted'], rec[0]['inserted'], rec[0]['byte_at']),
                         (1, 1, 1, [9]))

    def test_append_at_end(self):
        self.put('a.py', b'x = 1\n')
        rec = I.apply_group(self.root, [ch('k1', 'a.py', '', 'y = 2\n')])
        self.assertEqual(self.get('a.py'), b'x = 1\ny = 2\n')
        self.assertEqual((rec[0]['edits'], rec[0]['deleted'], rec[0]['inserted'], rec[0]['byte_at']),
                         (1, 0, 6, [6]))

    def test_create_file(self):
        I.apply_group(self.root, [ch('k1', 'new/t.py', '', 'ok = 1\n')])
        self.assertEqual(self.get('new/t.py'), b'ok = 1\n')

    def test_non_ascii_and_bom(self):
        self.put('a.txt', '\ufeffcafé ☕ naïve\n'.encode('utf-8'))
        rec = I.apply_group(self.root, [ch('k1', 'a.txt', 'naïve', 'naive')])
        self.assertEqual(self.get('a.txt'), '\ufeffcafé ☕ naive\n'.encode('utf-8'))
        self.assertEqual((rec[0]['deleted'], rec[0]['inserted']), (1, 1))
        self.assertEqual(rec[0]['byte_at'], [len('\ufeffcafé ☕ na'.encode('utf-8'))])   # bytes, not characters

    def test_windows_line_endings(self):
        self.put('a.py', b'def f():\r\n    return 1\r\n\r\nx = 2\r\n')
        I.apply_group(self.root, [ch('k1', 'a.py', 'def f():\n    return 1\n', 'def f():\n    return 2\n')])
        data = self.get('a.py')
        self.assertEqual(data, b'def f():\r\n    return 2\r\n\r\nx = 2\r\n')
        self.assertEqual(data.count(b'\n'), data.count(b'\r\n'))

    def test_old_text_twice_stops_and_writes_nothing(self):
        self.put('a.py', b'a = 1\na = 1\n')
        with self.assertRaises(I.Stop) as caught:
            I.apply_group(self.root, [ch('k7', 'a.py', 'a = 1', 'a = 2')])
        self.assertEqual(caught.exception.key, 'k7')
        self.assertIn('found 2 times', caught.exception.why)
        self.assertEqual(self.get('a.py'), b'a = 1\na = 1\n')

    def test_stale_old_text_stops_before_later_changes_and_files(self):
        self.put('a.py', b'a = 1\n')
        self.put('b.py', b'b = 1\n')
        with self.assertRaises(I.Stop) as caught:
            I.apply_group(self.root, [ch('k1', 'a.py', 'a = 1', 'a = 2'),
                                      ch('k2', 'b.py', 'b = 9', 'b = 2')])
        self.assertEqual(caught.exception.key, 'k2')
        self.assertEqual((self.get('a.py'), self.get('b.py')), (b'a = 1\n', b'b = 1\n'))   # the group is whole or nothing

    def test_changes_to_one_file_in_order(self):
        self.put('a.py', b'def f():\n    return 1\n')
        I.apply_group(self.root, [ch('k1', 'a.py', 'return 1', 'return 1 + 1'),
                                  ch('k2', 'a.py', '1 + 1', '2')])          # k2's old text is k1's new text
        self.assertEqual(self.get('a.py'), b'def f():\n    return 2\n')

    def test_mixed_endings_stop(self):
        self.put('a.py', b'a = 1\r\nb = 2\n')
        with self.assertRaises(I.Stop):
            I.apply_group(self.root, [ch('k1', 'a.py', 'a = 1', 'a = 3')])
        self.assertEqual(self.get('a.py'), b'a = 1\r\nb = 2\n')

    def test_not_utf8_stops(self):
        self.put('a.bin', b'\xff\xfe\x00')
        with self.assertRaises(I.Stop):
            I.apply_group(self.root, [ch('k1', 'a.bin', 'x', 'y')])

    def test_only_differing_characters_are_written(self):
        self.put('a.py', b'def f(x):\n    return x + 1  # keep   this  spacing\n')
        rec = I.apply_group(self.root, [ch('k1', 'a.py', 'def f(x):\n    return x + 1  # keep   this  spacing\n',
                                           'def f(x):\n    return x + 2  # keep   this  spacing\n')])
        self.assertEqual((rec[0]['edits'], rec[0]['deleted'], rec[0]['inserted']), (1, 1, 1))

    def test_write_changed_fixes_line_endings(self):
        self.put('a.py', b'def f():\r\n    return 1\r\n')
        I.write_changed(self.root/'a.py', b'def f():\n    return 2\n')       # a repair typed with LF
        self.assertEqual(self.get('a.py'), b'def f():\r\n    return 2\r\n')

    def test_cli_stop_prints_key(self):
        self.put('a.py', b'a = 1\n')
        (self.root/'c.json').write_text(json.dumps([ch('k9', 'a.py', 'zzz', 'y')]))
        self.assertEqual(I.main([str(self.root), str(self.root/'c.json')]), 2)

    def test_overlapping_old_text_counts_as_more_than_once(self):
        self.put('a.txt', b'aaaa\n')
        with self.assertRaises(I.Stop) as stop:
            I.apply_group(self.root, [ch('k', 'a.txt', 'aaa', 'b')])
        self.assertIn('found 2 times', stop.exception.why)
        self.assertEqual(self.get('a.txt'), b'aaaa\n')

    def test_two_names_for_one_file_are_applied_in_order_and_written_once(self):
        (self.root/'sub').mkdir()
        self.put('a', b'x=1\ny=1\n')
        I.apply_group(self.root, [ch('k1', 'a', 'x=1', 'x=2'), ch('k2', 'sub/../a', 'y=1', 'y=2')])
        self.assertEqual(self.get('a'), b'x=2\ny=2\n')

    def test_write_changed_fills_an_empty_file(self):
        self.put('e.txt', b'')
        I.write_changed(self.root/'e.txt', b'x=1\n')
        self.assertEqual(self.get('e.txt'), b'x=1\n')

    @unittest.skipIf(os.name == 'nt', 'POSIX modes')
    def test_a_new_file_honours_the_umask_and_an_old_file_keeps_its_mode(self):
        self.put('old.txt', b'a\n')
        os.chmod(self.root/'old.txt', 0o640)
        before = os.umask(0o077)
        try:
            I.apply_group(self.root, [ch('k1', 'new.txt', '', 'x\n'), ch('k2', 'old.txt', 'a', 'b')])
        finally:
            os.umask(before)
        self.assertEqual(os.stat(self.root/'new.txt').st_mode & 0o777, 0o600)
        self.assertEqual(os.stat(self.root/'old.txt').st_mode & 0o777, 0o640)


if __name__ == '__main__':
    unittest.main()
