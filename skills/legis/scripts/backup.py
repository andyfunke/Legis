"""When a ruling is missing or turns out wrong: what code alone can still do.

A stall gets three tries in all. A try is a second ask of a fresh worker, or one rerun of a
repair or edit. Nothing here asks a model, and nothing here marks a step passed."""
import ast
import sys
import threading
import unittest
from pathlib import Path

TRIES = 3
CHECKS = ('horus.run_suite',)                 # steps whose verdict is a test run, not an opinion
BUILTIN = set(dir(unittest.TestCase)) | {'append', 'items', 'keys', 'values', 'get', 'split',
                                          'join', 'lower', 'upper', 'strip'}


def new():
    return dict(tries=0, refuted=[], ruled=None, aside=None)


def bounded(call, seconds):
    """The same asker, but a worker that says nothing for this long counts as failed."""
    def ask(packet):
        box, done = {}, threading.Event()

        def run():
            try:
                box['reply'] = call(packet)
            except BaseException as error:
                box['error'] = error
            done.set()
        threading.Thread(target=run, daemon=True).start()
        if not done.wait(seconds):
            raise TimeoutError(f'no answer within {seconds} seconds')
        if 'error' in box:
            raise box['error']
        return box['reply']
    return ask


# Loom ----------------------------------------------------------------------------------------

def written(node):
    """Files this step changed: outputs it did not also read unchanged."""
    paths, read = node.get('paths') or {}, set(node.get('in') or [])
    return [paths[k.split('@')[0]] for k in node.get('out') or []
            if k not in read and k.split('@')[0] in paths]


def verdict(node, gates):
    """'bad', 'good', or None where the step has no check of its own."""
    if node.get('status') == 'failed' or node.get('tampered'):
        return 'bad'
    if address(node) in gates or node.get('op') in CHECKS:
        return 'good'
    return None


def address(node):
    return str(node.get('step')).partition('#')[0].partition('/')[2]


def lane(node):
    return address(node).rsplit('/', 1)[0]


def loom(path, gaps, gates):
    """path: the walk, causes first. Name the one step that wrote what the first failed check
    refused, or say why code cannot tell. A failed test run is only cleared by an earlier test
    run: a judge's pass does not clear a writer that a test then refutes."""
    def cannot(why, bad=None, good=None):
        return dict(verdict='cannot tell', why=why, node=None, failed=bad, last_good=good)

    if gaps:
        return cannot('the record has a gap: ' + gaps[0])
    at = next((i for i, n in enumerate(path) if verdict(n, gates) == 'bad'), None)
    if at is None:
        return cannot('every recorded step passed its check or has none')
    bad = path[at]
    mechanical = bad.get('op') in CHECKS

    def cleared(n):
        return verdict(n, gates) == 'good' and (not mechanical or n.get('op') in CHECKS)
    mine = [n for n in path[:at + 1] if lane(n) == lane(bad)]
    good = next((i for i in range(len(mine) - 2, -1, -1) if cleared(mine[i])), None)
    last = None if good is None else mine[good]['step']
    if bad.get('tampered'):
        return cannot('a judge changed the files it judged', bad['step'], last)
    if ':' not in lane(bad) or lane(bad).partition('/')[2].startswith('edge:'):
        return cannot('a crossing failed while its parts passed', bad['step'], last)
    wrote = [n for n in mine[0 if good is None else good + 1:]
             if written(n) and address(n) not in gates and n is not bad]      # gates only judge
    if len(wrote) != 1:
        return cannot(('no step of this lane wrote a file since the last check' if not wrote else
                       'the fault may be in any of: ' + ', '.join(n['step'] for n in wrote)),
                      bad['step'], last)
    return dict(verdict='located', why=None, node=wrote[0]['step'], failed=bad['step'],
                last_good=last, mechanical=mechanical)


def repairable(found, spec_gaps):
    """Code may be rerun without a ruling only for a located, mechanical failure in a Build
    lane that has no recorded specification gap."""
    if found['verdict'] != 'located' or not found['mechanical']:
        return False
    failed = found['failed'].partition('#')[0].partition('/')[2].rsplit('/', 1)[0]
    return found['node'].split('/')[1] == 'Build' and \
        not any(str(g.get('address')).rsplit('/', 1)[0] == failed for g in spec_gaps)


# Never built ---------------------------------------------------------------------------------

def declared(sliced):
    """(operation names, names a test may ask for) from the typed tables of the slice."""
    import contracts_gen
    types, ports = contracts_gen.parse(sliced)
    ops = {o[0] for _, listed in ports for o in listed}
    names = set(ops) | set(types) | {p for p, _ in ports}
    for kind, body in types.values():
        if kind == 'record':
            names |= {n.rstrip('?') for n, _ in body}
        elif kind == 'enum':
            names |= set(body)
    return ops, names


def defined(source):
    """Every name a Python module defines, at any depth."""
    found = set()
    for n in ast.walk(ast.parse(source)):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            found.add(n.name)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            found.add(n.id)
        elif isinstance(n, ast.alias):
            found.add(n.asname or n.name.partition('.')[0])
    return found


def used(source, modules):
    """Names a test takes from the code under test: imports from it, attributes it reads and
    string keys it looks up. A test that imports some other unknown module cannot be read."""
    found = set()
    for n in ast.walk(ast.parse(source)):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            heads = [n.module or ''] if isinstance(n, ast.ImportFrom) else [a.name for a in n.names]
            if any(h.partition('.')[0] not in modules | set(sys.stdlib_module_names)
                   for h in heads):
                raise ValueError('the test imports a module no step wrote')
            if isinstance(n, ast.ImportFrom) and n.module in modules:
                found |= {a.name for a in n.names}
        elif isinstance(n, ast.Attribute) and not (
                isinstance(n.value, ast.Name) and n.value.id in ('unittest', 'sys', 'os')):
            found.add(n.attr)
        elif isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant) \
                and isinstance(n.slice.value, str):
            found.add(n.slice.value)
    return found - BUILTIN - modules


def never_built(nodes, card, sliced):
    """True only when code can see both: (a) a declared operation the frozen test asks for is in
    none of the built files, and (b) the test asks for nothing the declared types and operations
    lack. Python only. Anything it cannot read is False, which leaves repair locked."""
    mine = [n for n in nodes.values() if str(n.get('scope', '')).partition(':')[2] == card]
    design = [n for n in mine if '/Testgen/' in n['step']]
    build = [n for n in mine if '/Testgen/' not in n['step']]
    if not sliced or not any(n.get('op') == 'megistus.code' for n in build):
        return False
    tests = sorted({p for n in design for p in (n.get('paths') or {}).values()})
    made = sorted({p for n in build for p in (n.get('paths') or {}).values() if p not in tests})
    if not tests or any(not p.endswith('.py') for p in tests + made):
        return False
    try:
        ops, names = declared(sliced)
        have = set()
        for p in made:
            have |= defined(Path(p).read_text(encoding='utf-8'))
        modules = {Path(p).stem for p in made} | {card, card.replace('-', '_')}
        asked = set()
        for p in tests:
            asked |= used(Path(p).read_text(encoding='utf-8'), modules)
    except (OSError, SyntaxError, TypeError, ValueError, AttributeError):
        return False
    return bool(asked & (ops - have)) and asked <= names
