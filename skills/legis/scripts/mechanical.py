#!/usr/bin/env python3
"""Mechanical Testgen: a specification in, the smallest set of falsifiable tests out. No model.

usage: mechanical.py cases STORE SCOPE [--read FILE ...] --out DIR
                                                      DIR/cases.json: the case tree Horus takes
                                                      DIR/enclosure.json: the sieve while it empties, then the verdict
                                                      DIR/open.json: the rows English takes over, with their survivors
       mechanical.py write STORE SCOPE [--read FILE ...] --cases FILE --out DIR [--whole]
                                                      the tests, a witness beside them
                                                      --found DIR/found.pickle: the choice of that firing, not searched for again
       mechanical.py closes DIR/open.json TESTS [PATH ...]  the survivors that English's tests let through
       mechanical.py find DIR WHAT                       the tests a rule or key gave, or the keys a test came from
STORE is what slices.py admitted. One firing opens the pieces of its own epoch by key@revision, no
others. SCOPE is card:NAME or ROOT. ROOT opens the joins, and takes each feature as --read: the
witness files of the frozen suites, refused when they came from other revisions than the store has.
FILE is the frame's archimedes record. --whole writes the second set that ROOT needs.

declarants.py reads the rules, versions.py makes every wrong version, enclosure.py empties the sieve of them on idle
processors, andyfunke/archimedes chooses: reduce_cases merges inputs that no wrong version tells apart, decoder reads
the choice back. The suite is closed when no wrong version is open. A SIGTERM ends the search with what it has. An
open sentence is a cut, and so is a row with a survivor.

A host calls perform(frame): one line for every step of this Testgen that Horus hands to the bound runner.
"""
import argparse
import ast
import hashlib
import inspect
import json
import os
import pickle
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections import Counter
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import declarants
import enclosure
import slices
import versions
sys.path.append(str(HERE.parents[1]/'horus/scripts'))
import archimedes

TIED = 3             # rows judged together in one run, unless --together says otherwise
HEAD = '''import unittest
{imports}

def seen(call, given, refusal=None):
    try:
        value = call(*given)
    except Exception as error:
        names = [c.__name__ for c in type(error).__mro__]
        return 'refuses', refusal if refusal in names else names[0]
    return type(value).__name__, value


{records}class {name}(unittest.TestCase):
'''


FIELDS = {}                              # the fields the rows state of each record


def said(value):
    """A value written out, so that 1 is not taken for True: a record by the fields the rows state, a word of an
    enumeration as the word."""
    name, value = type(value).__name__, getattr(value, 'value', value) if isinstance(value, str) else value
    if name in FIELDS:
        return f"{name}({', '.join(f'{f}={said(getattr(value, f, None))}' for f in FIELDS[name])})"
    if type(value) in (list, tuple):
        return f"{type(value).__name__}({', '.join(map(said, value))})"
    if type(value) is dict:
        return f"{{{', '.join(f'{said(k)}: {said(v)}' for k, v in value.items())}}}"
    return repr(value)


def plain(answer):
    name, value = answer
    return answer if name == 'refuses' else said(value)


SAID = '\n\n'.join(map(inspect.getsource, (said, plain)))
RECORDS = '''FIELDS = {fields}


{said}


class Given:
    """What the earlier features answer, from the rows."""
{given}

'''


GIVES = '''def record(name, said):
    """An input the contract declares as a record. What the rows leave out of it is filled in plainly."""
    try:
        contracts = importlib.import_module('contracts')
        cls = getattr(contracts, name)
    except (ImportError, AttributeError):
        return types.SimpleNamespace(**said)

    def plain(kind):
        if typing.get_origin(kind) is typing.Union:
            return None
        kind = typing.get_origin(kind) or kind
        if isinstance(kind, type) and issubclass(kind, enum.Enum):
            return next(iter(kind))
        if dataclasses.is_dataclass(kind):
            return record(kind.__name__, {{}})
        return kind() if kind in (str, int, bool, bytes, list, dict) else None
    return cls(**{{n: said[n] if n in said else plain(k) for n, k in typing.get_type_hints(cls).items()}})


{names}


'''


def recorded(value):
    """The names of the records in an input."""
    if isinstance(value, declarants.Record):
        return {repr(value).partition('(')[0]}.union(*map(recorded, value.__dict__.values()))
    if isinstance(value, dict):
        value = [*value, *value.values()]
    return set().union(*map(recorded, value)) if isinstance(value, (list, tuple)) else set()


def compiled(text):
    scope = {}
    exec(text, scope)
    return scope


REFUSES = {'refuses'}                    # answers that refuse


def refused(answer):
    return answer[0] in REFUSES


def written(answer):
    """What ask() gives, as plain() writes it."""
    name, value = answer
    return answer if name == 'refuses' else said(declarants.Record(name, **dict(value)) if name in FIELDS else value)


def ask(call, given):
    try:
        value = call(*given)
        name = type(value).__name__
        return name, tuple((f, getattr(value, f, None)) for f in FIELDS[name]) if name in FIELDS else value
    except Exception as error:
        return 'refuses', type(error).__name__


def session(text):
    """A module that keeps something, as one call: the steps of a session, each from a fresh start."""
    code = compile(text, 'rules', 'exec')

    scope = {}
    exec(code, scope)
    fresh = {k: v for k, v in scope.items() if not callable(v) and k[:2] != '__'}

    def run(*steps):
        scope.update({k: v.copy() if type(v) is dict else v for k, v in fresh.items()})
        return tuple(ask(call(scope, name), given) for name, *given in steps)
    return run


def call(scope, name):
    """'ride(fare)' is one step: the result of the inside goes straight in."""
    outer, _, inner = name.rstrip(')').partition('(')
    return (lambda *a: scope[outer](scope[inner](*a))) if inner else scope[outer]


def path(call, given):
    """The lines of the rules this input runs through."""
    lines = []
    sys.settrace(lambda frame, *_: lambda f, event, arg: lines.append(f.f_lineno))
    try:
        ask(call, given)
    finally:
        sys.settrace(None)
    return tuple(dict.fromkeys(lines))


def size(given):
    return [type(v) is not int for v in given].count(True), sum(
        abs(v) for v in given if type(v) is int), repr(given)


def smallest(duties):
    """case -> duties, preferred cases first. The fewest cases that meet every duty, and how few there could be at least.
    Every shrinking step keeps the optimum, and `least` is how many duties are left that no two share a case for."""
    need, taken, least = frozenset().union(*duties.values()), [], 0
    cases = list(duties)
    while need:
        before = need, len(cases)
        left = {c: duties[c] & need for c in cases}
        cases = [c for i, c in enumerate(cases) if left[c] and not any(
            left[c] < left[k] or left[c] == left[k] and j < i for j, k in enumerate(cases) if j != i)]
        shown = {}
        for c in cases:
            for d in left[c]:
                shown.setdefault(d, set()).add(c)
        only = {next(iter(cs)) for cs in shown.values() if len(cs) == 1}
        taken += [c for c in cases if c in only]
        least += len(only)
        need = need.difference(*(left[c] for c in only))
        rows = sorted(need, key=repr)
        need -= {d for i, d in enumerate(rows) if any(
            shown[e] < shown[d] or shown[e] == shown[d] and j < i for j, e in enumerate(rows) if j != i)}
        if before == (need, len(cases)):
            break
    while need:                                                  # one connected remainder at a time
        part, group = {min(need, key=repr)}, []
        while True:
            group = [c for c in cases if duties[c] & part]
            grown = need.intersection(*[set().union(*(duties[c] for c in group))])
            if grown == part:
                break
            part = grown
        found, rest, apart = [], set(part), set(part)
        while rest:
            found.append(max(group, key=lambda c: len(duties[c] & rest)))
            rest -= duties[found[-1]]
        for c in found[:]:                                       # one that the later ones made needless
            if part <= set().union(*(duties[k] for k in found if k != c)):
                found.remove(c)
        while apart:                                             # duties no one case meets two of
            duty = min(apart, key=lambda d: (sum(d in duties[c] for c in group), repr(d)))
            apart = apart.difference(*(duties[c] for c in group if duty in duties[c]))
            least += 1
        taken += found
        need -= part
    return taken, least


def coded(piece):
    """A row that is one duty with its code. The rubric rows of an epoch (Row, Identity, Scope, ...) are not."""
    return piece['kind'] == 'row' and piece['columns'][0] == 'Row' and {'Kind', 'Declares'} <= {*piece['columns']}


def packet(st, name):
    """The pieces a scope's rows are read from: its own slice, and for ROOT its rows (R07-ROOT) as well. They stay out
    of the slice that English reads, which is the same with this Testgen and without it."""
    _, pieces = slices.packet(st, name)
    if name != 'ROOT':
        return pieces
    every = [dict(json.loads(st.get(r)), key=r) for r in json.loads(st.get(slices.genesis(st.root)))['out']]
    own = [i for i, p in enumerate(every) if coded(p) and p['row'][0].endswith('-ROOT')]
    had = {p['key'] for p in pieces}
    return [every[i] for i in slices.with_context(every, {i for i, p in enumerate(every) if p['key'] in had} | slices.closure(every, own))] \
        if own else pieces


def opened(store, scope, settled=()):
    """One epoch's own pieces and nothing else, read. ROOT adds what the features' firings settled."""
    st = slices.Store(store)
    name = scope.removeprefix('card:')
    epochs = {e['name']: e for e in (json.loads(Path(f).read_text())['epoch'] for f in settled)}
    for e in epochs.values():
        if e['keys'] != [p['key'] for p in slices.packet(st, e['name'])[1]]:
            raise SystemExit(f"{e['name']}: its suite came from another revision of the specification")
    pieces = packet(st, name)
    keys, text = [p['key'] for p in pieces], slices.joined(pieces)
    book = declarants.read(text, name, epochs)
    other = sorted({o['module'] for o in book['ops'].values() if not o['module'].endswith('.py')})
    if other:
        raise SystemExit('rows as code are Python, and this is not: ' + ', '.join(other))
    for e in epochs.values():
        book['ops'].update({n: dict(o, takes=[v and [declarants.literal(ast.parse(x, mode='eval').body) for x in v]
                                              for v in o['takes']]) for n, o in e['ops'].items()})
        book['state'].update({e['name']: e['state']} if e['state'] else {})
    get = lambda key: json.loads(st.get(key))['text']
    FIELDS.update(book['fields']), REFUSES.update(book['refuse'])
    return dict(book, name=name, keys=keys, rules={k: v for e in epochs.values() for k, v in e['rows'].items()} | {
        cells[0]: key for key in keys for cells in [slices.cells(get(key))] if get(key).lstrip().startswith('|') and cells[0].endswith('-' + name)},
                sentences={cells[0]: cells[-1] for key in keys for cells in [slices.cells(get(key))] if get(key).lstrip().startswith('|')})


def touches(book):
    """row -> what it works on: its operation and every name in its code. A join ties its two operations."""
    found = {}
    for name, op in book['ops'].items():
        for line in op['lines']:
            for i in map(int, re.findall(r'{(\d+)}', line)):
                row = op['holes'][i][2]
                found.setdefault(row, {name}).update(
                    {name}, set(re.findall(r'[a-z_]\w*', line.partition(' = ')[0] + ' ' + op['holes'][i][1])) - {'if', 'raise', 'int', 'type', 'not', 'in', 'min'})
    found.update({o['holes'][int(i)][2] + '+': found[o['holes'][int(i)][2]] for o in book['ops'].values()
                  for line in o['lines'] for i in re.findall(r'= {(\d+)}', line) if o['holes'][int(i)][1].startswith('min(')})
    for join in book['joins'].values():
        found[join['rule']] = {join['outer'], join['inner']}
    return found


def tied(rows, on):
    """Whether these rows hang together: each shares something with the rest."""
    rest, reach = list(rows[1:]), set(on[rows[0]])
    while rest:
        near = [r for r in rest if on[r] & reach]
        if not near:
            return False
        reach = reach.union(*(on[r] for r in near))
        rest = [r for r in rest if r not in near]
    return True


def compound(book, of, most, stop=lambda: False):
    """Runs through the whole app that show each wrong version in the company of up to most - 1 other rows, each
    step's answer checked: a mistake that needs those rows to have acted before it can't hide."""
    op, on, ops, keeps = book['joins'][of], touches(book), book['ops'], bool(book['state'])
    owners = list(dict.fromkeys(o['owner'] for o in ops.values()))
    text, module = {o: versions.module(book, o) for o in owners}, lambda fault=None: '\n'.join(
        versions.watched(book, o, fault) for o in owners)
    kept, right = [k for s in book['state'].values() for k in s], session('\n'.join(text.values()))
    parts, near = {n: [n] for n in ops} | {of: [op['inner'], op['outer']]}, {n: enclosure.numbers(ops[n]) for n in ops}
    names = [n for n in ops if keeps and ops[n]['owner'] in book['state']] + [of] * (1 + keeps)
    code, made = compile(module(), 'rules', 'exec'), {}
    for name, o in ops.items():                                      # every wrong version, wrong from the start
        for i, words, new in versions.changes(o, 0, 0):
            if any(f'{{{i}}}' in line for line in o['lines']):
                fault = o['owner'] if o['owner'] in book['state'] else name, i, new
                made[len(made)] = name, words, o['holes'][i][2], fault, compile(module((*fault, ())), 'wrong', 'exec')
    spread, runs, duties = random.Random(0), {}, {}

    def play(code, start, steps):
        """The answers of these steps from a given state, and the rows that act in each."""
        scope, out = {}, []
        exec(code, scope)
        scope.update(start)
        for name, *given in steps:
            scope['_acted'].clear()
            answer = ask(call(scope, name), given)
            out.append((answer, [*scope['_acted']] + [op['rule']] * (name == of), {k: scope[k] for k in kept}))
        return out
    def walks():
        """Runs, one for each wrong version, again and again as long as a round still meets something new."""
        if not keeps:
            rows = enclosure.App(book, of, '\n'.join(text.values()))
            yield from ((of, *g) for g in enclosure.around(rows, enclosure.Marks(rows), of) if all(type(v) is int for v in g))
            return
        walk, before = 0, -1
        while before < len(known) and not stop():
            before = len(known)
            for walk in range(walk, walk + len(made)):
                yield walk
            walk += 1
    known = set()
    for walk in walks():                                             # joined steps too are refused at times
        run, acted, seen, state = [], [], [], {}
        while len(run) < (4 + walk % 9 if keeps else 1):
            name = spread.choice(names) if keeps else of
            step = (name, *(spread.choice(near[parts[name][0]]) for _ in ops[parts[name][0]]['params'])) if keeps else walk
            (answer, now, after), = play(code, state, [step])
            if refused(answer) and not keeps:
                break
            if not refused(answer) or spread.random() < .2:
                run.append(step), acted.append((state, set(seen), now)), seen.extend(now)
                state = after
        runs[repr(run)], duties[repr(run)], answers = tuple(run), set(), [a for a, *_ in play(code, {}, run)]
        for at, (state, before, now) in enumerate(acted):
            for which, (name, _, row, _, wrong) in made.items():
                if name in parts[run[at][0]] and [a for a, *_ in play(wrong, state, run[at:])] != answers[at:]:
                    mine = [r for r in now if r.rstrip('+') == row]
                    past = before | set(now[:now.index(mine[0])] if mine else [
                        r for r in now if ops[op['inner']]['owner'] != ops[name]['owner'] == ops[op['outer']]['owner'] and r.rstrip('+') in {
                            h[2] for h in ops[op['inner']]['holes']}] if name == op['outer'] else ())
                    some = [c for k in range(1, most) for c in combinations(sorted(past - {row}), k) if tied((row, *c), on)]
                    found = archimedes.interactions({0: {(row, *c): which for c in some}}, [((row, *c),) for c in some])[0] if some else set()
                    duties[repr(run)] |= found
                    known |= found
    need, tests, met = set().union(*duties.values()), [], {tuple(sorted(c)) for d in duties.values() for (c,), _ in d}
    while need:                                                      # far too many for the exact search
        best = max(duties, key=lambda i: (len(duties[i] & need), -len(i)))
        new, run, wrong = duties[best] & need, runs[best], []
        need -= new
        for ((row, *some),), (which,) in sorted(new, key=lambda d: (-len(d[0][0]), repr(d))):
            if len(wrong) == 3:
                break
            _, words, _, fault, _ = made[which]
            change = {o: versions.watched(book, o, (*fault, some)) for o in owners}
            if session('\n'.join(change.values()))(*run) != right(*run):
                wrong.append((f"{words} once {' and '.join(some)} acted", change))
        acts = [now for _, now, _ in play(code, {}, run)]
        if wrong:
            tests.append(dict(of=of, calls=[run], want=[('tuple', right(*run))], text=text, shows=len(new), wrong=wrong,
                              keeps=True, acts=acts, rows=sorted({r.rstrip('+') for a in acts for r in a})))
    apart = [c for k in range(2, most + 1) for c in combinations(sorted({*on} - {op['rule']}), k)
             if tied(c, on) and c not in met]
    return tests, len(met), [' + '.join(c) for c in apart]


def ordered(text, book, a, b):
    """Whether two operations, somewhere, leave different things behind when they change places."""
    code, runs = compile(text, 'rules', 'exec'), [e['run'] for e in book['examples']]
    steps = {n: {s for r in runs for s in r if s[0] == n and all(type(v) in (int, str) for v in s[1:])} for n in (a, b)}

    def after(run):
        scope = {}
        exec(code, scope)
        for s in run:
            ask(scope[s[0]], s[1:])
        return [scope[k] for k in next(iter(book['state'].values()))]
    return any(after((*r[:i], x, y)) != after((*r[:i], y, x)) for r in runs for i in range(
        bool(book['opening']), len(r)) for x in steps[a] for y in steps[b])


def suite(book, scope, together=TIED, tell=lambda state: None, stop=lambda: False):
    """The tests of one scope, what each shows, and what is open or never shown."""
    ops, name = book['ops'], scope.removeprefix('card:')
    mine = [o for o in book['open'] if name in ('ROOT', o[1]) or o[1] not in book['owners']]
    if mine:
        return dict(tests=[], open=mine, never_shown=[], endings={}, alive=[])
    units = [n for n, o in ops.items() if o['owner'] == name] if name != 'ROOT' else list(book['joins'])
    if name in book['state']:
        units = [name]
    tests, open_, never, least, told_by, endings, alive, tried = [], [], [], 0, set(), {}, [], Counter()
    for of in units:
        first = len(tests)
        op = ops.get(of) or book['joins'].get(of) or dict(ops[next(
            n for n, o in ops.items() if o['owner'] == of)], params=[], rows=[])
        text = {o: versions.module(book, o) for o in dict.fromkeys(
            [ops[op['inner']]['owner'], ops[op['outer']]['owner']] if name == 'ROOT' else [name])}
        keeps = [o for o in text if o in book['state']]
        if name == 'ROOT':
            rows = enclosure.App(book, of, '\n'.join(text.values()))
            change = [*enclosure.joints(book, of)]
            wrong = [(words, None, '\n'.join({**text, **new}.values())) for words, new in change]
        else:
            rows = enclosure.Rows(book, name, None if keeps else of)
            wrong = enclosure.rivals(book, name, rows)
            change = [(words, {name: code if hole is None else rows.source({hole: code})}) for words, hole, code in wrong]
        right = session('\n'.join(text.values()))
        if not keeps:
            right = lambda *g, all_=right: all_((of, *g))[0]
        ask_right = (lambda g: ('tuple', right(*g))) if keeps else (lambda g: right(*g))
        marks = enclosure.Marks(rows)
        worked = [e for e in book['examples'] if keeps or e['run'][-1][0] == of]
        for e in worked:
            e['given'] = e['run'] if keeps else e['run'][-1][1:]
        run_of = lambda g: tuple(g) if keeps else ((of, *g),)
        if not keeps and name == 'ROOT':                         # nothing said of an input alone: from the feature inside
            marks.names = [of]
        found = enclosure.enclose(rows, wrong, list({repr(e['given']): run_of(e['given']) for e in worked}.values()), tell=tell, stop=stop)
        pool = [run if keeps else run[0][1:] for run in found['runs']] + ([] if keeps else [*enclosure.around(rows, marks, of)])
        pool = [*{repr(g): g for g in pool}.values()]
        if name != 'ROOT':
            for n in rows.names:
                probe, clash = enclosure.Alone(rows, text[name] + versions.meeting(n, ops[n])), {}
                for env, steps in states(rows, marks, found['states']) if keeps else [({}, [(of, *g) for g in pool])]:
                    for step in steps:                           # the rows against each other
                        if step[0] == n and all(type(v) is int for v in step[1:]):
                            two = probe.step('_met_' + n, step[1:], env)[0][1]
                            clash.update({(two[0][0], r): step for r, w in two[1:]
                                          if w != two[0][1] and r not in ops[n]['yields'] and (two[0][0], r) not in clash})
                open_ += [(r, name, f"{q} and {r} both refuse {s[0]}({', '.join(map(str, s[1:]))}), and no row says which wins")
                          for (q, r), s in clash.items()]
            open_ += [('', name, f'the order of {a} and {b} matters, and no Order row says so') for a, b in combinations(
                rows.names if keeps else (), 2) if {a, b} not in map(set, book['orders'].values()) and ordered(text[name], book, a, b)]
            apart = [eval(f"lambda {', '.join(op['params'])}: " + t)
                     for part, other, t in op['rows'] if not other and part == op['rows'][0][0]]
            if any(sum(ask(r, g)[1] is True for r in apart) > 1 for g in pool):
                open_.append(('', name, of + ': two rows apply to one input'))
        for i, e in found['endings'].items():                    # the same words at two nodes: the lesser ending counts
            endings[wrong[i][0]] = min(e, endings.get(wrong[i][0], e), key=('open', 'same', 'proven', 'told').index)
        never += [wrong[i][0] for i, e in sorted(found['endings'].items()) if e == 'same']
        open_ += [(wrong[i][0].split(':')[0], name, f'{wrong[i][0]}: no run found yet that tells it')
                  for i, e in sorted(found['endings'].items()) if e == 'open']
        alive += [(wrong[i][0], text, change[i][1]) for i, e in sorted(found['endings'].items()) if e == 'open']
        tried.update(runs=found['thrown'] + len(found['runs']), kinds_of_state=len(found['states']), aimed=found['aims'])
        told = {i for i, e in found['endings'].items() if e == 'told'}
        answer = {repr(g): ask_right(g) for g in pool}
        shown = dict(zip(answer, enclosure.shown(rows, wrong, told, [*map(run_of, pool)])))
        # duties: every wrong version, every path through a feature's rules, every edge met exactly,
        # every example the rules give
        plain = None if keeps or name == 'ROOT' else compiled(text[name])[of]
        paths = {repr(g): dict(path=path(plain, g) if plain else ()) for g in pool}
        duties = {g: set(d) | shown[g] for g, d in archimedes.interactions(paths, [('path',)]).items()}
        for left, other in {tuple(re.split(' [<>=]+ ', h[1])) for h in op.get('holes', ())   # both sides equal
                             if h[0] == 'ED' and h[1].count(' ') == 2 and h[1].split(' ')[0] in op['params']}:
            for g in pool:
                if ask(eval(f"lambda {', '.join(op['params'])}: {left} == {other}"), g)[1] is True \
                        and all(type(v) is int for v in g):
                    duties[repr(g)].add(('edge', left, other))
        for e in worked:
            g = repr(e['given'])
            if (answer[g][1][-1] if keeps else answer[g]) != e['want']:
                open_.append((e['rule'], name, f"{e['rule']}, {e['field']}: the rows together do not give {e['want'][1]}"))
            duties[g].add(('case', e['rule'], g))
            if any(wrong[i][0].startswith(e['rule'] + ':') for i in shown[g]):
                told_by.add(e['rule'])                               # it tells the row from a wrong one
        rules = {w[0].split(':')[0] for w in wrong} - {''}
        against = any('do not give' in o[2] and o[0] in {e['rule'] for e in worked} for o in open_)
        given = {repr(g): g for g in sorted(pool, key=size)}
        merged = archimedes.reduce_cases(given, lambda g: frozenset(duties[g]), duties, {
            i: (lambda g, i=i: i in shown[g]) for i in range(len(wrong))})
        chosen, low = smallest({g: frozenset(duties[g]) for g in given if merged[g] == g})
        chosen, least = sorted(chosen, key=list(given).index), least + low
        # read back: with this choice, every wrong version that differs at all looks different
        archimedes.decoder([None, *sorted(told)], lambda i: tuple(i in shown[g] for g in chosen), lambda i: i is None)
        load = Counter()
        falsifiers = {g: [] for g in chosen}
        for i in range(len(wrong)):
            for g in sorted((g for g in chosen if i in shown[g]), key=lambda g: load[g])[:1]:
                falsifiers[g].append(i)
                load[g] += 1
        for g in chosen:
            tests.append(dict(of=of, calls=[given[g]], want=[answer[g]], text=text,
                              shows=len(shown[g]), wrong=[change[i] for i in falsifiers[g] or sorted(shown[g])[:1]], keeps=bool(keeps)))
        open_ += [(rule, name, f'{rule}: none of its cases tells it from a wrong version')
                  for rule in sorted(rules - told_by)]
        if against:                                              # what the rows answer here is wrong somewhere: no test on it
            said = {o[0] for o in open_}
            open_ += [(rule, name, f'{rule}: it answers together with a row that contradicts its own case') for rule in sorted(rules - said)]
            del tests[first:]
            continue
        if name != 'ROOT' and not keeps:                         # the same operation asked again
            gives = [g for g in chosen if not refused(answer[g])]
            two = [max(gives, key=lambda g: (type(answer[g][1]) is int and answer[g][1], g))]
            two += [g for g in gives if answer[g] != answer[two[0]]][:1]
            no = [g for g in chosen if refused(answer[g])][:1]
            run = [two[0], *no, *two[1:], two[0]]
            tests.append(dict(of=of, calls=[given[g] for g in run], want=[answer[g] for g in run], text=text,
                              shows=4, wrong=[(w, {name: c}) for w, c in versions.repeated(of, op)], keeps=False))
            least += 1
    met, apart = 0, []
    for of in units if name == 'ROOT' and not open_ else ():
        more, met, apart = compound(book, of, together, stop)
        for t in more:                                               # a run that is a test already only gains
            same = next((u for u in tests if u['calls'][0] in (t['calls'][0], t['calls'][0][0][1:])), None)
            same.update(acts=t['acts'], rows=t['rows'], wrong=same['wrong'] + t['wrong']) if same else tests.append(t)
    for t in tests:
        t['title'] = t['of'] + ' then '.join(map(repr, t['calls'])) if not t['keeps'] else ', then '.join(
            f"{s[0]}({', '.join(map(repr, s[1:]))})" for s in t['calls'][0])
    untold = [n for n in book['state'].get(name, ()) if sum(f'`{n} = ' in w for w in never) and not any(
        f'`{n} = ' in w for t in tests for w, _ in t['wrong'])]      # kept, but no operation ever tells it
    return dict(tests=tests, open=open_, untold=untold, met_together=met, never_together=apart, never_shown=never, at_least=least,
                endings=endings, alive=alive, tried=tried, wrong_versions=len({w for t in tests for w, _ in t['wrong']}) + len(never))


def states(rows, marks, runs):
    """(what is kept, the steps worth taking there) for one state of every kind. Each run is another one and a step."""
    seen = {}
    for run in runs:
        env, rest = (seen[repr(run[:-1])], run[-1:]) if repr(run[:-1]) in seen else (dict(rows.start), run)
        for name, *given in rest:
            env = rows.keep(rows.run(name, rows.step(name, given, env))[1])
        seen[repr(run)] = env                                        # a list or a record has no hash
        yield env, marks.steps(env)


def files(book, text):
    """{file: code} of these modules, each opened the way the product is."""
    ops, opening = book['ops'], book['opening']
    file = {o['owner']: o['module'] for o in ops.values()}
    return {file[o]: code.replace(f'def {opening}(', 'def _open(') + versions.wrapped(ops[opening]) if opening else code
            for o, code in text.items()}


def left(book, scope, found):
    """What English takes over, one row at a time: [{row, key, sentence, epoch, why, tried, survivors}]. A survivor
    comes with its modules, so that a test written for the row can be run against it."""
    rows = {}
    for rule, _, why in found['open']:
        rows.setdefault(rule, dict(row=rule, key=book['rules'].get(rule), sentence=book['sentences'].get(rule), scope=scope,
                                   epoch=book['keys'], why=[], tried=found.get('tried'), survivors=[]))['why'].append(why)
    for words, right, wrong in found.get('alive', ()):
        rows[words.split(':')[0]]['survivors'].append(dict(why=words, right=files(book, right), wrong=files(book, {**right, **wrong})))
    return [*rows.values()]


ONE_BY_ONE = """import json, sys, unittest
class Each(unittest.TestResult):
    seen = {}
    def stopTest(self, test):
        bad = {t.id() for t, _ in (*self.failures, *self.errors, *self.skipped)}
        self.seen[test.id()] = test.id() not in bad
unittest.defaultTestLoader.discover(sys.argv[1]).run(Each())
print(json.dumps(Each.seen), file=sys.__stdout__)
"""


def closes(open_file, tests, paths=()):
    """{row: the survivors that these tests still let through}, for the rows that have any. A survivor is struck off by
    one test that is green on the rows as code and red on it."""
    def green(modules):
        with tempfile.TemporaryDirectory() as folder:
            for name, code in modules.items():
                target = Path(folder)/name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(code)
            done = subprocess.run([sys.executable, '-B', '-c', ONE_BY_ONE, str(tests)], capture_output=True, text=True, cwd=folder,
                                  env={**os.environ, 'PYTHONPATH': os.pathsep.join([folder, *map(str, paths)])}, preexec_fn=enclosure._idle)
            try:
                return {t for t, good in json.loads(done.stdout.splitlines()[-1]).items() if good}
            except (IndexError, ValueError):
                return set()
    return {row['row']: still for row in json.loads(Path(open_file).read_text()) for still in [
        [s['why'] for s in row['survivors'] if not green(s['right']) - green(s['wrong'])]] if still}


def write(book, scope, found, cases, out, whole):
    """The test file, and beside it the rules as code and the wrong versions for born.py."""
    ids = {case[3]: key for key, case in cases['cases'].items()}
    ops, name = book['ops'], 'Whole' if whole else scope.removeprefix('card:').title().replace('-', '')
    stem = 'test_' + name.lower()
    owner = lambda n: ops[n]['owner']
    file = {o['owner']: o['module'] for o in ops.values()}
    module = lambda o: file[o].removesuffix('.py').removesuffix('/__init__').replace('/', '.')
    opening = book['opening']
    modules = sorted({o for t in found['tests'] for o in t['text']})
    full = lambda n: f'self.app.{n}' if opening else f'{module(owner(n))}.{n}'
    inputs = sorted(set().union(*(recorded(t['calls']) for t in found['tests'])))
    body = HEAD.format(name=name, imports=('import dataclasses\nimport enum\nimport importlib\nimport types\nimport typing\n' if inputs else 'import importlib\n') + '\n'.join(
        f'import {module(o)}' for o in modules) + '\n' + (f"from contracts import {', '.join(sorted(book['fields']))}\n" if opening else ''),
        records=(GIVES.format(names='\n'.join(f"{n} = lambda **said: record('{n}', said)" for n in inputs)) if inputs else '')
        + (RECORDS.format(fields=book['fields'], said=SAID, given=versions.answers(book)) if opening else ''))
    if any(t['keeps'] for t in found['tests']):
        body += '    def setUp(self):\n' + ''.join(f'        importlib.reload({module(o)})\n' for o in modules)
    rules = book['rules']
    came = lambda t: t.get('rows') or sorted({w.split(':')[0] for w, _ in t['wrong']} & {*rules}) or sorted(
        {o['rule'] for o in book['joins'].values()} or rules)
    body = '"""From the specification, by key@revision:\n' + ''.join(
        f'{r} {k}\n' for r, k in rules.items()) + '"""\n' + body
    entries = {}

    def line(call_, given, want, acts=()):
        refusal = f', {want[1]!r}' if want[0] == 'refuses' else ''
        if opening:
            want = written(want)
        rows = f', {" ".join(acts)!r}' if acts else ''              # named when this step goes red
        asked = f'seen({call_}, {given}{refusal})'
        return f"        self.assertEqual({f'plain({asked})' if opening else asked}, {want!r}{rows})\n"
    for number, t in enumerate(found['tests'], 1):
        test, scope_ = f'test_{number:02}', compiled('\n'.join(t['text'].values()))
        body += f"\n    def {test}(self):\n        \"\"\"{', '.join(came(t))}: {t['title']}\"\"\"\n"
        steps = zip(t['calls'][0], t['want'][0][1]) if t['keeps'] else (
            ((t['of'], *given), want) for given, want in zip(t['calls'], t['want']))
        for step, ((of, *given), want) in enumerate(steps):
            acts = t['acts'][step] if 'acts' in t else ()
            given, (outer, _, inner) = tuple(given), of.rstrip(')').partition('(')
            if of == opening:
                body += f'        self.app = {module(owner(of))}.{versions.opened(ops[of], given)}\n'
            elif not inner:
                body += line(full(outer), repr(given), want, acts)
            elif whole or refused(ask(scope_[inner], given)):     # refused inside: nothing is handed on
                body += line(f'lambda *a: {full(outer)}({full(inner)}(*a))', repr(given), want, acts)
            else:                                                # at the join: what is handed on, then what comes of it
                handed = ask(scope_[inner], given)
                body += line(full(inner), repr(given), handed, acts) + line(
                    full(outer), f'({handed[1]!r},)', want, acts)
        entries[f'{stem}.{name}.{test}'] = dict(
            kind='new', case=ids[t['title']], keys=[rules[r] for r in came(t)], right=files(book, t['text']),
            wrong=[dict(why=why, key=rules.get(why.split(':')[0]), files=files(book, {**t['text'], **change}))
                   for why, change in t['wrong']])
    out.mkdir(parents=True, exist_ok=True)
    (out/(stem + '.py')).write_text(body)
    (out/(stem + '.witness.json')).write_text(json.dumps(dict(tests=entries, epoch=dict(
        name=book['name'], keys=book['keys'], rows=rules, state=book['state'].get(book['name'], {}),
        ops={n: dict(o, takes=[v and [*map(repr, v)] for v in o['takes']]) for n, o in ops.items() if o['owner'] == book['name']})), indent=1))


def inventory(scope, tree, source):
    """Archimedes' inventory of a case tree: each retained leaf bound to its path, and the cases
    Archimedes' interactions keep. What the write needs, and nothing else from the host."""
    rows, cuts = {}, []

    def visit(node, path):
        if node.get('cut'):
            cuts.append(path)
        if 'children' in node:
            for i, child in enumerate(node['children']):
                visit(child, f'{path}/{i}')
        elif not node.get('cut'):
            identity = json.dumps([scope, source, path]).encode()
            case = hashlib.sha256(identity).hexdigest()
            rows[case] = dict(scope=scope, path=path, title=node['title'],
                              spec=json.dumps(node['spec'], sort_keys=True))

    visit(tree, 'root')
    if not rows:
        raise ValueError('no case in ' + scope)
    duties = archimedes.interactions(rows, [('scope', 'path', 'spec', 'title')])
    return dict(source=source, scope=scope, cuts=cuts,
                cases={case: next(iter(items))[1] for case, items in duties.items()})


# ---- the gate: two instant booleans, read off a test and the row it came from. Nothing is run.

def marks(test_text, keys):
    """-> {test: {born_red, born_green, admitted, why}}. born_red: an assertion reaches the feature
    under test, so it fails while nothing is built (its module is absent). born_green (a corpse): no
    assertion reaches it, so it would pass with nothing built. Admitted: born red, not green, and the
    test names at least one row key. Instant: the test's text and its keys only."""
    tree = ast.parse(test_text)
    names = {a.asname or a.name.split('.')[0] for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))
             for a in n.names}
    names -= set(sys.stdlib_module_names) | {'unittest', 'importlib'}
    out = {}
    for cls in [n for n in tree.body if isinstance(n, ast.ClassDef)]:
        for fn in [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name.startswith('test')]:
            reach = [c for c in ast.walk(fn) if isinstance(c, ast.Call)
                     and getattr(c.func, 'attr', getattr(c.func, 'id', '')).startswith(('assert', 'seen'))
                     and any(isinstance(x, ast.Name) and x.id in names for x in ast.walk(c))]
            red, green = bool(reach), not reach
            out[f'{cls.name}.{fn.name}'] = dict(
                born_red=red, born_green=green, admitted=red and not green and bool(keys),
                sha=hashlib.sha256((ast.get_source_segment(test_text, fn) or '').encode()).hexdigest(), why='reaches the feature' if red else 'reaches nothing built: a corpse')
    return out


def without(test_text, names):
    """The file without these tests: one that was turned back is not left standing beside its successor."""
    lines, out = test_text.splitlines(keepends=True), set()
    for cls in [n for n in ast.parse(test_text).body if isinstance(n, ast.ClassDef)]:
        for fn in cls.body:
            if isinstance(fn, ast.FunctionDef) and f'{cls.name}.{fn.name}' in names:
                out.update(range(fn.lineno - 1, fn.end_lineno))
    return ''.join(line for i, line in enumerate(lines) if i not in out)


def find(folder, what):
    """Both ways: a rule, key or key@revision -> its tests; a test -> the pieces it came from."""
    files = [p for p in sorted(Path(folder).rglob('*.witness.json')) if 'out' not in p.parts[-3:]]
    tests = {n: t['keys'] for p in files for n, t in json.loads(p.read_text())['tests'].items()}
    heads = re.findall(r'^(\S+) (\S+@\w{64})$', '\n'.join(
        p.with_name(p.name.replace('.witness.json', '.py')).read_text() for p in files), re.M)
    wanted = {k for r, k in heads if what in (r, k, k.split('@')[0])}
    return tests.get(what) or [n for n, keys in tests.items() if wanted & set(keys)]


def gate(folder):
    """The gate for every test file in a folder: {file.Class.test: mark}, from each file and its witness."""
    found = {}
    for py in sorted(Path(folder).glob('test_*.py')):
        witness = json.loads(py.with_name(py.stem + '.witness.json').read_text())
        for name, mark in marks(py.read_text(), []).items():
            key = f"{py.stem}.{name}"
            keys = witness['tests'].get(key, {}).get('keys', [])
            found[key] = dict(mark, admitted=mark['born_red'] and not mark['born_green'] and bool(keys))
    return found


def summary(folder, cases_file):
    """What the switch needs from a mechanical run: {error, cases, cut, rejected, kept, same}. Reads the case tree's
    cuts and the gate's marks of every test in the folder. same: the wrong versions that no kind of state tells
    apart, closed by name. Nothing is run."""
    beside = Path(cases_file).with_name('suite.json')
    same = json.loads(beside.read_text()).get('never_shown', []) if beside.exists() else []
    tree = json.loads(Path(cases_file).read_text())
    kids = tree.get('children', [])
    cut = [c['title'] for c in kids if c.get('cut')]
    marks_ = gate(folder)
    kept = sorted(k for k, m in marks_.items() if m['admitted'])
    rejected = sorted(k for k, m in marks_.items() if not m['admitted'])
    return dict(error=None, cases=sum(1 for c in kids if not c.get('cut')), cut=cut, rejected=rejected, kept=kept, same=same)


def command(frame):
    """The command line of one step, from the frame Horus hands over."""
    do, folder, script = frame['do'], Path(frame['folder']), Path(frame['script']['path'])
    at = [frame['store'], frame['scope']]
    if do == 'built':
        return [script.with_name('built.py'), 'rows', *at, frame['module'], frame['tests'], '--out', folder/'built.json',
                *['--beside'] * bool(frame.get('again'))]
    read = ['--read', *frame['read']] if frame.get('read') else []
    if do == 'cases':
        return [script, do, *at, '--out', folder, *read]
    return [script, do, *at, '--cases', frame['cases'], '--found', folder/'found.pickle', '--out', folder/'tests', *read,
            *['--whole'] * (frame['scope'] == 'ROOT')]


def perform(frame, tests=None, paths=(), active=lambda kind: None, stop=lambda: False):
    """One step of this Testgen for the bound runner, on processors nobody else wants. -> its part of the reply.

    tests    the folder the frozen tests of this scope lie in       paths    what the tests and the feature import from
    active   called while it works                                  stop     True ends a search with what it has
    A step that fails says so in `error`, and never raises: Horus gives the scope to the other Testgen."""
    folder = Path(frame['folder'])
    try:
        if frame['do'] == 'closes':
            active('tool')
            return dict(value=closes(frame['open'], frame['tests'], paths))
        if frame['do'] == 'cases' and folder.exists():
            shutil.rmtree(folder)
        folder.mkdir(parents=True, exist_ok=True)
        with (folder/'errors.txt').open('w+') as errors:
            work = subprocess.Popen([sys.executable, '-B', *map(str, command(frame))], stdout=errors, stderr=errors, cwd=folder,
                                    env={**os.environ, 'PYTHONPATH': os.pathsep.join(map(str, paths))}, preexec_fn=enclosure._idle)
            told = False
            try:
                while work.poll() is None:
                    active('tool')
                    if frame['do'] == 'cases' and not told and stop() and (folder/'enclosure.json').exists():
                        told = work.send_signal(signal.SIGTERM) or True
                    time.sleep(.05)
            finally:
                if work.poll() is None:
                    work.kill()
                    work.wait()
            if work.returncode:
                errors.seek(0)
                return dict(value=None, error=(errors.read().strip() or f'it ended with {work.returncode}')[-600:])
        if frame['do'] == 'write':
            laid = []
            for file in sorted((folder/'tests').glob('*.py')):
                Path(tests).mkdir(parents=True, exist_ok=True)
                laid.append(str(shutil.copy(file, Path(tests).resolve()/file.name)))
            return dict(value=str(folder/'tests'), files=laid)
        return dict(value=str(folder/{'cases': 'cases.json', 'built': 'built.json'}[frame['do']]))
    except Exception as error:
        return dict(value=None, error=f'{type(error).__name__}: {error}'[:600])


def main():
    if sys.argv[1:2] == ['inventory']:                 # inventory CASES.json SCOPE OUT.json
        path = Path(sys.argv[2])
        Path(sys.argv[4]).write_text(json.dumps(inventory(sys.argv[3], json.loads(path.read_text()),
                                                          hashlib.sha256(path.read_bytes()).hexdigest()), indent=1))
        return
    if sys.argv[1:2] == ['gate']:                      # gate FOLDER: the two booleans of each test
        return print(json.dumps(gate(sys.argv[2]), indent=1, sort_keys=True))
    if sys.argv[1:2] == ['closes']:                    # closes OPEN.json TESTS [PATH ...]: what English's tests let through
        return print(json.dumps(closes(sys.argv[2], sys.argv[3], sys.argv[4:]), indent=1, sort_keys=True))
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument('do', choices=('cases', 'write', 'find'))
    parser.add_argument('store'), parser.add_argument('scope')
    parser.add_argument('--out', type=Path), parser.add_argument('--read', nargs='*', default=[])
    parser.add_argument('--cases'), parser.add_argument('--whole', action='store_true'), parser.add_argument('--found', type=Path)
    parser.add_argument('--together', type=int, default=TIED)
    a = parser.parse_args()
    if a.do == 'find':
        return print('\n'.join(find(a.store, a.scope)))
    book, halt = opened(a.store, a.scope, a.read), []
    signal.signal(signal.SIGTERM, lambda *_: halt.append(1))     # ends with what it has: what is alive is open, by name

    def tell(state, verdict='running'):                          # the sieve, as it empties
        a.out.mkdir(parents=True, exist_ok=True)
        (a.out/'enclosure.part').write_text(json.dumps(dict(state, scope=a.scope, verdict=verdict)))
        (a.out/'enclosure.part').replace(a.out/'enclosure.json')
    found = pickle.loads(a.found.read_bytes()) if a.found else dict(
        suite(book, a.scope, a.together, *(tell, lambda: bool(halt)) * (a.do == 'cases')), keys=book['keys'])
    if found.pop('keys') != book['keys']:
        raise SystemExit('the suite came from another revision of the specification')
    if a.do == 'write':
        cases, old = json.loads(Path(a.cases).read_text()), (a.out/'test_whole.py').exists()
        for whole in {a.whole, a.whole or old}:                      # an earlier revision's second set is written anew too
            write(book, a.scope, found, cases, a.out, whole)
        return
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out/'found.pickle').write_bytes(pickle.dumps(dict(found, keys=book['keys'])))
    spec = lambda t: ', '.join(f"{r} {book['rules'][r]}" for r in sorted(
        {w.split(':')[0] for w, _ in t['wrong']} & {*book['rules']})) or a.scope
    tree = dict(title=a.scope, children=[dict(title=t['title'], spec=spec(t)) for t in found['tests']] + [
        dict(title=f'open: {rule} {text}', cut=True) for rule, _, text in found['open']])
    (a.out/'open.json').write_text(json.dumps(left(book, a.scope, found), indent=1))
    (a.out/'suite.json').write_text(json.dumps(dict({k: v for k, v in found.items() if k != 'alive'}, tests=[
        dict(test=t['title'], shows=t['shows'], falsifiers=[w for w, _ in t['wrong']]) for t in found['tests']],
        verdict='smallest' if found.get('at_least') == len(found['tests']) else 'best found'), indent=1))
    (a.out/'cases.json').write_text(json.dumps(tree, indent=1))
    tell(dict(alive=[rule + ': ' + why for rule, _, why in found['open']], same=found['never_shown']), 'open' if found['open'] else 'closed')


if __name__ == '__main__':
    main()
