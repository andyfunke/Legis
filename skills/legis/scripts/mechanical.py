#!/usr/bin/env python3
"""Mechanical Testgen: a specification in, the smallest set of falsifiable tests out. No model.

usage: mechanical.py cases STORE SCOPE [--read FILE ...] --out DIR     DIR/cases.json: the case tree Horus takes
       mechanical.py write STORE SCOPE [--read FILE ...] --cases FILE --out DIR [--whole]
                                                      the tests, a witness beside them
       mechanical.py find DIR WHAT                       the tests a rule or key gave, or the keys a test came from
STORE is what slices.py admitted. One firing opens the pieces of its own epoch by key@revision, no
others. SCOPE is card:NAME or ROOT. ROOT opens the joins, and takes each feature as --read: the
witness files of the frozen suites, refused when they came from other revisions than the store has.
FILE is the frame's archimedes record. --whole writes the second set that ROOT needs.

declarants.py reads the rules, versions.py makes every wrong version, andyfunke/archimedes chooses:
reduce_cases merges inputs that no wrong version tells apart, minimum_suite picks the fewest that
show every one, decoder reads the choice back. born.py then runs each test against the rules as
code and against the wrong versions this file wrote into the witness. An open sentence is a cut.
"""
import argparse
import ast
import hashlib
import json
import multiprocessing
import random
import re
import sys
from collections import Counter
from itertools import combinations, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import declarants
import slices
import versions
sys.path.append(str(HERE.parents[1]/'horus/scripts'))
import archimedes

SEARCH = 22          # minimum_suite is exponential: a larger remainder is chosen greedily
TIED = 3             # rows judged together in one run, unless --together says otherwise
WALKS = 1000         # longer runs tried for them
RUNS = 7000          # sessions every wrong version is tried on; the others are kept for one that none of these shows
WIDER = 20000        # inputs tried for a wrong version that the first inputs do not show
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


RECORDS = '''FIELDS = {fields}


def plain(answer):
    name, value = answer                    # written out, so that 1 is not taken for True
    return (name, tuple(f'{{f}}={{getattr(value, f, None)!r}}' for f in FIELDS[name])) if name in FIELDS else answer


class Given:
    """What the earlier features answer, from the rows."""
{given}

'''


def compiled(text):
    scope = {}
    exec(text, scope)
    return scope


REFUSES, FIELDS = {'refuses'}, {}        # answers that refuse; the fields the rows state of each record


def refused(answer):
    return answer[0] in REFUSES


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


def sessions(run, text, ops, holes, joined=None, declared=()):
    """Every step from every state a short session reaches, then one more step that shows what was kept."""
    code, opening = compile(text, 'rules', 'exec'), next((n for n in ops if 'opens' in ops[n]), None)
    near = numbers(dict(holes=[h for h in holes if not opening or not re.search('[%*/]', h[1])]))
    kept = re.findall(r'(?m)^(\w+) = ', text) if opening else [
        line.split(' = ')[0] for line in text.split('def ')[0].splitlines() if ' = ' in line]
    starts = [((opening, v),) for v in (1, 0, max(numbers(dict(holes=holes))))] if opening else [()]

    def after(steps):
        scope = {}
        exec(code, scope)
        answers = [ask(call(scope, n), a) for n, *a in steps]
        return tuple(scope[k] for k in kept), answers and answers[-1]
    names = [n for n in [*ops, *(joined or ())] if n != opening]
    fixed = {n: ops[n]['takes'] if n in ops else [None] for n in names}      # what only an earlier feature reads
    long = {n for n in names if n in ops and any(h == 'RP' for h, *_ in holes) and any('for _ in' in line for line in ops[n]['lines'])}
    args = lambda n, values: [(n, *v) for v in product(*(f or [v for v in values if n not in long or v <= 100] for f in fixed[n]))]
    found, seen, edge = {}, {after(starts[0])[0]}, starts
    plain = [s for n in ops if n != opening and fixed[n] for s in args(n, near)]
    good, chain = {n: next((s for s in args(n, near) for start in [starts[0], *((*starts[0], p) for p in plain)]
                            if not refused(after((*start, s))[1])), None) if fixed[n] else (n,) for n in names}, starts[0]
    for s in filter(None, good.values()):                            # an operation that needs more than one before it
        chain = (*chain, s)
    good.update({n: next((s for s in args(n, near) if not refused(after((*chain, s))[1])), None) for n in names if not good[n]})
    follow = [s for s in good.values() if s]
    least = {0} | {v for s in follow for v in s[1:] if type(v) is int}
    aims = {n - v for n in near for v in least}                      # one good step away from an edge
    for depth in range(4):
        grown, told = [], set()
        for steps in edge:
            state = after(steps)[0]
            amounts = sorted({*near, *(a - v for a in aims for v in state if type(v) is int)})
            for step in [s for n in names if fixed[n] for s in [*args(n, amounts), *(
                    (*good[n][:i + 1], bad, *good[n][i + 2:]) for i, f in enumerate(fixed[n]) if not f and good[n] and depth < 2 and n in ops
                    for bad in versions.bad(good[n][i + 1]))]] + [(n,) for n in names if not fixed[n]]:
                now, answer = after((*steps, step))
                found[repr((*steps, step))] = (*steps, step)
                if now not in seen:
                    seen.add(now)
                    grown.append((*steps, step))
                # what this step kept shows only in the next one: once per state and kind of answer
                side = step[1:] and (type(step[-1]) is int and step[-1] > max(least), type(step[-1]) is int)
                kind = state, step[0], answer if refused(answer) else now[1:], side
                for last in follow if kind not in told and depth < 3 else ():
                    found[repr((*steps, step, last))] = (*steps, step, last)
                told.add(kind)
        near_edge = lambda steps: not any(type(v) is int and v in aims and v > max(least) for v in after(steps)[0])
        most = lambda steps: [-v for v in after(steps)[0] if type(v) is int]
        moved = {tuple(v != w for v, w in zip(after(g)[0], after(starts[0])[0])): g for g in sorted(grown, key=size)[::-1]}
        edge = list(dict.fromkeys([*moved.values()] + sorted(grown, key=lambda g: (near_edge(g), size(g)))[:4] + sorted(
            grown, key=most)[:2] + sorted(grown, key=size)[:4]))
    for name in names if opening else ops:                           # each operation once more, later on
        done = {g: after(g)[1] for g in found.values() if g and g[-1][0] == name and all(
            type(v) is int or v in (f or ()) for s in g[len(starts[0]):] for v, f in zip(s[1:], fixed[s[0]]))}
        once = min((g for g in done if not refused(done[g])), key=len, default=())
        other = min((g for g in done if once and g[-1] == once[-1] and done[g] != done[once]), key=len, default=())
        found.update({repr(g): g for g in (once + once[len(starts[0]):], once + other[len(starts[0]):])})
    for g in [g + (step,) for g in declared for step in follow]:     # each declared case, then what it kept
        found[repr(g)] = g
    for n in long:                                                   # the limit of a long repetition, once
        most = [(*chain, (n, v)) for v in near if v > 100 and not refused(after((*chain, (n, v)))[1])][-1:]
        found.update({repr(g): g for g in [*most, *((*chain, (n, v)) for v in near if v > 100 and most and v > most[0][-1][1])]})
    return [g for g in found.values() if g]


def wander(book, ops, right):
    """Longer runs of any steps; an input is small, near an edge, or of a kind that no rule takes."""
    draw, near = random.Random(0), numbers(next(iter(ops.values())))
    small = [n for n in near if n <= 100]
    some = lambda: draw.choice([draw.randint(0, 5), draw.randint(0, 5), draw.randint(0, max(small)), draw.choice(small), draw.choice([max(near), *versions.bad(1)])])
    for walk in range(4 * WALKS):
        steps = [(book['opening'], walk)] * bool(book['opening'])
        for name in draw.choices([*ops], k=5 + walk % 12):
            step = (name, *(draw.choice(f) if f else some() for f in ops[name]['takes']))
            if not refused(right(*steps, step)[-1]) or draw.random() < .2:       # mostly steps that do something
                steps.append(step)
        yield tuple(steps)


def side_by_side(work, items):
    """work(item) for every item, on every processor. The answers do not depend on how many there are."""
    global _work
    _work = lambda i: work(items[i])
    with multiprocessing.get_context('fork').Pool() as pool:
        return pool.map(_one, range(len(items)), chunksize=1)


def _one(i):
    return _work(i)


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


def numbers(op):
    found = {int(w) for h in op['holes'] for w in h[1].replace('(', ' ').replace(')', ' ')
             .replace(',', ' ').split() if w.isdigit()}
    return sorted({n + d for n in found | {0} for d in (-1, 0, 1)} | {n // 2 for n in found})


def lawful(op):
    return lambda g: eval(' and '.join(op['given']) or 'True', dict(zip(op['params'], g)))


def inputs(op, call, more=()):
    """Every number the rules name, one step round it, half of it, and one bad input at a time."""
    near, count = numbers(op), len(op['params'])
    if count == 1:
        pool = [(n,) for n in range(-1, 4 * max(near) + 1)]
    elif count == 2:        # the second input is also placed at every such distance from the first
        steps = {s + t for s in {*near, *more} for t in (-max(near), 0, max(near))}
        pool = [*product(near, near), *((a, a + s) for a in near for s in sorted(steps))]
    else:
        few = sorted({*near, *range(count + 1)}, key=abs)[:max(3, int(20000 ** (1 / count)))]
        pool = list(product(few, repeat=count))
    if any(h[0] == 'RE' for h in op['holes']):
        good = min((g for g in pool if not refused(ask(call, g))), key=size)
        pool += [good[:i] + (bad,) + good[i + 1:] for i in range(count) for bad in versions.bad(good[i])]
    else:                                       # nothing is said about other inputs: none is tried
        pool = list(filter(lawful(op), pool))
    return list({repr(g): g for g in pool}.values())


def smallest(duties):
    """case -> duties, preferred cases first. The fewest cases that meet every duty, and how few there could be at least.
    Every shrinking step keeps the optimum, so an exact search of what is left proves the number."""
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
        if len(group) <= SEARCH:
            found = archimedes.minimum_suite(part, {c: duties[c] & part for c in group})
            least += len(found)
        else:
            found, rest, apart = [], set(part), set(part)
            while rest:
                found.append(max(group, key=lambda c: len(duties[c] & rest)))
                rest -= duties[found[-1]]
            while apart:                                         # duties no one case meets two of
                duty = min(apart, key=lambda d: (sum(d in duties[c] for c in group), repr(d)))
                apart = apart.difference(*(duties[c] for c in group if duty in duties[c]))
                least += 1
        taken += found
        need -= part
    return taken, least


def opened(store, scope, settled=()):
    """One epoch's own pieces and nothing else, read. ROOT adds what the features' firings settled."""
    st = slices.Store(store)
    name = scope.removeprefix('card:')
    epochs = {e['name']: e for e in (json.loads(Path(f).read_text())['epoch'] for f in settled)}
    for e in epochs.values():
        if e['keys'] != [p['key'] for p in slices.packet(st, e['name'])[1]]:
            raise SystemExit(f"{e['name']}: its suite came from another revision of the specification")
    _, pieces = slices.packet(st, name)
    keys, text = [p['key'] for p in pieces], slices.joined(pieces)
    book = declarants.read(text, name, epochs)
    for e in epochs.values():
        book['ops'].update(e['ops'])
        book['state'].update({e['name']: e['state']} if e['state'] else {})
    get = lambda key: json.loads(st.get(key))['text']
    FIELDS.update(book['fields']), REFUSES.update(book['refuse'])
    return dict(book, name=name, keys=keys, rules={k: v for e in epochs.values() for k, v in e['rows'].items()} | {
        cells[0]: key for key in keys for cells in [slices.cells(get(key))] if get(key).lstrip().startswith('|') and cells[0].endswith('-' + name)})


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


def compound(book, of, most):
    """Runs through the whole app that show each wrong version in the company of up to most - 1 other rows, each
    step's answer checked: a mistake that needs those rows to have acted before it can't hide."""
    op, on, ops, keeps = book['joins'][of], touches(book), book['ops'], bool(book['state'])
    owners = list(dict.fromkeys(o['owner'] for o in ops.values()))
    text, module = {o: versions.module(book, o) for o in owners}, lambda fault=None: '\n'.join(
        versions.watched(book, o, fault) for o in owners)
    kept, right = [k for s in book['state'].values() for k in s], session('\n'.join(text.values()))
    parts, near = {n: [n] for n in ops} | {of: [op['inner'], op['outer']]}, {n: numbers(ops[n]) for n in ops}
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
    single = [] if keeps else [(of, *g) for g in inputs(ops[op['inner']], call(compiled('\n'.join(text.values())), op['inner']), near[op['outer']])
                               if all(type(v) is int for v in g)]
    for walk in range(WALKS) if keeps else single:                   # joined steps too are refused at times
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


def suite(book, scope, together=TIED):
    """The tests of one scope, what each shows, and what is open or never shown."""
    ops, name = book['ops'], scope.removeprefix('card:')
    mine = [o for o in book['open'] if name in ('ROOT', o[1]) or o[1] not in book['owners']]
    if mine:
        return dict(tests=[], open=mine)
    units = [n for n, o in ops.items() if o['owner'] == name] if name != 'ROOT' else list(book['joins'])
    if name in book['state']:
        units = [name]
    tests, open_, never, least, told_by = [], [], [], 0, set()
    for of in units:
        op = ops.get(of) or book['joins'].get(of) or dict(ops[next(
            n for n, o in ops.items() if o['owner'] == of)], params=[], rows=[])
        text = {o: versions.module(book, o) for o in dict.fromkeys(
            [ops[op['inner']]['owner'], ops[op['outer']]['owner']] if name == 'ROOT' else [name])}
        keeps = [o for o in text if o in book['state']]
        if keeps:
            build = lambda change={}: session('\n'.join({**text, **change}.values()))
        elif name == 'ROOT':
            build = lambda change={}: call(compiled('\n'.join({**text, **change}.values())), of)
        else:
            build = lambda change={}: compiled({**text, **change}[name])[of]
        right = build()
        if name == 'ROOT':
            first = compiled(text[ops[op['inner']]['owner']])[op['inner']]
            wrong = [(f"{op['rule']}: {words}", build(change), change) for words, n, how in versions.handoff(
                op['inner'], op['outer'], ops) for change in [{ops[n]['owner']: versions.module(
                    book, ops[n]['owner'], swap={n: how})}]]
        if keeps:
            others = {n: o for n, o in ops.items() if o['owner'] == keeps[0] and 'opens' not in o}
            pool = sessions(right, '\n'.join(text.values()), {n: o for n, o in ops.items() if o['owner'] == keeps[0]}, [
                h for o in (others[next(iter(others))], *([ops[op['inner']]] if name == 'ROOT' else ()))
                for h in o['holes']], name == 'ROOT' and [of], [e['run'] for e in book['examples']])
            every = -(-len(pool) // RUNS)
            pool, rest = pool[::every], [g for i, g in enumerate(pool) if i % every]
            if name == 'ROOT':                                       # steps outside the join only set it up
                pool = [g for g in pool if any(s[0] == of for s in g) and all(
                    s[0] != of or not refused(ask(first, s[1:])) for s in g)]
        elif name == 'ROOT':
            pool = [g for g in inputs(ops[op['inner']], first, numbers(ops[op['outer']]))
                    if not refused(ask(first, g))]
        else:
            pool = inputs(op, right)
        worked = [e for e in book['examples'] if keeps or e['run'][-1][0] == of]
        for e in worked:
            e['given'] = e['run'] if keeps else e['run'][-1][1:]
            pool += [e['given']] * (repr(e['given']) not in set(map(repr, pool)))
        if name != 'ROOT':
            given = {a[1] for a in (ask(right, g) for g in pool) if a[0] == 'int'}
            top = max(given, default=0)
            wrong = [(words, build({name: code}), {name: code}) for i, words, new in versions.changes(
                op, (top + 1) // 2, max(given - {top}, default=0), book['state'].get(name, ()))
                for code in [versions.module(book, name, {i: new})]]
            wrong += [(': ' + words, build({name: code}), {name: code}) for n in (others if keeps else ())
                      for words, code in [versions.remembers(n, text[name])]]
            wrong += [(f'{rule}: ' + words, build({name: code}), {name: code}) for rule, pair in book['orders'].items() if keeps
                      for a, b in (pair, pair[::-1]) for words, code in [versions.unseen(a, b, text[name], book['state'][name])]]
            for n in others if keeps else [of]:
                met = lambda g: ask(probe, (*g[:-1], ('_met_' + n, *g[-1][1:])) if keeps else g)[1]
                probe = session(text[name] + versions.meeting(n, ops[n])) if keeps else compiled(
                    text[name] + versions.meeting(n, ops[n]))['_met_' + n]
                clash = {}
                for g in pool:                                       # the rows against each other, before any test
                    if (not keeps or g[-1][0] == n) and all(type(v) is int for v in (g[-1][1:] if keeps else g)):
                        two = met(g)[-1][1] if keeps else met(g)
                        clash.update({(two[0][0], r): (g[-1] if keeps else (n, *g)) for r, w in two[1:]
                                      if w != two[0][1] and r not in ops[n]['yields'] and (two[0][0], r) not in clash})
                open_ += [(r, name, f"{q} and {r} both refuse {s[0]}({', '.join(map(str, s[1:]))}), and no row says which wins")
                          for (q, r), s in clash.items()]
                for r in ops[n]['yields']:
                    lines = sorted(ops[n]['lines'], key=lambda line: line not in [i for q, i, _ in versions.refusals(ops[n]) if q == r])
                    code = versions.module(book, name, swap={n: dict(lines=lines)})
                    wrong.append((f'{r}: is asked first', build({name: code}), {name: code}))
            if book['opening']:                                      # one that can't even open shows nothing about a row
                wrong = [w for w in wrong if not refused(w[1]((book['opening'], 1))[0])]
            open_ += [('', name, f'the order of {a} and {b} matters, and no Order row says so') for a, b in combinations(
                others if keeps else (), 2) if {a, b} not in map(set, book['orders'].values()) and ordered(text[name], book, a, b)]
            apart = [eval(f"lambda {', '.join(op['params'])}: " + t)
                     for part, other, t in op['rows'] if not other and part == op['rows'][0][0]]
            if any(sum(ask(r, g)[1] is True for r in apart) > 1 for g in pool):
                open_.append(('', name, of + ': two rows apply to one input'))
        known = {}
        differs = lambda call, g: repr(ask(call, g)) != (known.get(repr(g)) or known.setdefault(repr(g), repr(ask(right, g))))
        lost, walks, spread = [], [], random.Random(0)                      # shown by none of these: look wider

        def tell(made):
            """The runs that show one wrong version, or the first longer run of any steps that does."""
            nonlocal walks
            some = {i for i, g in enumerate(pool) if differs(made, g)}
            walks = walks or ([] if some else [*rest, *wander(book, others, right)])
            return some, None if some else next((w for w in walks if differs(made, w)), None)
        told = side_by_side(tell, [w[1] for w in wrong]) if keeps else []
        lost, first_runs = [w[0] for w, (some, hit) in zip(wrong, told) if not some and not hit], len(pool)
        pool += {repr(hit): hit for _, hit in told if hit}.values()
        for words, made, _ in () if keeps else (w for w in wrong if not any(differs(w[1], g) for g in pool)):
            sides = [[g[i] for g in pool if type(g[i]) is int] for i in range(len(op['params']))]
            tries = (tuple(spread.randint(min(s), max(s)) for s in sides) for _ in range(WIDER))
            allowed = lawful(op) if name != 'ROOT' else lambda g: not refused(ask(first, g))
            hit = next((g for g in tries if differs(made, g) and allowed(g)), None)
            lost.append(words) if hit is None else pool.append(hit)
        never += lost
        answer = {repr(g): ask(right, g) for g in pool}
        shown = {repr(g): set() for g in pool}
        for i, (words, made, _) in enumerate(wrong):
            for g in (g for at, g in enumerate(pool) if (at in told[i][0] if keeps and at < first_runs else differs(made, g))):
                shown[repr(g)].add(i)
        # duties: every wrong version, every path through a feature's rules, every edge met exactly,
        # every example the rules give
        paths = {repr(g): dict(path=path(right, g) if name != 'ROOT' and not keeps else ()) for g in pool}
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
        given = {repr(g): g for g in sorted(pool, key=size)}
        merged = archimedes.reduce_cases(given, lambda g: frozenset(duties[g]), duties, {
            i: (lambda g, i=i: i in shown[g]) for i in range(len(wrong))})
        chosen, low = smallest({g: frozenset(duties[g]) for g in given if merged[g] == g})
        chosen, least = sorted(chosen, key=list(given).index), least + low
        # read back: with this choice, every wrong version that differs at all looks different
        archimedes.decoder([None, *(i for i in range(len(wrong)) if wrong[i][0] not in lost)],
                           lambda i: tuple(i in shown[g] for g in chosen), lambda i: i is None)
        load = Counter()
        falsifiers = {g: [] for g in chosen}
        for i in range(len(wrong)):
            for g in sorted((g for g in chosen if i in shown[g]), key=lambda g: load[g])[:1]:
                falsifiers[g].append(i)
                load[g] += 1
        for g in chosen:
            tests.append(dict(of=of, calls=[given[g]], want=[answer[g]], text=text,
                              shows=len(shown[g]), wrong=[(wrong[i][0], wrong[i][2]) for i in
                                                          falsifiers[g] or sorted(shown[g])[:1]], keeps=bool(keeps)))
        open_ += [(rule, name, f'{rule}: none of its cases tells it from a wrong version')
                  for rule in sorted(rules - told_by)]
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
        more, met, apart = compound(book, of, together)
        for t in more:                                               # a run that is a test already only gains
            same = next((u for u in tests if u['calls'][0] in (t['calls'][0], t['calls'][0][0][1:])), None)
            same.update(acts=t['acts'], rows=t['rows'], wrong=same['wrong'] + t['wrong']) if same else tests.append(t)
    for t in tests:
        t['title'] = t['of'] + ' then '.join(map(repr, t['calls'])) if not t['keeps'] else ', then '.join(
            f"{s[0]}({', '.join(map(repr, s[1:]))})" for s in t['calls'][0])
    untold = [n for n in book['state'].get(name, ()) if sum(f'`{n} = ' in w for w in never) and not any(
        f'`{n} = ' in w for t in tests for w, _ in t['wrong'])]      # kept, but no operation ever tells it
    return dict(tests=tests, open=open_, untold=untold, met_together=met, never_together=apart, never_shown=never, at_least=least, wrong_versions=len(
        {w for t in tests for w, _ in t['wrong']}) + len(never))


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
    code_of = lambda o, code: code.replace(f'def {opening}(', 'def _open(') + versions.wrapped(ops[opening]) if opening else code
    body = HEAD.format(name=name, imports='import importlib\n' + '\n'.join(
        f'import {module(o)}' for o in modules) + '\n' + (f"from contracts import {', '.join(sorted(book['fields']))}\n" if opening else ''),
        records=RECORDS.format(fields=book['fields'], given=versions.answers(book)) if opening else '')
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
        want = (want[0], tuple(f'{f}={v!r}' for f, v in want[1])) if want[0] in FIELDS else want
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
            kind='new', case=ids[t['title']], keys=[rules[r] for r in came(t)], right={file[o]: code_of(o, code) for o, code in t['text'].items()},
            wrong=[dict(why=why, key=rules.get(why.split(':')[0]), files={file[o]: code_of(o, code) for o, code in {**t['text'], **change}.items()})
                   for why, change in t['wrong']])
    out.mkdir(parents=True, exist_ok=True)
    (out/(stem + '.py')).write_text(body)
    (out/(stem + '.witness.json')).write_text(json.dumps(dict(tests=entries, epoch=dict(
        name=book['name'], keys=book['keys'], rows=rules, state=book['state'].get(book['name'], {}),
        ops={n: o for n, o in ops.items() if o['owner'] == book['name']})), indent=1))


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
                why='reaches the feature' if red else 'reaches nothing built: a corpse')
    return out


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
    """What the switch needs from a mechanical run: {error, cases, cut, rejected, kept}. Reads the case
    tree's cuts and the gate's marks of every test in the folder. Nothing is run."""
    tree = json.loads(Path(cases_file).read_text())
    kids = tree.get('children', [])
    cut = [c['title'] for c in kids if c.get('cut')]
    marks_ = gate(folder)
    kept = sorted(k for k, m in marks_.items() if m['admitted'])
    rejected = sorted(k for k, m in marks_.items() if not m['admitted'])
    return dict(error=None, cases=sum(1 for c in kids if not c.get('cut')), cut=cut, rejected=rejected, kept=kept)


def main():
    if sys.argv[1:2] == ['inventory']:                 # inventory CASES.json SCOPE OUT.json
        path = Path(sys.argv[2])
        Path(sys.argv[4]).write_text(json.dumps(inventory(sys.argv[3], json.loads(path.read_text()),
                                                          hashlib.sha256(path.read_bytes()).hexdigest()), indent=1))
        return
    if sys.argv[1:2] == ['gate']:                      # gate FOLDER: the two booleans of each test
        return print(json.dumps(gate(sys.argv[2]), indent=1, sort_keys=True))
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument('do', choices=('cases', 'write', 'find'))
    parser.add_argument('store'), parser.add_argument('scope')
    parser.add_argument('--out', type=Path), parser.add_argument('--read', nargs='*', default=[])
    parser.add_argument('--cases'), parser.add_argument('--whole', action='store_true')
    parser.add_argument('--together', type=int, default=TIED)
    a = parser.parse_args()
    if a.do == 'find':
        return print('\n'.join(find(a.store, a.scope)))
    book = opened(a.store, a.scope, a.read)
    found = suite(book, a.scope, a.together)
    if a.do == 'write':
        cases, old = json.loads(Path(a.cases).read_text()), (a.out/'test_whole.py').exists()
        for whole in {a.whole, a.whole or old}:                      # an earlier revision's second set is written anew too
            write(book, a.scope, found, cases, a.out, whole)
        return
    a.out.mkdir(parents=True, exist_ok=True)
    spec = lambda t: ', '.join(f"{r} {book['rules'][r]}" for r in sorted(
        {w.split(':')[0] for w, _ in t['wrong']} & {*book['rules']})) or a.scope
    tree = dict(title=a.scope, children=[dict(title=t['title'], spec=spec(t)) for t in found['tests']] + [
        dict(title=f'open: {rule} {text}', cut=True) for rule, _, text in found['open']])
    (a.out/'cases.json').write_text(json.dumps(tree, indent=1))
    (a.out/'suite.json').write_text(json.dumps(dict(found, tests=[
        dict(test=t['title'], shows=t['shows'], falsifiers=[w for w, _ in t['wrong']]) for t in found['tests']],
        verdict='smallest' if found.get('at_least') == len(found['tests']) else 'best found'), indent=1))


if __name__ == '__main__':
    main()
