import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import cli
import render
import store


class Tasks(unittest.TestCase):
    def test_add_appends(self):
        self.assertEqual(len(cli.add([], "a")), 1)

    def test_add_keeps_text(self):
        self.assertEqual(cli.add([], "write")[0].text, "write")

    def test_list_marks_open(self):
        self.assertEqual(cli.list_tasks([store.Task("a")]), ["[ ] a"])

    def test_list_marks_done(self):
        self.assertEqual(cli.list_tasks([store.Task("a", True)]), ["[x] a"])

    def test_done_sets_flag(self):
        self.assertTrue(cli.done([store.Task("a")], 0)[0].done)

    def test_archive_drops_done(self):
        self.assertEqual([t.text for t in cli.archive([store.Task("a", True), store.Task("b")])], ["b"])

    def test_archive_command_is_registered(self):
        self.assertIn("archive", cli.COMMANDS)

    def test_help_names_commands(self):
        self.assertIn("list", cli.HELP)

    def test_compact_drops_done_tasks(self):
        self.assertEqual(len(store.compact([store.Task("a", True)])), 0)

    def test_compact_keeps_open_tasks(self):
        self.assertEqual(len(store.compact([store.Task("a")])), 1)

    def test_save_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "t.json")
            store.save(path, [store.Task("a", True)])
            self.assertEqual(store.load(path)[0].text, "a")

    def test_render_line(self):
        self.assertEqual(render.line(store.Task("a")), "- a")


if __name__ == "__main__":
    unittest.main()
