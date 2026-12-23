"""Order the moves of a patch and group them into stations by a static rule. No trial runs.

A move: {id, kind add|interpolate|rewire|remove, targets, seams, zone, made}. A seam may carry `pair`
(a group id: seams that must agree, such as the write and read of one key or every attribute site of
one field) and `symbol` (the name it refers to).
"""
RANK = {"add": 0, "interpolate": 1, "rewire": 2, "remove": 3}
MAX_MOVES = 12
READ_KINDS = {"call", "read", "import", "test", "doc", "string"}
INLINE_LINES = 10


def order_moves(moves, knot):
    """By rank; removes after the removes that hold their readers; ties in the order given."""
    base = sorted(range(len(moves)), key=lambda i: (RANK[moves[i]["kind"]], i))
    ordered = [moves[i] for i in base]
    removes = [m for m in ordered if m["kind"] == "remove"]
    if len(removes) < 2:
        return ordered
    first = [m for m in ordered if m["kind"] != "remove"]
    return first + _remove_order(removes, knot)


def _readers(move, knot, by_seam):
    """Moves of other removals that hold a reader of one of this move's targets."""
    found = set()
    for seam in knot["seams"]:
        if seam.get("symbol") in move["targets"] and seam["kind"] in READ_KINDS and seam["id"] not in move["seams"]:
            owner = by_seam.get(seam["id"])
            if owner and owner != move["id"]:
                found.add(owner)
    return found


def _remove_order(removes, knot):
    by_seam = {s: m["id"] for m in removes for s in m["seams"]}
    waits = {m["id"]: _readers(m, knot, by_seam) & {r["id"] for r in removes} for m in removes}
    done, result = set(), []
    pending = list(removes)
    while pending:
        ready = [m for m in pending if waits[m["id"]] <= done]
        if not ready:                      # a cycle: the rest go in the order given, stations() makes them atomic
            result += pending
            break
        move = ready[0]
        result.append(move)
        done.add(move["id"])
        pending.remove(move)
    return result


def stations(moves, knot):
    """Station list by the static rule:
    1. every add and interpolate is its own station;
    2. a rewire is its own station unless it touches a pair of seams that must agree: all moves that
       share a pair are one atomic station;
    3. a remove is its own station when all readers of its targets were rewired or removed earlier;
       removes that wait on each other in a cycle are one atomic station."""
    ordered = order_moves(moves, knot)
    pair_of = {}
    for move in ordered:
        for seam in knot["seams"]:
            if seam["id"] in move["seams"] and seam.get("pair"):
                pair_of.setdefault(seam["pair"], []).append(move["id"])
    group = {m["id"]: {m["id"]} for m in ordered}
    for ids in pair_of.values():
        merged = set().union(*(group[i] for i in ids))
        for i in merged:
            group[i] = merged
    by_seam = {s: m["id"] for m in ordered for s in m["seams"]}
    waits = {m["id"]: _readers(m, knot, by_seam) for m in ordered if m["kind"] == "remove"}
    position = {m["id"]: i for i, m in enumerate(ordered)}
    for mid, others in waits.items():              # removes that wait on a later remove are in a cycle
        for other in others:
            if position[other] > position[mid]:
                merged = group[mid] | group[other]
                for i in merged:
                    group[i] = merged
    out, seen = [], set()
    for move in ordered:
        if move["id"] in seen:
            continue
        members = sorted(group[move["id"]], key=lambda i: position[i])
        seen.update(members)
        paired = any(seam.get("pair") and seam["id"] in ordered[position[m]]["seams"]
                     for m in members for seam in knot["seams"])
        out.append({"id": "ST" + str(len(out) + 1), "moves": members, "tests": [],
                    "atomic": len(members) > 1 or paired, "predicted_green": True, "fused": False})
    return out


def attach_tests(station_list, rows):
    """Rule 4: a row's tests attach to the station of the row's last move (so an add that nothing calls
    yet runs only the baseline). `rows`: [{id, moves: [Mid], tests: [id]}] for CHANGE rows, and FORBID rows
    with `tombstone: True`. Cumulative tests are computed by `run_tests`."""
    where = {m: st for st in station_list for m in st["moves"]}
    for row in rows:
        last = max((where[m] for m in row["moves"]), key=lambda st: station_list.index(st))
        for test in row["tests"]:
            if test not in last["tests"]:
                last["tests"].append(test)
    return station_list


def run_tests(station_list, index, baseline):
    """Baseline tests plus the tests of this and every earlier station."""
    tests = list(baseline)
    for station in station_list[:index + 1]:
        tests += [t for t in station["tests"] if t not in tests]
    return tests


def fuse(station, following):
    """The next station joins this one after an unexpected red; it fuses once."""
    return {"id": station["id"], "moves": station["moves"] + following["moves"],
            "tests": station["tests"] + [t for t in following["tests"] if t not in station["tests"]],
            "atomic": True, "predicted_green": False, "fused": True}


def check(moves, knot):
    """Problems as strings; empty means the plan is well formed."""
    problems = []
    if len(moves) > MAX_MOVES:
        problems.append(f"{len(moves)} moves is past MAX_MOVES {MAX_MOVES}")
    owner = {}
    for move in moves:
        for sid in move["seams"]:
            if sid in owner:
                problems.append(f"seam {sid} is in {owner[sid]} and {move['id']}")
            owner[sid] = move["id"]
    keep_only = {s["id"] for s in knot["seams"] if s.get("keep")}
    for seam in knot["seams"]:
        if seam["id"] not in owner and seam["id"] not in keep_only:
            problems.append(f"seam {seam['id']} is in no move and not a KEEP seam")
    zones = [(m["id"], z) for m in moves for z in (m.get("zones") or ([m["zone"]] if m.get("zone") else []))]
    for i, (a, za) in enumerate(zones):
        for b, zb in zones[i + 1:]:
            if za["file"] == zb["file"] and za["start"] < zb["end"] and zb["start"] < za["end"]:
                problems.append(f"zones of {a} and {b} overlap")
    removed = {t for m in moves if m["kind"] == "remove" for t in m["targets"]}
    for seam in knot["seams"]:
        if seam.get("pillar") and seam.get("symbol") in removed:
            inline = [m for m in moves if m["kind"] == "rewire" and seam["id"] in m["seams"]
                      and m.get("inline_lines", 99) <= INLINE_LINES and seam.get("tests_green_in_base")]
            if not inline:
                problems.append(f"pillar {seam['id']}: no inline move of {INLINE_LINES} lines or fewer")
    return problems
