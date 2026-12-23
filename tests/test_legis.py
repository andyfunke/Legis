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

    def test_each_card_builds_after_its_own_tests_only(self):
        rail = compile_rail(self.m)
        index = {n["address"]: n for n in rail["nodes"]}

        def ancestors(address):
            found = set()
            queue = list(index[address]["requires"])
            while queue:
                current = queue.pop()
                if current not in found:
                    found.add(current)
                    queue.extend(index[current]["requires"])
            return found
        code = next(n for n in rail["nodes"] if n["scope"] == "card:reader"
                    and n["operator"] == "megistus.lower_code")
        scopes = {index[a]["scope"] for a in ancestors(code["address"]) if index[a]["job"] == code["job"]}
        self.assertEqual(scopes, {"card:reader"})
        self.assertIn("megistus.test_gate",
                      [index[a]["operator"] for a in ancestors(code["address"])])
        self.assertEqual(rail["after"]["Wiring"], [code["job"]])
        self.assertEqual(rail["after"][code["job"]], ["Admission"])

    def test_build_authors_tests_with_no_hecate_or_jacquard_position(self):
        self.m["cards"] = ["producer", "reader", "third"]
        rail = compile_rail(self.m)
        build = next(n for n in rail["nodes"] if n["operator"] == "megistus.code")["job"]
        nodes = [n for n in rail["nodes"] if n["job"] == build]
        for n in nodes:
            self.assertNotIn(n["operator"].split(".")[0], ("hecate", "jacquard"), n["address"])
            self.assertNotEqual(n.get("gate"), "hecate", n["address"])
        for card in self.m["cards"]:
            lane = [n["operator"] for n in nodes if n["scope"] == "card:" + card]
            self.assertEqual(lane[:2], ["horus.swarm_dispatch", "megistus.testgen"])
            self.assertIn("megistus.test_gate", lane)
            self.assertIn("horus.run_suite", lane)

    def test_every_job_ends_with_settle_and_delivery_follows_it(self):
        rail = compile_rail(self.m)
        nodes = rail["nodes"]
        for job in rail["after"]:
            cut = [n for n in nodes if n["job"] == job and n["scope"] == "CUT"]
            self.assertEqual([n["operator"] for n in cut],
                             ["horus.settle", "canary.settle", "reaper.inquire"], job)
        delivery = [n for n in nodes if n["job"] == "Delivery"]
        self.assertEqual([n["operator"] for n in delivery],
                         ["horus.reduce", "horus.settle", "canary.settle", "reaper.inquire",
                          "horus.deliver"])
        for before, after in zip(delivery, delivery[1:]):
            self.assertEqual(after["requires"], [before["address"]])
        self.assertEqual(len(nodes), len({n["address"] for n in nodes}))

    def test_duplicate_card(self):
        self.m["cards"].append("reader")
        with self.assertRaises(ValueError):
            compile_rail(self.m)
