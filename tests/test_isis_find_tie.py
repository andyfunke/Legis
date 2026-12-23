"""The finder, the tie checks and the tombstone tests, on the tasks fixture. No model."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "skills/legis/scripts"
FIXTURE = HERE / "fixtures/tasks"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(FIXTURE))
import isis_find as F    # noqa: E402
import knot as K         # noqa: E402
import oracle_refs       # noqa: E402
import tie as T          # noqa: E402
import tombtests         # noqa: E402


def copy():
    folder = tempfile.TemporaryDirectory()
    root = Path(folder.name) / "tasks"
    shutil.copytree(FIXTURE, root, ignore=shutil.ignore_patterns("__pycache__", "oracle_refs.py"))
    return folder, root


class Fixture(unittest.TestCase):
    def test_twelve_tests_are_green(self):
        folder, root = copy()
        self.addCleanup(folder.cleanup)
        run = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=root,
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("Ran 12 tests", run.stderr)


class Find(unittest.TestCase):
    def test_finder_matches_the_hand_made_list(self):
        for symbol, expected in oracle_refs.EXPECTED.items():
            seams = F.expand(FIXTURE, [symbol])
            self.assertEqual({(s["file"], s["span"][0]) for s in seams}, expected, symbol)
            self.assertEqual({(s["file"], s["span"][0]) for s in seams if s["unknown"]},
                             oracle_refs.UNKNOWN[symbol], symbol)

    def test_deterministic_and_neighbors(self):
        a, b = F.expand(FIXTURE, ["store.archive"]), F.expand(FIXTURE, ["store.archive"])
        self.assertEqual(a, b)
        self.assertEqual([s["id"] for s in a], [f"S{i}" for i in range(1, len(a) + 1)])
        self.assertTrue(all(s["left"] or s["right"] for s in a if s["file"] != "tasks.cfg"))

    def test_index_lists_symbols(self):
        names = {s["symbol"] for s in F.index(FIXTURE)}
        self.assertTrue({"cli.add", "store.archive", "store.Task", "store.Task.text", "render.line"} <= names)

    def test_widen_adds_ring_two_once(self):
        k = K.open({"patch": "w"}, F.expand(FIXTURE, ["store.archive"]))
        more = F.widen(k, FIXTURE)
        self.assertTrue(more and all(s["ring"] == 2 for s in more))
        k = K.extend(k, more, 2)
        self.assertEqual(F.widen(k, FIXTURE), [])
        with self.assertRaises(K.Stop):
            K.extend(k, more, 3)


class Tie(unittest.TestCase):
    def setUp(self):
        self.folder, self.root = copy()
        self.addCleanup(self.folder.cleanup)
        seams = F.expand(self.root, ["store.archive"])
        self.knot = K.open({"patch": "tie"}, seams)
        ids = [s["id"] for s in seams if s["file"] == "store.py"]
        self.move = dict(id="M1", kind="remove", targets=["store.archive"], seams=ids, zone=None, made=False)
        self.knot = K.extend_moves(self.knot, [self.move], [])

    def test_removed_name_reader_is_a_failure(self):
        knot, failed = T.tie(self.root, self.knot)
        self.assertEqual(failed, ["M1"])
        self.assertTrue(all(s["status"] == K.OPEN for s in knot["seams"] if s["id"] in self.move["seams"]))
        self.assertTrue(knot["seams"][0]["reason"] or any(s["reason"] for s in knot["seams"]))

    def test_clean_removal_ties(self):
        cli = (self.root / "cli.py").read_text()
        cli = cli.replace("def archive(tasks):\n    return store.archive(tasks)\n\n\n", "")
        cli = cli.replace(', "archive": archive', "").replace("done, archive", "done")
        (self.root / "cli.py").write_text(cli)
        st = (self.root / "store.py").read_text()
        st = st.replace("def archive(tasks):\n    return [t for t in tasks if not t.done]\n\n\n", "")
        st = st.replace("return archive(tasks)", "return [t for t in tasks if not t.done]")
        (self.root / "store.py").write_text(st)
        (self.root / "README.md").write_text("# tasks\n")
        (self.root / "tasks.cfg").write_text("")
        (self.root / "tests/test_tasks.py").write_text("import unittest\n")
        knot, failed = T.tie(self.root, self.knot)
        self.assertEqual(failed, [])
        self.assertTrue(all(s["status"] == K.TIED for s in knot["seams"] if s["id"] in self.move["seams"]))

    def test_made_part_without_a_test_fails(self):
        move = dict(id="M2", kind="add", targets=["validate_title"], seams=[], zone=None, made=True)
        knot = K.extend_moves(K.open({"patch": "m"}, []), [move], [])
        _, failed = T.tie(self.root, knot, tests_by_move={"M2": []})
        self.assertEqual(failed, ["M2"])
        _, failed = T.tie(self.root, knot, tests_by_move={"M2": ["t1"]}, later_moves=[move])
        self.assertEqual(failed, [])

    def test_unparsable_file_is_a_failure(self):
        (self.root / "render.py").write_text("def line(:\n")
        _, failed = T.tie(self.root, self.knot)
        self.assertTrue(any(f.startswith("parse:render.py") for f in failed))


class Tombstones(unittest.TestCase):
    def removed_tree(self):
        folder, root = copy()
        self.addCleanup(folder.cleanup)
        cli = (root / "cli.py").read_text()
        cli = cli.replace('def archive(tasks):\n    return store.archive(tasks)\n\n\n', "")
        cli = cli.replace(', "archive": archive', "").replace("done, archive", "done")
        (root / "cli.py").write_text(cli)
        st = (root / "store.py").read_text()
        st = st.replace("def archive(tasks):\n    return [t for t in tasks if not t.done]\n\n\n", "")
        st = st.replace("return archive(tasks)", "return [t for t in tasks if not t.done]")
        (root / "store.py").write_text(st)
        (root / "README.md").write_text("# tasks\n")
        (root / "tasks.cfg").write_text("")
        files = tombtests.write({"forbid": [{"id": "F1", "name": "archive", "except": []}]})
        for path, text in files.items():
            (root / path).parent.mkdir(exist_ok=True)
            (root / path).write_text(text)
        return root

    def run_tombstones(self, root):
        return subprocess.run([sys.executable, "-B", "-m", "unittest", "-v", "tests.test_tombstone_F1"], cwd=root,
                              capture_output=True, text=True)

    def test_red_before_green_after(self):
        folder, root = copy()
        self.addCleanup(folder.cleanup)
        for path, text in tombtests.write({"forbid": [{"id": "F1", "name": "archive", "except": []}]}).items():
            (root / path).write_text(text)
        before = self.run_tombstones(root)
        self.assertNotEqual(before.returncode, 0)
        root = self.removed_tree()
        after = self.run_tombstones(root)
        self.assertEqual(after.returncode, 0, after.stderr)
        self.assertIn("Ran 4 tests", after.stderr)

    def test_a_returning_name_in_a_string_fails_test_three(self):
        root = self.removed_tree()
        (root / "render.py").write_text((root / "render.py").read_text() + 'NOTE = "archive soon"\n')
        run = self.run_tombstones(root)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("test_3_no_string_or_config_mention", run.stderr)
        self.assertNotIn("FAIL: test_1_no_definition", run.stderr)


if __name__ == "__main__":
    unittest.main()
