"""Spot heal: find the failing function, try several small patches to it, keep one that passes.

Plain code except one `propose` call per round (and one `pick` when code cannot name the node).
Python and TypeScript. The patch replaces one function or method; tests are never written.
One writable field per repair, stop on repetition, defer on exhaustion, keep every attempt, and
locate with parser or compiler diagnostics.

usage: spot_heal.py ROOT --failing CMD --suite CMD --tests PATH... --propose CMD
                    [--readers CMD] [--pick CMD] [--node FILE::NAME] [--cap 3] [--record FILE]
                    [--before CMD]
CMD is a shell command run in a copy of ROOT; exit 0 means pass. --propose reads a JSON packet
on stdin and prints {"patches": ["<whole replacement function>", ...]}. --pick reads
{"candidates": [...], "failure": "..."} and prints {"node": "file::name"}.
--before runs in ROOT once, before the first patch; if it fails nothing is patched. A repair run by
hand passes `tombstone.py born ...` there, so the fault is frozen while it still exists.
Exit 0 healed, 2 set aside at the cap or on repetition, 3 no node could be named.
"""
import argparse
import ast
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import flow                                                           # noqa: E402
import inject                                                         # noqa: E402
SKIP = shutil.ignore_patterns('node_modules', '.git', '__pycache__')

TRACER = '''
import atexit, json, os, sys, threading
root, out, seen = os.environ['SPOT_ROOT'], os.environ['SPOT_TOUCHED'], set()
def call(frame, event, arg):
    code = frame.f_code
    # Functions only: a module or class body also "runs", and starts on someone else's line.
    if event == 'call' and code.co_flags & 1 and code.co_filename.startswith(root):
        seen.add((os.path.relpath(code.co_filename, root), code.co_firstlineno))
sys.settrace(call); threading.settrace(call)
atexit.register(lambda: open(out, 'w').write(json.dumps(sorted(seen))))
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


def unmarked(suffix, text, nodes):
    """Canaries are not a change of code: take each fingerprint from the text without them."""
    bare = flow.clean(text, suffix)
    if suffix == '.py':
        found = python_nodes(bare)
    else:
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/('bare' + suffix)
            path.write_bytes(bare.encode('utf-8'))
            found = node_tool('outline', str(path))['nodes']
    nodes[:] = [n for n in nodes if n['name'] != '_rha_f']   # the marker header's fallback
    for node, clean in zip(nodes, found):
        node['fingerprint'] = clean['fingerprint']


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
                if '~f:' in text:
                    unmarked(path.suffix, text, nodes)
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
    """Nodes the failing test ran: Python by tracing, TypeScript by V8 coverage."""
    out, cover, shim = work.parent/'touched.json', work.parent/'coverage', work.parent/'shim'
    shim.mkdir(exist_ok=True)
    (shim/'sitecustomize.py').write_text(TRACER)
    command(failing, work, env=dict(
        SPOT_ROOT=str(work.resolve()), SPOT_TOUCHED=str(out), NODE_V8_COVERAGE=str(cover),
        PYTHONPATH=os.pathsep.join([str(shim), str(work), os.environ.get('PYTHONPATH', '')])))
    found = []
    if out.exists():
        for rel, line in json.loads(out.read_text()):
            found.append(source.at(rel, line + 0))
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


def locate(source, output, failing, work, pick):
    for rel, line in frames(source, output, work):
        key = source.at(rel, line)
        if key:
            return key, 'trace'
    candidates = touched(source, failing, work)
    if len(candidates) == 1:
        return candidates[0], 'only node touched'
    if candidates and pick:
        code, out, err = command(pick, work, stdin=json.dumps(dict(
            candidates=[dict(node=c, source=source.text(c)) for c in candidates],
            failure=output[-2000:])))
        chosen = json.loads(out)['node'] if code == 0 else None
        if chosen in candidates:
            return chosen, 'picked'
    return None, candidates


# ---------------------------------------------------------------- patching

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


def snapshot(root, tests):
    seen = {}
    for test in tests:
        path = Path(root)/test
        for f in ([path] if path.is_file() else sorted(path.rglob('*'))):
            if f.is_file() and '__pycache__' not in f.parts:
                seen[f.relative_to(root).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
    return seen


def trial(root, rel, text, checks, tests):
    """Run the checks on a throwaway copy. Returns the reason it failed, or None."""
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)/'work'
        shutil.copytree(root, work, ignore=SKIP, symlinks=True)
        link_modules(root, work)
        (work/rel).write_bytes(text.encode())
        frozen = snapshot(work, tests)
        for label, check in checks:
            code, out, err = command(check, work)
            if code:
                return f'{label} failed: ' + (out + err)[-800:]
            if snapshot(work, tests) != frozen:
                return f'{label} changed a frozen test'
    return None


def link_modules(root, work):
    modules = Path(root)/'node_modules'
    if modules.exists():
        (Path(work)/'node_modules').symlink_to(modules.resolve())


def packet(source, key, output, failed, test=None):
    rel, node = source.node(key)
    short = node['name'].split('.')[-1]
    callees = [k for k in source.all() if k != key and k.split('::')[1].split('.')[-1] in node['calls']]
    readers = [k for k in source.all() if k != key and short in source.node(k)[1]['calls']]
    return dict(**({'test': test} if test else {}), language='python' if rel.endswith('.py') else 'typescript', node=key,
                source=source.text(key), failure=output[-2000:],
                callees={k: source.text(k) for k in callees},
                readers={k: source.text(k) for k in readers},
                failed=failed,
                want='Several different small patches. Each is the whole replacement for this one '
                     'function, nothing else.')


def heal(root, failing, suite, tests, propose, readers=None, pick=None, node=None, cap=3,
         test=None, before=None):
    root = Path(root).resolve()
    record = dict(rounds=[], status=None, node=None)
    source = Source(root, tests)
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)/'work'
        shutil.copytree(root, work, ignore=SKIP, symlinks=True)
        link_modules(root, work)
        code, out, err = command(failing, work)
        if code == 0:
            return dict(record, status='not_failing')
        output = out + err
        key, how = (node, 'given') if node else locate(source, output, failing, work, pick)
        output = output.replace(str(work), '.')
    if not key:
        return dict(record, status='no_node', candidates=how, failure=output[-2000:])
    record.update(node=key, located_by=how)
    if before:
        code, out, err = command(before, root)
        if code:
            return dict(record, status='set_aside',
                        why='not patched, the step before patching failed: ' + (out + err)[-400:])
    rel, found = source.node(key)
    seen = {found['fingerprint']} - {None}
    checks = [('failing test', failing), ('suite', suite)] + (
        [('reader suite', readers)] if readers else [])
    failed = []
    for number in range(1, cap + 1):
        request = packet(source, key, output, failed, test)
        code, out, err = command(propose, root, stdin=json.dumps(request), timeout=600)
        try:
            patches = json.loads(out)['patches'] if code == 0 else None
            assert isinstance(patches, list) and all(isinstance(p, str) for p in patches)
        except (ValueError, KeyError, TypeError, AssertionError):
            record['rounds'].append(dict(round=number, error=(out + err)[-400:]))
            continue
        attempts, fresh = [], 0
        record['rounds'].append(dict(round=number, request_chars=len(json.dumps(request)),
                                     attempts=attempts))
        for patch in patches:
            applied, reason = apply(source, key, patch)
            if reason:
                attempts.append(dict(patch=patch, disposition='refused', why=reason))
                failed.append(dict(patch=patch, why=reason))
                continue
            text, mark = applied
            if mark in seen:
                attempts.append(dict(patch=patch, disposition='repeat'))
                continue
            seen.add(mark)
            fresh += 1
            why = trial(root, rel, text, checks, tests)
            if why is None:
                attempts.append(dict(patch=patch, disposition='accepted'))
                try:
                    inject.write_changed(root/rel, text.encode())
                except inject.Stop as stop:
                    return dict(record, status='set_aside', why='injector stopped: ' + stop.why)
                return dict(record, status='healed')
            attempts.append(dict(patch=patch, disposition='failed', why=why))
            failed.append(dict(patch=patch, why=why))
        if patches and not fresh and all(a['disposition'] == 'repeat' for a in attempts):
            return dict(record, status='set_aside', why='only repeats: no changed premise')
    return dict(record, status='set_aside', why=f'cap of {cap} rounds')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('root')
    for name in ('--failing', '--suite', '--propose'):
        parser.add_argument(name, required=True)
    parser.add_argument('--tests', nargs='+', required=True, help='frozen test paths under ROOT')
    parser.add_argument('--readers')
    parser.add_argument('--before')
    parser.add_argument('--pick')
    parser.add_argument('--node')
    parser.add_argument('--cap', type=int, default=3)
    parser.add_argument('--record')
    args = vars(parser.parse_args(argv))
    keep = args.pop('record')
    result = heal(**args)
    if keep:
        Path(keep).write_text(json.dumps(result, indent=1))
    print(json.dumps({k: result.get(k) for k in ('status', 'node', 'located_by', 'why')}))
    return dict(healed=0, not_failing=0, set_aside=2, no_node=3)[result['status']]


if __name__ == '__main__':
    sys.exit(main())
