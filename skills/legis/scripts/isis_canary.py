"""Canary placements of a patch: what must be read after the patch, and what must be gone. Code only.

roster(knot, scope, rubric=None) -> [placement]   placement: {seam, file, name, expect: "read"|"absent", unknown}
observe(roster, root)            -> Matrix         {"clean", "missing", "unexpected", "unknown", "tombstones"}

An `expect: read` placement is missing when its name is not used at the file. An `expect: absent`
placement is unexpected when its name is still read anywhere outside the sites its row excepts. A seam
of kind `string` that still holds the name stays `unknown` (code cannot say what reads it).
Rubric rows may carry `reads: [{"file", "name"}]`: expected reads that no seam lists.
"""
import ast
import re
from pathlib import Path

import isis_find


def roster(knot, scope=None, rubric=None):
    moves = {m["id"]: m for m in knot.get("moves", []) if scope is None or m["id"] in scope["moves"]}
    placements = []
    for seam in knot["seams"]:
        move = moves.get(seam.get("move"))
        if move is None or seam.get("symbol") is None:
            continue
        name = seam["symbol"].split(".")[-1]
        if move["kind"] in ("remove", "rewire"):             # a rewired line is gone like a removed one
            placements.append(dict(seam=seam["id"], file=seam["file"], name=name, expect="absent",
                                   unknown=bool(seam.get("unknown")), before=seam.get("before")))
        elif seam["kind"] in ("call", "read", "write", "import") and move["kind"] in ("add", "interpolate"):
            placements.append(dict(seam=seam["id"], file=seam["file"], name=name, expect="read",
                                   unknown=bool(seam.get("unknown"))))
    for row in (rubric or {}).get("change", []):
        for want in row.get("reads", []):
            placements.append(dict(seam=None, file=want["file"], name=want["name"], expect="read", unknown=False))
    return placements


def used(root, file, name):
    path = Path(root) / file
    if not path.is_file():
        return False
    text = path.read_text()
    if path.suffix != ".py":
        return isis_find.word(name, text)
    for node in ast.walk(ast.parse(text)):
        if (isinstance(node, ast.Name) and node.id == name) or (isinstance(node, ast.Attribute) and node.attr == name):
            return True
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value == name:
            return True
    return False


def still_present(root, name, file, before=None):
    """(file, line) where the seam's own line is still in its file. A seam keeps its line hash (`before`),
    so the check survives lines that moved; without a hash it falls back to the name as a word."""
    path = Path(root) / file
    if not path.is_file():
        return []
    rows = path.read_text().splitlines()
    if before:
        return [(file, i + 1) for i, row in enumerate(rows) if isis_find.sha(row) == before]
    return [(file, i + 1) for i, row in enumerate(rows) if isis_find.word(name, row)]


def observe(roster_list, root, tombstone_ok=()):
    missing, unexpected, unknown = [], [], []
    for item in roster_list:
        label = item["seam"] or f"{item['file']}:{item['name']}"
        if item["expect"] == "read" and not used(root, item["file"], item["name"]):
            missing.append(label)
        elif item["expect"] == "absent":
            left = still_present(root, item["name"], item["file"], item.get("before"))
            if left and item["unknown"]:
                unknown.append(label)
            elif left:
                unexpected.append(f"{item['name']}@{left[0][0]}:{left[0][1]}")
    matrix = dict(missing=sorted(set(missing)), unexpected=sorted(set(unexpected)), unknown=sorted(set(unknown)),
                  tombstones=list(tombstone_ok))
    matrix["clean"] = not (matrix["missing"] or matrix["unexpected"] or matrix["unknown"])
    return matrix
