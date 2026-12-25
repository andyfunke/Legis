"""Read source files and place a failure: which function, in which file. Python and TypeScript.

Plain code, no model. A traceback, stack or compiler message names the line; where it names none,
the failing test is run once more and the functions it entered are kept in order (Python by
tracing, TypeScript by V8 coverage, which keeps no order).
"""
import ast
import copy
import json
import os
import re
import subprocess
import tempfile
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent

TRACER = '''
import atexit, json, os, sys, threading
root, out = os.environ['SPOT_ROOT'], os.environ['SPOT_TOUCHED']
seen, late, over = {}, {}, []       # in the order each was last entered; clean-up kept apart
def test_ends(frame, event, arg):
    if event == 'return':
        over.append(True)
    return test_ends
def call(frame, event, arg):
    code = frame.f_code
    # Functions only: a module or class body also "runs", and starts on someone else's line.
    if event != 'call' or not code.co_flags & 1 or not code.co_filename.startswith(root):
        return None
    test = os.path.basename(code.co_filename).startswith('test')
    if test and code.co_name.startswith(('test', 'setUp')):
        over.clear()
    into = late if over else seen
    key = os.path.relpath(code.co_filename, root), code.co_firstlineno
    into.pop(key, None)
    into[key] = True
    return test_ends if test and code.co_name.startswith('test') else None
sys.settrace(call); threading.settrace(call)
atexit.register(lambda: open(out, 'w').write(json.dumps([k for k in late if k not in seen] + list(seen))))
'''


def command(cmd, cwd, stdin=None, env=None, timeout=300):
    try:
        done = subprocess.run(cmd, shell=True, cwd=cwd, input=stdin, capture_output=True,
                              text=True, timeout=timeout, env=dict(os.environ, **(env or {})))
    except subprocess.TimeoutExpired:
        return 124, 'timed out', ''
    return done.returncode, done.stdout, done.stderr


# ---------------------------------------------------------------- reading source

def python_nodes(text):
    """Functions and methods: name, line span (decorators included), calls, fingerprint."""
    lines = text.splitlines(keepends=True)
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return broken_python(lines)
    found = []

    def visit(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                first = min([child.lineno] + [d.lineno for d in child.decorator_list])
                calls = [getattr(c.func, 'id', None) or getattr(c.func, 'attr', None)
                         for c in ast.walk(child) if isinstance(c, ast.Call)]
                found.append(dict(name=prefix + child.name, line=first, endLine=child.end_lineno,
                                  calls=calls, fingerprint=fingerprint(child)))
                visit(child, prefix + child.name + '.')
            elif isinstance(child, ast.ClassDef):
                visit(child, prefix + child.name + '.')
            else:
                visit(child, prefix)

    visit(tree, '')
    return found


def broken_python(lines):
    """A file that does not parse: spans by indentation, so the diagnostic still lands."""
    found = []
    for i, line in enumerate(lines):
        match = re.match(r'(\s*)(?:async\s+)?def\s+(\w+)', line)
        if not match:
            continue
        indent, end = len(match[1]), i + 1
        for j in range(i + 1, len(lines)):
            body = lines[j].strip()
            if body and len(lines[j]) - len(lines[j].lstrip()) <= indent and not body.startswith(')'):
                break
            if body:
                end = j + 1
        found.append(dict(name=match[2], line=i + 1, endLine=end, calls=[], fingerprint=None))
    return found


def fingerprint(function):
    """Parsed structure with local names numbered and the docstring dropped."""
    node = copy.deepcopy(function)
    local = {a.arg for a in ast.walk(node) if isinstance(a, ast.arg)}
    local |= {n.id for n in ast.walk(node)
              if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    names = {}

    class Number(ast.NodeTransformer):
        def visit_Name(self, n):
            if n.id in local:
                n.id = names.setdefault(n.id, f'v{len(names)}')
            return n

        def visit_arg(self, n):
            n.arg = names.setdefault(n.arg, f'v{len(names)}')
            n.annotation = None
            return n

    body = node.body
    if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], 'value', None),
                                                              ast.Constant) \
            and isinstance(body[0].value.value, str):
        node.body = body[1:] or [ast.Pass()]
    return ast.dump(Number().visit(node), include_attributes=False)


def node_tool(*args):
    done = subprocess.run(['node', str(HERE/'ts_nodes.mjs'), *args], capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError('TypeScript parser failed (set TYPESCRIPT): ' + done.stderr[-400:])
    return json.loads(done.stdout)


class Source:
    def __init__(self, root, tests):
        self.root, self.tests = Path(root).resolve(), [Path(t).as_posix().rstrip('/') for t in tests]
        self.files = {}
        for path in sorted(self.root.rglob('*')):
            rel = path.relative_to(self.root).as_posix()
            if (path.suffix in ('.py', '.ts', '.tsx') and not self.is_test(rel)
                    and not {'node_modules', '.git', '__pycache__'} & set(path.parts)):
                text = path.read_bytes().decode('utf-8')
                nodes = (python_nodes(text) if path.suffix == '.py'
                         else node_tool('outline', str(path))['nodes'])
                self.files[rel] = dict(text=text, nodes=nodes)

    def is_test(self, rel):
        return any(rel == t or rel.startswith(t + '/') for t in self.tests)

    def at(self, rel, line):
        """The innermost function covering a line."""
        hits = [n for n in self.files.get(rel, {}).get('nodes', [])
                if n['line'] <= line <= n['endLine']]
        return f"{rel}::{min(hits, key=lambda n: n['endLine'] - n['line'])['name']}" if hits else None

    def node(self, key):
        rel, name = key.split('::')
        return rel, next(n for n in self.files[rel]['nodes'] if n['name'] == name)

    def text(self, key):
        rel, n = self.node(key)
        body = self.files[rel]['text']
        if rel.endswith('.py'):
            return ''.join(body.splitlines(keepends=True)[n['line'] - 1:n['endLine']])
        return body[n['start']:n['end']]

    def all(self):
        return [f"{rel}::{n['name']}" for rel, f in self.files.items() for n in f['nodes']]


# ---------------------------------------------------------------- locating

def frames(source, output, copy_root):
    """(file, line) pairs named by a traceback, stack or compiler, innermost first."""
    py = [(m[1], int(m[2])) for m in re.finditer(r'File "([^"]+)", line (\d+)', output)][::-1]
    ts = [(m[1], int(m[2] or m[3])) for m in re.finditer(
        r'((?:file://)?[\w./-]+\.tsx?)(?::(\d+):\d+|\((\d+),\d+\))', output)]
    for name, line in py + ts:
        path = Path(name.replace('file://', ''))
        path = path if path.is_absolute() else Path(copy_root)/path
        try:
            rel = path.resolve().relative_to(Path(copy_root).resolve()).as_posix()
        except ValueError:
            continue
        if rel in source.files:
            yield rel, line


def touched(source, failing, work):
    """Nodes the failing test ran: Python by tracing, in the order each was last entered;
    TypeScript by V8 coverage, which keeps no order."""
    out, cover, shim = work.parent/'touched.json', work.parent/'coverage', work.parent/'shim'
    shim.mkdir(exist_ok=True)
    (shim/'sitecustomize.py').write_text(TRACER)
    command(failing, work, env=dict(
        SPOT_ROOT=str(work.resolve()), SPOT_TOUCHED=str(out), NODE_V8_COVERAGE=str(cover),
        PYTHONPATH=os.pathsep.join([str(shim), str(work), os.environ.get('PYTHONPATH', '')])))
    found = []
    if out.exists():
        for rel, line in json.loads(out.read_text()):
            found.append(source.at(rel.replace('\\', '/'), line))
    for report in cover.glob('*.json') if cover.is_dir() else []:
        for script in json.loads(report.read_text())['result']:
            path = Path(script['url'].replace('file://', ''))
            try:
                rel = path.resolve().relative_to(work.resolve()).as_posix()
            except ValueError:
                continue
            if rel not in source.files:
                continue
            text = source.files[rel]['text']
            for function in script['functions']:
                span = function['ranges'][0]
                if span['count'] and function['functionName']:
                    found.append(source.at(rel, text[:span['startOffset']].count('\n') + 1))
    return [k for k in dict.fromkeys(found) if k]


# ---------------------------------------------------------------- one function for another

def apply(source, key, patch):
    """(new file text, fingerprint) or a reason the patch is not one function of that name."""
    rel, node = source.node(key)
    text, short = source.files[rel]['text'], node['name'].split('.')[-1]
    if rel.endswith('.py'):
        body = textwrap.dedent(patch).strip('\n') + '\n'
        try:
            tree = ast.parse(body)
        except SyntaxError as error:
            return None, f'does not parse: {error.msg} at line {error.lineno}'
        if len(tree.body) != 1 or not isinstance(tree.body[0], (ast.FunctionDef,
                                                               ast.AsyncFunctionDef)) \
                or tree.body[0].name != short:
            return None, f'must be exactly the one function {short}'
        lines = text.splitlines(keepends=True)
        first = lines[node['line'] - 1]
        indent = first[:len(first) - len(first.lstrip())]
        new = textwrap.indent(body, indent)
        result = ''.join(lines[:node['line'] - 1]) + new + ''.join(lines[node['endLine']:])
        return (result, fingerprint(tree.body[0])), None
    with tempfile.NamedTemporaryFile('w', suffix='.ts', delete=False) as handle:
        handle.write(patch)
    try:
        single = node_tool('single', node['name'] if '.' in node['name'] else short, handle.name)
    finally:
        os.unlink(handle.name)
    if not single['ok']:
        return None, f'must be exactly the one function {short}'
    return (text[:node['start']] + patch.strip() + text[node['end']:], single['fingerprint']), None

