"""Compile the Legis instruction book. Dispatch belongs to Horus."""
import hashlib
import json
import re
import sys
from pathlib import Path

BOOK = Path(__file__).resolve().parents[1] / "references" / "Legis.json"


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]+", value):
        raise ValueError(f"invalid occurrence {value!r}")
    return value


def population(values, empty=False):
    if not isinstance(values, list) or (not values and not empty):
        raise ValueError("missing population")
    if len({identifier(v) for v in values}) != len(values):
        raise ValueError("duplicate occurrence")
    return values


def compile_rail(manifest):
    raw = BOOK.read_bytes()
    book = json.loads(raw)
    identity = {k: identifier(manifest[k]) for k in ("commission", "authority", "execution")}
    identity["book"] = hashlib.sha256(raw).hexdigest()
    cards = population(manifest["cards"])
    edges = manifest["crossings"]
    edge_ids = population([e["id"] for e in edges], empty=True)
    for edge in edges:
        if edge["from"] not in cards or edge["to"] not in cards:
            raise ValueError("unbound crossing")
    source = {k: manifest[k] for k in ("cards", "crossings")}
    identity["population"] = hashlib.sha256(json.dumps(source, sort_keys=True).encode()).hexdigest()
    nodes = []

    def lane(job, scope, program, requires):
        chain = list(requires)
        position = 0

        def emit(sequence, ancestry=()):
            nonlocal chain, position
            for code in sequence.split():
                if code.startswith("@"):
                    macro = code[1:]
                    if macro in ancestry:
                        raise ValueError("recursive expansion")
                    start = len(nodes)
                    emit(book["loops"][macro], ancestry + (macro,))
                    nodes[-1].update(gate=macro, restart=nodes[start]["address"])
                    continue
                position += 1
                address = f"{job}/{scope}/{position:02}"
                nodes.append(dict(address=address, job=job, scope=scope, position=position,
                                  operator=code, requires=chain, return_to="ada.checkpoint",
                                  **book["operators"][code]))
                chain = [address]

        emit(program)
        return chain[0]

    sets = {"EACH_CARD": ["card:" + c for c in cards],
            "EACH_EDGE": ["edge:" + e for e in edge_ids]}
    jobs, built, follows = {}, {}, {}

    def own(track, label, i):
        """What a following job's lane waits for in the followed job: the lane of its own scope,
        and for a handoff the lanes of both its epochs."""
        if "follows" not in track or label not in sets:
            return []
        before = built[track["follows"]]
        if label == "EACH_EDGE":
            return [before["EACH_CARD"][cards.index(edges[i][end])] for end in ("from", "to")]
        return [before[label][i]]

    for name, track in book["Execution"].items():
        jobs[name] = track["after"]
        ends = {}
        for label, program, *wait in track["lanes"]:
            deps = [address for p in wait for address in ends[p]]
            ends[label] = [lane(name, scope, program, deps + own(track, label, i))
                           for i, scope in enumerate(sets.get(label, [label]))] or deps
        built[name] = ends
        if "follows" in track:
            follows[name] = track["follows"]

    result = dict(identity=identity, population=source, nodes=nodes,
                  branches=book["branches"], program="Execution", after=jobs, follows=follows)
    if "healing" not in manifest:
        return result
    child = manifest["healing"]
    caller = child["caller"]
    run = identifier(child["run"])
    if run == identity["execution"] or child["owner"] not in cards:
        raise ValueError("invalid child or owner")
    identifier(child["original_revision"])
    identifier(caller["ticket"])
    if type(caller["attempt"]) is not int or caller["attempt"] < 1:
        raise ValueError("invalid attempt")
    index = {n["address"]: n for n in nodes}
    parent = index.get(caller["address"])
    if not parent or caller["identity"] != identity or caller["operator"] != parent["operator"]:
        raise ValueError("caller outside current execution")
    readers = population(child["readers"])
    nodes = []
    chain = []
    for label, program in book["Healing"]["lanes"]:
        scopes = {"OWNER": ["owner:" + child["owner"]],
                  "EACH_READER": ["reader:" + r for r in readers]}.get(label, [label])
        for scope in scopes:
            chain = [lane(run, scope, program, chain)]
    nodes[-1]["resume"] = dict(caller, attempt=caller["attempt"] + 1,
                                consumed_ticket=caller["ticket"])
    del nodes[-1]["resume"]["ticket"]
    return dict(program="Healing", identity=identity, call=child, nodes=nodes,
                branches=book["branches"])


if __name__ == "__main__":
    print(json.dumps(compile_rail(json.loads(Path(sys.argv[1]).read_text())), indent=2))
