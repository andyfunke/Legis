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
        node = next(n for n in rail["nodes"] if n["scope"] == "card:reader" and n.get("gate") == "plan")
        caller = dict(identity=rail["identity"], operator=node["operator"],
                      address=node["address"], ticket="t1", attempt=7)
        self.m["healing"] = dict(run="repair-1", caller=caller, owner="producer",
                                 readers=["first", "second"], original_revision="v1")
        nodes = compile_rail(self.m)["nodes"]
        self.assertEqual(len(nodes), 31)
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
        scopes = {index[a]["scope"] for a in ancestors(code["address"])}
        self.assertEqual(scopes, {"card:reader"})
        self.assertIn("horus.born",
                      [index[a]["operator"] for a in ancestors(code["address"])])
        self.assertEqual(rail["after"]["Wiring"], [code["job"]])
        self.assertEqual(rail["follows"], {code["job"]: "Testgen", "Wiring": code["job"]})

    def test_a_handoff_is_wired_after_its_own_two_epochs_and_no_other(self):
        self.m["cards"].append("third")
        rail = compile_rail(self.m)
        edge = self.m["crossings"][0]
        last = {n["scope"]: n["address"] for n in rail["nodes"] if n["job"] == "Build"}
        wire = next(n for n in rail["nodes"] if n["operator"] == "horus.wire")
        self.assertEqual(wire["requires"], [last["card:" + edge["from"]], last["card:" + edge["to"]]])
        collect = next(n for n in rail["nodes"] if n["operator"] == "horus.swarm_collect")
        self.assertEqual(collect["requires"], [wire["address"]])

    def test_hecate_enumerates_once_per_testgen_and_appears_nowhere_else(self):
        self.m["cards"] = ["producer", "reader", "third"]
        rail = compile_rail(self.m)
        hecate = [n for n in rail["nodes"] if n["operator"].startswith(("hecate", "jacquard"))]
        self.assertEqual(sorted((n["job"], n["scope"], n["operator"]) for n in hecate),
                         sorted(("Testgen", s, "hecate.enumerate")
                                for s in ["ROOT", "card:producer", "card:reader", "card:third"]))
        self.assertFalse([n for n in hecate if "gate" in n])
        self.assertFalse([n for n in rail["nodes"] if n.get("restart") in
                          {h["address"] for h in hecate}], "enumeration would be repeated")
        for card in self.m["cards"]:
            testgen, build = ([n for n in rail["nodes"] if n["job"] == j and n["scope"] == "card:" + card]
                              for j in ("Testgen", "Build"))
            self.assertEqual([n["operator"] for n in testgen][:3],
                             ["horus.swarm_dispatch", "hecate.enumerate", "horus.born"])
            self.assertEqual([n["operator"] for n in testgen][3:], ["megistus.testgen", "horus.born"])
            self.assertEqual(build[0]["requires"], [testgen[-1]["address"]])
        node = next(n for n in rail["nodes"] if n["scope"] == "card:reader" and n.get("gate"))
        caller = dict(identity=rail["identity"], operator=node["operator"],
                      address=node["address"], ticket="t1", attempt=1)
        self.m["healing"] = dict(run="repair-1", caller=caller, owner="producer",
                                 readers=["reader"], original_revision="v1")
        healing = [n["operator"] for n in compile_rail(self.m)["nodes"]]
        self.assertFalse([o for o in healing if o.startswith(("hecate", "jacquard"))])
        self.assertEqual(healing[healing.index("reaper.inquire") + 1], "megistus.repair_premise")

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
