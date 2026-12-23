"""Find every place a patch touches, by code. No model, no Hecate.

index(root)                      symbols of the tracked Python files
expand(root, picked, base, ring) seams for the picked symbols: definitions, uses, imports, tests, docs,
                                 and string or config hits (kind `string`, unknown = true)
widen(knot, root)                one more ring around each unknown seam

Spans are line numbers (start, end), 1-based. Neighbors are the previous and next non-blank line,
each with its hash. Deterministic: seams are sorted by file, line, kind.
"""
import ast
import hashlib
import re
from pathlib import Path

SKIP = {"__pycache__", ".git", "node_modules"}
DOC_SUFFIX = {".md", ".rst", ".txt"}


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def files(root):
    root = Path(root)
    return sorted(p for p in root.rglob("*") if p.is_file() and not (SKIP & set(p.relative_to(root).parts)))


def rel(root, path):
    return str(Path(path).relative_to(root))


def index(root):
    found = []
    for path in files(root):
        if path.suffix != ".py":
            continue
        module = path.stem
        tree = ast.parse(path.read_text())
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                found.append(dict(symbol=f"{module}.{node.name}", file=rel(root, path), kind="def"))
                if isinstance(node, ast.ClassDef):
                    for item in node.body:
                        if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                            found.append(dict(symbol=f"{module}.{node.name}.{item.target.id}",
                                              file=rel(root, path), kind="field"))
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        found.append(dict(symbol=f"{module}.{target.id}", file=rel(root, path), kind="def"))
    return sorted(found, key=lambda s: (s["file"], s["symbol"]))


def parents(tree):
    result = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            result[child] = node
    return result


def neighbors(lines, number):
    def at(step):
        i = number - 1 + step
        while 0 <= i < len(lines):
            if lines[i].strip():
                return {"ref": f"line:{i + 1}", "hash": sha(lines[i])}
            i += step
        return None
    return at(-1), at(1)


def word(name, text):
    return re.search(rf"(?<![\w.]){re.escape(name)}(?![\w])", text) is not None


def py_hits(root, path, module, name, field):
    """(line, kind, unknown) for each reference in one Python file."""
    source = path.read_text()
    tree = ast.parse(source)
    parent = parents(tree)
    in_tests = "tests" in path.relative_to(root).parts
    own = path.stem == module
    hits = set()
    for node in ast.walk(tree):
        line = getattr(node, "lineno", None)
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name == name and own and not field:
            hits.add((line, "def", False))
        elif isinstance(node, ast.AnnAssign) and field and own and isinstance(node.target, ast.Name) \
                and node.target.id == name:
            hits.add((line, "def", False))
        elif isinstance(node, ast.Assign) and own and not field and any(
                isinstance(t, ast.Name) and t.id == name for t in node.targets):
            hits.add((line, "def", False))
        elif isinstance(node, ast.Attribute) and node.attr == name:
            qualified = isinstance(node.value, ast.Name) and node.value.id == module
            if qualified or field:
                if isinstance(node.ctx, ast.Store):
                    kind = "write"
                else:
                    up = parent.get(node)
                    kind = "call" if isinstance(up, ast.Call) and up.func is node else "read"
                hits.add((line, kind, False))
        elif isinstance(node, ast.Name) and node.id == name and own and not field:
            owner = parent.get(node)
            if isinstance(owner, (ast.FunctionDef, ast.ClassDef)) and owner.name == name:
                continue
            kind = "call" if isinstance(owner, ast.Call) and owner.func is node else "read"
            hits.add((line, kind, False))
        elif isinstance(node, ast.ImportFrom) and node.module == module and any(a.name == name for a in node.names):
            hits.add((line, "import", False))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and not field and word(name, node.value):
            assign = parent.get(node)
            while assign is not None and not isinstance(assign, (ast.Assign, ast.stmt)):
                assign = parent.get(assign)
            helps = isinstance(assign, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id.upper().endswith("HELP") for t in assign.targets)
            hits.add((line, "doc" if helps else "string", not helps))
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and field and node.value == name:
            hits.add((line, "string", True))
    if in_tests:
        enclosing = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test"):
                for n in ast.walk(node):
                    if hasattr(n, "lineno"):
                        enclosing[n.lineno] = node.lineno
        hits = {(enclosing.get(line, line), "test", False) if kind in ("call", "read", "write", "import", "def") else (line, kind, unk)
                for line, kind, unk in hits}
    return hits


def text_hits(path, name):
    kind = "doc" if path.suffix in DOC_SUFFIX else "string"
    return {(i + 1, kind, kind == "string") for i, text in enumerate(path.read_text().splitlines()) if word(name, text)}


def expand(root, picked, base_report=None, ring=1):
    """Seams for the picked symbols ("module.name" or "module.Class.field"), ring 1, all OPEN."""
    root = Path(root)
    rows = {}
    for symbol in picked:
        parts = symbol.split(".")
        module, name, field = parts[0], parts[-1], len(parts) == 3
        for path in files(root):
            if path.suffix == ".py":
                hits = py_hits(root, path, module, name, field)
            elif not field:
                hits = text_hits(path, name)
            else:
                hits = {(i + 1, "string", True) for i, t in enumerate(path.read_text().splitlines()) if word(name, t)}
            for line, kind, unknown in hits:
                rows[(rel(root, path), line, kind)] = (symbol, unknown)
    seams = []
    for n, ((file, line, kind), (symbol, unknown)) in enumerate(sorted(rows.items()), 1):
        lines = (root / file).read_text().splitlines()
        left, right = neighbors(lines, line)
        seams.append(dict(id=f"S{n}", kind=kind, file=file, span=[line, line], symbol=symbol, left=left,
                          right=right, move=None, before=sha(lines[line - 1]) if line <= len(lines) else None,
                          unknown=unknown, ring=ring))
    return seams


def widen(knot, root):
    """Ring 2: the enclosing definition of each unknown seam, expanded; new seams only."""
    have = {(s["file"], s["span"][0], s["kind"]) for s in knot["seams"]}
    root = Path(root)
    picks = []
    for seam in knot["seams"]:
        if not seam.get("unknown") or not seam["file"].endswith(".py"):
            continue
        tree = ast.parse((root / seam["file"]).read_text())
        for node in tree.body:
            if not node.lineno <= seam["span"][0] <= node.end_lineno:
                continue
            if isinstance(node, ast.FunctionDef):
                picks.append(f"{Path(seam['file']).stem}.{node.name}")
            elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
                picks.append(f"{Path(seam['file']).stem}.{node.targets[0].id}")
    fresh = []
    for seam in expand(root, sorted(set(picks)), None, ring=2):
        if (seam["file"], seam["span"][0], seam["kind"]) not in have:
            fresh.append(seam)
    top = max([int(s["id"][1:]) for s in knot["seams"]] or [0])
    return [dict(s, id=f"S{top + i}") for i, s in enumerate(fresh, 1)]
