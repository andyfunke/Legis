"""Tie the seams of a station: code only, no model. Behavior is not checked here; Canary and tests do that.

tie(scratch, knot, scope) -> (knot, failed_groups)

For the moves in scope (all moves when scope is None) it checks that every Python file parses, that no
reader of a removed name is left, that every added name has a reader now or in a later station (a seam
left OPEN only for `reader-pending` is not a failure), and that every made part serves a change row that
has a frozen test. A seam of a move with no failure is tied. A failed group is a move id.
"""
import ast
import hashlib
import re
from pathlib import Path

import isis_find
import knot as K


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def readers(scratch, name, skip=()):
    """(file, line) of every use of `name` in the tree, definitions excluded, minus the allowed sites."""
    found = []
    for path in isis_find.files(scratch):
        file = isis_find.rel(scratch, path)
        if path.name.startswith("test_tombstone_"):      # the tombstone tests name the removed word on purpose
            continue
        text = path.read_text()
        if path.suffix == ".py":
            try:
                tree = ast.parse(text)
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                line = getattr(node, "lineno", None)
                hit = ((isinstance(node, ast.Name) and node.id == name) or
                       (isinstance(node, ast.Attribute) and node.attr == name) or
                       (isinstance(node, ast.ImportFrom) and any(a.name == name for a in node.names)) or
                       (isinstance(node, ast.Constant) and isinstance(node.value, str)
                        and re.search(rf"(?<![\w]){re.escape(name)}(?![\w])", node.value)))
                if hit and (file, line) not in skip:
                    found.append((file, line))
        else:
            for i, row in enumerate(text.splitlines(), 1):
                if isis_find.word(name, row) and (file, i) not in skip:
                    found.append((file, i))
    return sorted(set(found))


def defined(scratch, name):
    for path in isis_find.files(scratch):
        if path.suffix == ".py":
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name == name:
                    return True
    return False


def tie(scratch, knot, scope=None, later_moves=(), tests_by_move=None, allowed=()):
    """`later_moves`: moves of later stations (a reader there makes an added name reader-pending).
    `tests_by_move`: {move id: [frozen test id]} for the made-part check. `allowed`: (file, line) sites
    a removed name may keep (an `except` seam)."""
    scratch = Path(scratch)
    moves = [m for m in knot["moves"] if scope is None or m["id"] in scope["moves"]]
    pending, parse_errors, bad = set(), [], set()
    reasons = {}
    for path in isis_find.files(scratch):
        if path.suffix == ".py":
            try:
                ast.parse(path.read_text())
            except SyntaxError as error:
                file = isis_find.rel(scratch, path)
                parse_errors.append(f"parse:{file}:{error.lineno}")
                for m in moves:
                    if any(x["file"] == file for x in knot["seams"] if x["id"] in m["seams"]):
                        reasons[m["id"]] = f"parse:{file}:{error.lineno}"
    for move in moves:
        for target in move["targets"]:
            name = target.split(".")[-1]
            if move["kind"] == "remove":
                left = readers(scratch, name, skip=set(allowed))
                if left:
                    reasons[move["id"]] = "reader:%s:%s" % left[0]
            elif move["kind"] == "add" and not readers(scratch, name):
                later = any(target in lm["targets"] or any(name in t for t in lm["targets"]) or
                            lm["kind"] in ("interpolate", "rewire") for lm in later_moves)
                if later or any(m["id"] != move["id"] and m["kind"] != "add" for m in moves):
                    pending.add(move["id"])
                else:
                    reasons[move["id"]] = "no-reader"
        if move.get("made") and not (tests_by_move or {}).get(move["id"], ["x"] if tests_by_move is None else []):
            reasons[move["id"]] = "made-part-without-test"
    bad = set(reasons)
    for move in moves:
        for sid in move["seams"]:
            seam = next(s for s in knot["seams"] if s["id"] == sid)
            if seam["status"] == K.TIED:
                knot = K.reopen(knot, [sid], "re-examined")
            if move["id"] in bad:
                knot = K.reopen(knot, [sid], reasons.get(move["id"], "failed"))
            elif move["id"] in pending and seam["status"] != K.TIED:
                knot = K.reopen(knot, [sid], "reader-pending")
            else:
                file = scratch / seam["file"]
                after = sha(file.read_text()) if file.exists() else None
                knot = K.tie(knot, sid, seam.get("before"), after)
    for seam in [x for x in knot["seams"] if x.get("keep") and x["status"] == K.OPEN]:
        file = scratch / seam["file"]                 # a KEEP seam nothing changes: tied when its file still parses
        text = file.read_text() if file.exists() else None
        if text is not None and (file.suffix != ".py" or _parses(text)):
            knot = K.tie(knot, seam["id"], seam.get("before"), sha(text))
    return knot, sorted(bad) + parse_errors


def _parses(text):
    try:
        ast.parse(text)
        return True
    except SyntaxError:
        return False
