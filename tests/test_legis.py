import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "skills/legis/scripts"))
from legis import BOOK, compile_rail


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

    def test_every_build_runs_the_suite(self):
        rail = compile_rail(self.m)
        ops = {}
        for n in rail["nodes"]:
            ops.setdefault(n["scope"], []).append(n["operator"])
        build = ops["card:reader"]
        self.assertLess(build.index("megistus.code"), build.index("horus.run_suite"))
        self.assertLess(build.index("horus.run_suite"), build.index("horus.epoch_join"))
        root = ops["ROOT"]
        self.assertLess(root.index("horus.run_suite"), root.index("examiner.independent"))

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

    def test_healing_has_two_stages_and_their_steps_exist(self):
        healing = json.loads(BOOK.read_text())["Healing"]
        self.assertEqual(healing["swarm"], "horus.flash")
        self.assertEqual(healing["flash"], "ariadne.audit horus.flash")
        self.assertTrue(set(healing["flash"].split()) <= set(json.loads(BOOK.read_text())["operators"]))

    def test_the_engines_stand_beside_the_rail_and_their_steps_exist(self):
        book = json.loads(BOOK.read_text())
        parts = {name: part for name, part in book["Engines"].items() if name != "purpose"}
        steps = [step for part in parts.values() for step in part["steps"].split()]
        self.assertEqual(len(steps), len(set(steps)))
        self.assertLessEqual(set(steps), set(book["operators"]))
        self.assertFalse(set(steps) & {n["operator"] for n in compile_rail(self.m)["nodes"]})
        for part in parts.values():
            self.assertTrue(part["otherwise"])
            for where in part.get("before", part.get("after")).split():
                self.assertIn(where, {**book["operators"], **book["Execution"]})

    def test_every_job_ends_with_settle_and_delivery_follows_it(self):
        rail = compile_rail(self.m)
        nodes = rail["nodes"]
        for job in rail["after"]:
            cut = [n for n in nodes if n["job"] == job and n["scope"] == "CUT"]
            self.assertEqual([n["operator"] for n in cut],
                             ["horus.settle", "ariadne.audit"], job)
        delivery = [n for n in nodes if n["job"] == "Delivery"]
        self.assertEqual([n["operator"] for n in delivery],
                         ["horus.reduce", "horus.settle", "ariadne.audit", "horus.deliver"])
        for before, after in zip(delivery, delivery[1:]):
            self.assertEqual(after["requires"], [before["address"]])
        self.assertEqual(len(nodes), len({n["address"] for n in nodes}))

    def test_duplicate_card(self):
        self.m["cards"].append("reader")
        with self.assertRaises(ValueError):
            compile_rail(self.m)
