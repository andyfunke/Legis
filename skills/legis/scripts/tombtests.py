"""Write the tombstone tests of a FORBID row: four checks that a removed name is gone.

write(rubric, root) -> {path: text}. A row is {"id": "F1", "name": "archive", "except": [[file, line], ...]}.
The generated test files are plain unittest files that read the tree they sit in. They are red while the
name is still present and green once it is removed, except at the listed sites.
"""
import json

TEMPLATE = '''"""Tombstone tests for {name}: written by code, one file per forbidden name."""
import ast
import json
import re
import unittest
from pathlib import Path

NAME = {name!r}   # the last part of a dotted name: the tests look for the bare identifier
EXCEPT = {allowed}
ROOT = Path(__file__).resolve().parents[1]
WORD = re.compile(r"(?<![\\w])" + re.escape(NAME) + r"(?![\\w])")


def trees():
    for path in sorted(ROOT.rglob("*.py")):
        if "tests" in path.relative_to(ROOT).parts:
            continue
        yield path, ast.parse(path.read_text())


def site(path, node):
    where = str(path.relative_to(ROOT))
    return any(e[0] == where and (e[1] == node.lineno if len(e) == 2 else e[1] <= node.lineno <= e[2]) for e in EXCEPT)


class Gone{row}(unittest.TestCase):
    def test_1_no_definition(self):
        for path, tree in trees():
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name == NAME:
                    self.assertTrue(site(path, node), f"{{NAME}} is still defined in {{path}}")

    def test_2_no_import(self):
        for path, tree in trees():
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and any(a.name == NAME for a in node.names):
                    self.assertTrue(site(path, node), f"{{NAME}} is still imported in {{path}}")

    def test_3_no_string_or_config_mention(self):
        for path in sorted(ROOT.rglob("*")):
            parts = path.relative_to(ROOT).parts
            if not path.is_file() or "tests" in parts or "__pycache__" in parts or any(x.startswith(".") for x in parts):
                continue
            try:
                path.read_text()
            except UnicodeDecodeError:
                continue
            for number, row in enumerate(path.read_text().splitlines(), 1):
                if path.suffix == ".py":
                    continue
                if WORD.search(row):
                    self.assertTrue(any(e[0] == str(path.relative_to(ROOT)) and (e[1] == number if len(e) == 2 else e[1] <= number <= e[2])
                                        for e in EXCEPT), f"{{NAME}} in {{path}}:{{number}}")
        for path, tree in trees():
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and WORD.search(node.value):
                    self.assertTrue(site(path, node), f"{{NAME}} in a string at {{path}}:{{node.lineno}}")

    def test_4_no_use(self):
        for path, tree in trees():
            for node in ast.walk(tree):
                if (isinstance(node, ast.Name) and node.id == NAME) or (isinstance(node, ast.Attribute) and node.attr == NAME):
                    self.assertTrue(site(path, node), f"{{NAME}} is still used in {{path}}:{{node.lineno}}")


if __name__ == "__main__":
    unittest.main()
'''


def write(rubric, root=None, seams=None):
    """`seams` (the Knot's list) lets an `except` entry be a seam id; it becomes [file, first line, last line]."""
    where = {s["id"]: [s["file"], s["span"][0], s["span"][1]] for s in seams or []}
    files = {}
    for row in rubric.get("forbid", []):
        allowed = [where[e] if isinstance(e, str) and e in where else e for e in row.get("except", [])]
        text = TEMPLATE.format(name=row["name"].split(".")[-1], allowed=json.dumps(allowed), row=row["id"])
        files[f"tests/test_tombstone_{row['id']}.py"] = text
    return files
