import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "skills/legis/scripts"))
from legis import compile_rail


class TestLegis(unittest.TestCase):
    def setUp(self):
        self.m = json.loads((HERE / "commission.json").read_text())

    def test_edges(self):
        self.m["crossings"].append(dict(self.m["crossings"][0], id="second"))
        nodes = compile_rail(self.m)["nodes"]
        self.assertEqual(len(nodes), len({n["address"] for n in nodes}))
        self.assertEqual(sum(n["operator"] == "horus.wire" for n in nodes), 2)
        self.m["crossings"] = []
        join = next(n for n in compile_rail(self.m)["nodes"] if n["scope"] == "GRAPH")
        self.assertEqual(join["requires"], ["Wiring/ROOT/01"])

    def test_rejoin(self):
        rail = compile_rail(self.m)
        node = next(n for n in rail["nodes"] if n["scope"] == "card:reader" and n.get("gate") == "test")
        caller = dict(identity=rail["identity"], operator=node["operator"],
                      address=node["address"], ticket="t1", attempt=7)
        self.m["healing"] = dict(run="repair-1", caller=caller, owner="producer",
                                 readers=["first", "second"], original_revision="v1")
        nodes = compile_rail(self.m)["nodes"]
        self.assertEqual(len(nodes), 35)
        self.assertEqual(nodes[-1]["resume"]["address"], node["address"])
        self.assertEqual(nodes[-1]["resume"]["attempt"], 8)
        self.assertNotIn("ticket", nodes[-1]["resume"])
        self.assertEqual(nodes[-1]["resume"]["consumed_ticket"], "t1")
        caller["operator"] = "horus.deliver"
        with self.assertRaises(ValueError):
            compile_rail(self.m)

    def test_every_build_and_repair_runs_the_suite(self):
        rail = compile_rail(self.m)
        ops = {}
        for n in rail["nodes"]:
            ops.setdefault(n["scope"], []).append(n["operator"])
        build = ops["card:reader"]
        self.assertLess(build.index("megistus.code"), build.index("horus.run_suite"))
        self.assertLess(build.index("horus.run_suite"), build.index("horus.epoch_join"))
        root = ops["ROOT"]
        self.assertLess(root.index("horus.run_suite"), root.index("examiner.independent"))
        node = next(n for n in rail["nodes"] if n["scope"] == "card:reader" and n.get("gate"))
        caller = dict(identity=rail["identity"], operator=node["operator"],
                      address=node["address"], ticket="t1", attempt=1)
        self.m["healing"] = dict(run="repair-1", caller=caller, owner="producer",
                                 readers=["reader"], original_revision="v1")
        repair = [n["operator"] for n in compile_rail(self.m)["nodes"] if n["scope"] == "owner:producer"]
        self.assertEqual(repair[repair.index("horus.flash") + 1], "horus.run_suite")

    def test_duplicate_card(self):
        self.m["cards"].append("reader")
        with self.assertRaises(ValueError):
            compile_rail(self.m)
