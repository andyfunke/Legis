"""The Knot revisions and the station rule, on the four worked examples of the tasks fixture."""
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/legis/scripts"
sys.path.insert(0, str(SCRIPTS))
import knot as K       # noqa: E402
import order as O      # noqa: E402


def seam(i, kind, symbol=None, **more):
    return dict(id=i, kind=kind, file="f.py", span=[0, 1], symbol=symbol, **more)


def move(i, kind, targets, seams, **more):
    return dict(id=i, kind=kind, targets=targets, seams=seams, zone=None, made=kind == "add", **more)


def fixture(name):
    if name == "A":
        seams = [seam("S1", "call", "store.save"), seam("S2", "test", keep=True), seam("S3", "read", keep=True)]
        moves = [move("M1", "add", ["validate_title"], []), move("M2", "interpolate", ["cli.add"], ["S1"])]
    elif name == "B":
        seams = [seam("S1", "read", "cli.main"), seam("S2", "doc", "cli.main")]
        moves = [move("M1", "add", ["export.py"], []), move("M2", "interpolate", ["cli.main"], ["S1"]),
                 move("M3", "interpolate", ["cli.main"], ["S2"])]
    elif name == "C":
        seams = [seam("S1", "read", "cli.archive"), seam("S2", "doc", "cli.archive"), seam("S3", "test", "cli.archive"),
                 seam("S4", "doc", "cli.archive"), seam("S5", "call", "store.archive", pillar=True),
                 seam("S6", "string", "store.archive", unknown=True), seam("S7", "call", "store.archive")]
        moves = [move("M2", "remove", ["cli.archive"], ["S1", "S2", "S3", "S4", "S7"]),
                 move("M3", "remove", ["store.archive"], ["S6"]),
                 move("M1", "rewire", ["compact"], ["S5"], inline_lines=3)]
        seams[4]["tests_green_in_base"] = True
    else:
        seams = [seam(f"S{i}", "read", "Task.text", pair="text") for i in range(1, 6)]
        seams += [seam("S6", "def", "cli.format_task"), seam("S7", "read", "store.load"),
                  seam("S8", "string", "text", pair="text", unknown=True)]
        seams += [seam(f"S{i}", "test", "Task.text", pair="text") for i in (9, 10, 11)]
        seams += [seam("S12", "call", "cli.format_task")]
        moves = [move("M1", "add", ["render.format_task"], []), move("M2", "rewire", ["cli.list"], ["S12"]),
                 move("M3", "rewire", ["Task.text"], [f"S{i}" for i in (1, 2, 3, 4, 5, 7, 8, 9, 10, 11)]),
                 move("M4", "remove", ["cli.format_task"], ["S6"])]
    return {"patch": "p-" + name, "rev": 1, "seams": seams, "moves": [], "stations": [], "ring": 1}, moves


class Order(unittest.TestCase):
    def counts(self, name):
        k, moves = fixture(name)
        return O.stations(moves, k), k, moves

    def test_station_counts(self):
        self.assertEqual([len(self.counts(n)[0]) for n in "ABCD"], [2, 3, 3, 4])

    def test_d_rename_is_one_atomic_station(self):
        stations, _, _ = self.counts("D")
        self.assertEqual([s["moves"] for s in stations], [["M1"], ["M2"], ["M3"], ["M4"]])
        self.assertTrue(stations[2]["atomic"])

    def test_c_remove_order_follows_readers(self):
        stations, _, _ = self.counts("C")
        self.assertEqual([s["moves"] for s in stations], [["M1"], ["M2"], ["M3"]])

    def test_station_tests_are_cumulative(self):
        stations, k, moves = self.counts("D")
        rows = [dict(id="R1", moves=["M3"], tests=["n1", "n2", "n3", "n4"]), dict(id="R2", moves=["M1", "M2", "M4"], tests=["n5"]),
                dict(id="F1", moves=["M3"], tests=["t1", "t2", "t3", "t4"]), dict(id="F2", moves=["M4"], tests=["u1", "u2", "u3", "u4"])]
        O.attach_tests(stations, rows)
        base = [f"b{i}" for i in range(12)]
        self.assertEqual([len(O.run_tests(stations, i, base)) for i in range(4)], [12, 12, 20, 25])
        a, _, _ = self.counts("A")
        O.attach_tests(a, [dict(id="R", moves=["M1", "M2"], tests=[f"a{i}" for i in range(6)])])
        self.assertEqual([len(O.run_tests(a, i, base)) for i in range(2)], [12, 18])

    def test_fusion_once(self):
        stations, _, _ = self.counts("B")
        fused = O.fuse(stations[0], stations[1])
        self.assertTrue(fused["fused"] and fused["atomic"])
        self.assertEqual(fused["moves"], ["M1", "M2"])

    def test_check(self):
        k, moves = fixture("C")
        self.assertEqual(O.check(moves, k), [])
        k["seams"][4]["tests_green_in_base"] = False
        self.assertTrue(any("pillar" in p for p in O.check(moves, k)))
        k, moves = fixture("A")
        moves[1]["seams"] = []
        self.assertTrue(any("no move" in p for p in O.check(moves, k)))
        k, moves = fixture("D")
        moves[1]["seams"].append("S1")
        self.assertTrue(any("is in" in p for p in O.check(moves, k)))
        self.assertTrue(O.check(moves * 4, k))


class Knots(unittest.TestCase):
    def setUp(self):
        self.pin = {"patch": "t3"}
        self.knot = K.open(self.pin, [seam("S1", "call", "x"), seam("S2", "read", "x")])
        K.STORE = K.MemoryStore()

    def test_revisions_under_one_key(self):
        k = K.open(self.pin, [seam("S1", "call", "x")])
        k = K.tie(k, "S1", "h0", "h1")
        k = K.reopen(k, ["S1"], "heal")
        k = K.tie(k, "S1", "h1", "h2")
        self.assertEqual([n["rev"] for n in K.STORE.history("isis/knot/t3")], [1, 2, 3, 4])

    def test_tombstone_cycle_and_flag(self):
        k = K.tie(self.knot, "S1", "a", "b")
        k = K.tombstone(k, "S1", "r1", "ref", "removed", [], "heal", "t-1")
        with self.assertRaises(ValueError):
            K.reopen(k, ["S1"], "again")
        k = K.reopen(k, ["S1"], "again", allow_tombstoned=True)
        self.assertEqual(k["seams"][0]["status"], K.OPEN)
        self.assertIn("old_tombstone", k["seams"][0])
        with self.assertRaises(ValueError):
            K.tombstone(k, "S1", "r", "b", "x", [], "t", "id")        # OPEN to TOMBSTONED is not allowed

    def test_extend_and_ring_limit(self):
        k = K.extend(self.knot, [seam("S9", "call", "y")], 2)
        self.assertEqual(k["seams"][-1]["status"], K.OPEN)
        self.assertEqual(k["rev"], 2)
        with self.assertRaises(K.Stop) as caught:
            K.extend(k, [seam("S10", "call", "z")], 3)
        self.assertEqual(caught.exception.cause, "ring-limit")

    def test_close_refuses_open_and_untombstoned_removal(self):
        with self.assertRaises(K.Stop) as caught:
            K.close(self.knot)
        self.assertEqual(caught.exception.cause, "open-seam")
        k = K.tie(K.tie(self.knot, "S1", "a", "b"), "S2", "a", "b")
        k = K.extend_moves(k, [move("M1", "remove", ["x"], ["S1", "S2"])], [])
        with self.assertRaises(K.Stop):
            K.close(k)                                                # removal seams are TIED, not TOMBSTONED
        k = K.tombstone(k, "S1", "r", "b", "x", [], "t", "id1")
        k = K.tombstone(k, "S2", "r", "b", "x", [], "t", "id2")
        self.assertTrue(K.close(k)["closed"])
        self.assertEqual(len(K.tombstone_records(k)), 2)

    def test_refute_marks_open_seams(self):
        k = K.refute(K.tie(self.knot, "S1", "a", "b"), "tie-failed")
        self.assertEqual([s["status"] for s in k["seams"]], [K.TIED, K.REFUTED])


if __name__ == "__main__":
    unittest.main()
