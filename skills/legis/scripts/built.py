"""The check of a feature that is built: does it do anything that no row asks for? No model, nothing is changed.

Three questions, each answered by running or reading the code:
  open pieces   every statement, condition, operator and value is altered, one at a time, and the suite is run. A piece
                that no test runs, or whose change no test notices, is open: the feature can do anything there and stay green.
  surface       what can be called and with what, and what the code takes from outside, that the rows don't have.
  beside        the feature and its rows as code get the same runs. The first answer that differs is a failing call.

`beside` finds a fault: it goes to Healing with its run. `surface` names an addition. An open piece is only a place to
look at, because a piece the rows demand can be written so that its change shows nothing. Nothing is ever taken out here.

usage: built.py MODULE.py TESTDIR PATH[:PATH]     -> one line of JSON
       built.py rows STORE SCOPE MODULE.py TESTDIR --out FILE [--beside]
                                                  all three questions; --beside asks the third one only
"""
import ast
import importlib.machinery
import itertools
import json
import os
import random
import shutil
import signal
import sys
import tempfile
import time
import unittest
from collections import deque
from pathlib import Path

import enclosure
import versions

OTHER = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt,
         ast.Is: ast.IsNot, ast.IsNot: ast.Is, ast.In: ast.NotIn, ast.NotIn: ast.In,
         ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.FloorDiv, ast.FloorDiv: ast.Mult, ast.Mod: ast.Mult}
OUTSIDE = {'open', 'print', 'input', 'exec', 'eval', '__import__', 'globals', 'setattr', 'getattr', 'compile'}
DECLARES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Pass, ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal)


def words(node):
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)


def pieces(source):
    """(line, what is altered, the altered source) for every piece of every function."""
    tree, skip, done = ast.parse(source), set(), set()
    for n in ast.walk(tree):                                    # annotations and texts for people do nothing
        aside = [getattr(n, a) for a in ('annotation', 'returns') if getattr(n, a, None) is not None]
        aside += [n] * isinstance(n, ast.JoinedStr) + ([n.value] if words(n) else [])
        skip |= {id(x) for a in aside for x in ast.walk(a)}

    def show(node):
        return ast.unparse(node).split('\n')[0]
    for function in [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]:
        for node in ast.walk(function):
            if id(node) in skip or node is not function and id(node) in done:
                continue
            done.add(id(node))
            for block in (getattr(node, f, None) for f in ('body', 'orelse', 'finalbody')):
                for i, one in enumerate(block if isinstance(block, list) else ()):
                    if not isinstance(one, DECLARES) and not words(one) and ('out', id(one)) not in done:
                        done.add(('out', id(one)))
                        block[i] = ast.Pass()
                        yield one.lineno, 'taken out: ' + show(one), ast.unparse(tree)
                        block[i] = one
            if isinstance(node, (ast.If, ast.IfExp, ast.While)):
                test = node.test
                for value in (True, False)[isinstance(node, ast.While):]:
                    node.test = ast.Constant(value)
                    yield test.lineno, f"{'always' if value else 'never'}: {show(test)}", ast.unparse(tree)
                node.test = test
            if isinstance(node, ast.BoolOp):
                every = node.values
                for one in every:
                    node.values = [v for v in every if v is not one]
                    node.values *= 1 + (len(node.values) == 1)
                    yield one.lineno, 'condition taken out: ' + show(one), ast.unparse(tree)
                node.values = every
            if isinstance(node, ast.Compare) and type(node.ops[0]) in OTHER:
                was, name = node.ops[0], show(node)
                node.ops[0] = OTHER[type(was)]()
                yield node.lineno, 'operator changed: ' + name, ast.unparse(tree)
                node.ops[0] = was
            if isinstance(node, ast.BinOp) and type(node.op) in OTHER and not isinstance(node.left, (ast.Constant, ast.JoinedStr)):
                was, name = node.op, show(node)
                node.op = OTHER[type(was)]()
                yield node.lineno, 'operator changed: ' + name, ast.unparse(tree)
                node.op = was
            for field, value in ast.iter_fields(node):
                if isinstance(value, ast.BinOp) and id(value) not in skip:
                    for side in (value.left, value.right):
                        setattr(node, field, side)
                        yield value.lineno, f'only {show(side)} of {show(value)}', ast.unparse(tree)
                    setattr(node, field, value)
            if isinstance(node, ast.Constant) and type(node.value) in (bool, int, float, str, bytes):
                was = node.value
                node.value = not was if type(was) is bool else was + {str: '~', bytes: b'~'}.get(type(was), 1)
                yield node.lineno, f'value changed: {was!r}', ast.unparse(tree)
                node.value = was


def names(folder):
    return [f'{file.stem}.{c.name}.{f.name}' for file in sorted(Path(folder).glob('test_*.py'))
            for c in ast.parse(file.read_text()).body if isinstance(c, ast.ClassDef)
            for f in c.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and f.name.startswith('test')]


def _start(module, source, paths, tests, folder, seconds=None):
    """The tests in a process of their own, with this source in the module's place. seconds None: note the lines run."""
    reads, writes = os.pipe()
    child = os.fork()
    if child:
        os.close(writes)
        return child, reads
    try:
        os.setsid()
        signal.signal(signal.SIGALRM, signal.SIG_DFL)
        nothing = os.open(os.devnull, os.O_RDWR)
        for i in (0, 1, 2):
            os.dup2(nothing, i)
        if seconds:
            signal.setitimer(signal.ITIMER_REAL, seconds)
        os.environ['TMPDIR'] = tempfile.tempdir = tempfile.mkdtemp(prefix='built-')
        os.chdir(folder)
        sys.path[:0] = [folder, *paths]
        loader, seen, found = importlib.machinery.SourceFileLoader, set(), {}
        data, stats = loader.get_data, loader.path_stats

        def path_stats(self, path):
            if path == module:
                raise OSError                                   # never a cached one
            return stats(self, path)
        loader.get_data = lambda self, path: source.encode() if path == module else data(self, path)
        loader.path_stats = path_stats
        if not seconds:
            watch = sys.monitoring
            watch.use_tool_id(3, 'built')
            watch.set_events(3, watch.events.LINE)
            watch.register_callback(3, watch.events.LINE, lambda code, line: (
                seen.add(line) if code.co_filename == module else None, watch.DISABLE)[1])
        for test in tests:
            result, began = unittest.TestResult(), time.time()
            if not seconds:
                seen.clear()
                sys.monitoring.restart_events()
            try:
                unittest.defaultTestLoader.loadTestsFromName(test).run(result)
                green = bool(result.testsRun) and result.wasSuccessful()
            except BaseException:
                green = False
            found[test] = green, time.time() - began, sorted(seen)
            if seconds and not green:
                break
        shutil.rmtree(tempfile.tempdir, ignore_errors=True)
        with os.fdopen(writes, 'w') as out:
            json.dump(found, out)
    finally:
        os._exit(0)


def _answer(child, reads):
    with os.fdopen(reads, 'rb') as file:
        data = file.read()
    os.waitpid(child, 0)
    try:
        os.killpg(child, signal.SIGKILL)
    except OSError:
        pass
    return json.loads(data) if data else None


def open_pieces(module, folder, paths, source=None, cores=None):
    """-> {'tests', 'red': [test], 'pieces', 'never_run': [(line, what)], 'open': [(line, what)]}"""
    module, folder = str(Path(module).resolve()), str(Path(folder).resolve())
    source, every = Path(module).read_text() if source is None else source, names(folder)
    began = time.time()
    base = _answer(*_start(module, source, paths, every, folder)) or {}
    whole = time.time() - began                                 # starting up and every test: the measure for a hang
    green = {t: v for t, v in base.items() if v[0]}
    ran = {line for v in base.values() for line in v[2]}
    tree, spans = ast.parse(source), {}
    for n in ast.walk(tree):                                    # a line belongs to the statement it is part of
        if isinstance(n, ast.stmt) and not isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            last = max(n.lineno, n.body[0].lineno - 1 if hasattr(n, 'body') else n.end_lineno)
            spans.update(dict.fromkeys(range(n.lineno, last + 1), range(n.lineno, last + 1)))
    met, todo, unrun = {ast.unparse(tree)}, [], []
    for line, what, altered in pieces(source):
        if altered in met:
            continue
        met.add(altered)
        span = {*spans.get(line, [line])}
        if span & ran:
            todo.append((line, what, altered, sorted((t for t, v in green.items() if span & {*v[2]}), key=lambda t: green[t][1])))
        else:
            unrun.append((line, what))

    def notices(tests, started):
        found = tests and _answer(*started)
        return bool(tests and (not found or not all(v[0] for v in found.values())))     # no answer: it hangs or falls over
    told, waiting, flying = [], deque(todo), deque()
    while waiting or flying:
        while waiting and len(flying) < (cores or enclosure.processors()):
            *_, altered, tests = waiting.popleft()
            flying.append((tests, tests and _start(module, altered, paths, tests, folder, 10 * whole)))
        told.append(notices(*flying.popleft()))
    return dict(tests=len(every), red=sorted({*every} - green.keys()), pieces=len(todo) + len(unrun), never_run=unrun,
                open=[(line, what) for (line, what, *_), t in zip(todo, told) if not t])


def surface(source, asked=''):
    """What the feature has and its rows as code don't: [(kind, name)]."""
    def of(text):
        tree = ast.parse(text)
        own = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)} | {
            n.arg for n in ast.walk(tree) if isinstance(n, ast.arg)} | {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        found = {('call', f"{n.name}({', '.join(a.arg for a in (*n.args.args, *n.args.kwonlyargs))})",
                  n.name, len(n.args.args) + len(n.args.kwonlyargs) + bool(n.args.vararg) + bool(n.args.kwarg))
                 for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith('_')}
        found |= {('outside', n.id, n.id, 0) for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id in OUTSIDE - own}
        return found | {('outside', a.name, a.name, 0) for n in ast.walk(tree)
                        if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    has = {(kind, name, count) for kind, _, name, count in of(asked)}
    return sorted((kind, shown) for kind, shown, name, count in of(source) if (kind, name, count) not in has)


class Whole(int):
    """A whole number that isn't quite an int."""


def runs(rows, source):
    """The runs that go through both: every number the rows and the feature name, then blind trees, as many as there
    are pairs of such numbers, then each operation as often as a number that only the feature names."""
    named = {n.value for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Constant) and type(n.value) is int}
    marks = enclosure.Marks(rows, map(str, named))
    near = marks.near
    first = () if not marks.opens else ((marks.opens[0], 1),)
    for name in marks.names:
        for given in itertools.product(*(listed or [*near, *marks.odd, *map(Whole, near)] for listed in marks.takes[name])):
            yield *first, (name, *given)
    if not rows.kept:
        return
    most = {}                                                   # the largest accepted input of each operation
    for seed in range(len(near) ** 2):
        run, env = enclosure.tree(rows, marks, seed), dict(rows.start)
        yield run
        for name, *given in run:
            answer, env = rows.run(name, rows.step(name, given, env))
            if all(type(v) in (int, str) for v in given) and not enclosure.refuses(answer, rows):
                most[name] = max(most.get(name, tuple(given)), tuple(given), key=repr if marks.takes[name] != [None] else None)
    for name in marks.names:                                    # what needs two others before it
        for before in itertools.product([*most.items()], repeat=2) if name not in most else ():
            env = dict(rows.start)
            for step in (*first, *((n, *given) for n, given in before)):
                env = rows.run(step[0], rows.step(step[0], step[1:], env))[1]
            most.update({n: tuple(given) for n, *given in marks.steps(rows.keep(env)) if n == name and name not in most
                         and not enclosure.refuses(rows.run(n, rows.step(n, given, env))[0], rows)})
    for count in sorted(named - {n for o in rows.ops.values() for n in enclosure.numbers(o)}):
        for name, given in most.items() if count > 0 else ():
            small = name, *(1 if type(v) is int else v for v in given)
            for before, after in itertools.product(most.items(), repeat=2):
                if given and name not in marks.opens:
                    yield *first, (before[0], *before[1]), *[small] * (count + 1), (after[0], *after[1])


def within(seconds, ask, given):
    """An operation that does not come back is a wrong answer too."""
    if not seconds:
        return ask(*given)

    def late(*_):
        raise TimeoutError
    signal.signal(signal.SIGALRM, late)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return ask(*given)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def opener(book, name, source):
    """call() for a feature that is opened by a call: each time a fresh one, {operation: function}."""
    ops, scope = {n: o for n, o in book['ops'].items() if o['owner'] == name}, {}
    exec(f"from contracts import {', '.join(sorted(book['fields']))}\nclass Given:\n    pass\n{versions.answers(book)}", scope)
    make = fresh(source)

    def call():
        code, app = {**scope, **make()}, {}

        def opens(*given):
            app['is'] = eval(versions.opened(ops[book['opening']], given), code)
        return {n: opens if n == book['opening'] else lambda *given, n=n: getattr(app['is'], n)(*given) for n in ops}
    return call


def beside(rows, source, call=None, seconds=None):
    """The first run whose answers differ: {'run', 'step', 'want', 'got'} or None.
    seconds: how long one operation may take; without it, as long as it wants.
    call(): a fresh feature as {operation: function}, when it isn't a module of plain functions. When the rows bound every input, every input there is is asked."""
    keep, alone = sys.stdout, call or fresh(source)
    with open(os.devnull, 'w') as sys.stdout:
        try:
            for run in runs(rows, source):
                feature, env = alone(), dict(rows.start)
                for at, (name, *given) in enumerate(run):
                    want, env = rows.run(name, rows.step(name, given, env))
                    env = rows.keep(env)
                    try:
                        got = rows.answer(within(seconds, feature[name], given))
                    except Exception as error:
                        got = 'refuses', type(error).__name__
                    if repr(got) != repr(want):
                        return dict(run=run[:at + 1], step=at + 1, want=want, got=got)
        finally:
            sys.stdout = keep
    if call or any(kind == 'outside' for kind, _ in surface(source, rows.source())):
        return None                                             # what waits or writes isn't asked millions of times
    late = enclosure.everywhere(rows, {0: source})
    if not late:
        return None
    (name, *given), = late[0]
    return dict(run=late[0], step=1, want=rows.run(name, rows.step(name, given, {}))[0],
                got=enclosure.told_here(fresh(source)()[name], given))


def fresh(source):
    """A feature of plain functions, as new each time."""
    code = compile(source, 'feature', 'exec')

    def call():
        scope = {'__name__': 'feature'}
        exec(code, scope)
        return scope
    return call


def whole(store, scope, module, folder, out, only=False):
    """The three questions for one feature with rows, into a file."""
    import mechanical
    book, source = mechanical.opened(store, scope), Path(module).read_text()
    rows, began = enclosure.Rows(book, book['name']), time.time()
    found = {} if only else dict(open_pieces(module, folder, [p for p in sys.path if p]), surface=surface(source, rows.source()))
    tests = names(folder)
    base = _answer(*_start(str(Path(module).resolve()), source, [p for p in sys.path if p], tests, str(Path(folder).resolve()))) if tests else {}
    slow = max([v[1] for v in (base or {}).values()], default=0)         # the slowest test: the measure for one that hangs
    found['beside'] = beside(rows, source, opener(book, book['name'], source) if book['opening'] else None, 10 * max(slow, time.time() - began))
    Path(out).write_text(json.dumps(found))


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    if sys.argv[1] == 'rows':
        whole(*sys.argv[2:6], sys.argv[7], '--beside' in sys.argv)
    else:
        print(json.dumps(open_pieces(sys.argv[1], sys.argv[2], sys.argv[3].split(':'))))
