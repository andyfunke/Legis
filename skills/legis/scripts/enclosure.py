"""The live enclosure: every wrong version of a feature's rows sits in one sieve while the suite is built. No model.

All wrong versions are alive from the start and ride on one run of the rows. One of them leaves that run only at its
own node (its hole), and only when the hole gives another value there. Those that leave with the same value travel as
one branch. One whose state is right again rejoins. The first answer that differs strikes it off. So nothing decides
to split, and nothing is done twice.

Tests come from three places, in this order:
  the rows' own cases;
  blind trees: each tree throws its own runs, all of them into the one sieve, as long as a tree halves what is left;
  aimed tests: each survivor gets a search of its own, right and wrong side by side, over every kind of state.
Trees and aims run on idle processors, ahead of need. What turns out not to be needed is thrown away, so the suite
is the same on any number of processors. No count, time or size is fixed: each follows from the rows.

Every wrong version ends as `told` (a test tells it apart), `proven` (every input there is was run and gives the same),
`same` (the same in every kind of state, listed by name because that is not a proof) or `open`.
The enclosure is closed when none is open.
"""
import ast
import bisect
import heapq
import itertools
import multiprocessing
import os
import random
import re
import signal
from collections import deque

import versions

BREAK = ('stops', None)


def numbers(op):
    """Every whole number the holes name, the ones beside it, and half of it."""
    found = {int(w) for h in op['holes'] for w in re.findall(r'\b\d+\b', h[1])}
    return sorted({n + d for n in found | {0} for d in (-1, 0, 1)} | {n // 2 for n in found})


def same(a, b):
    return a is b or type(a) is type(b) and (a.__dict__ == b.__dict__ if hasattr(a, '__dict__') else a == b)


def key(value):
    return repr((type(value).__name__, sorted(value.__dict__.items())) if hasattr(value, '__dict__') else value)


class Rows:
    """A feature's rows as code that can be left and taken up at any node."""

    def __init__(self, book, name, only=None):
        self.ops, self.refuse = {n: o for n, o in book['ops'].items() if o['owner'] == name and only in (None, n)}, {'refuses', *book['refuse']}
        self.fields, self.opening, self.kept = book['fields'], book['opening'], [*book['state'].get(name, {})]
        self.compiled, self.work, scope = {}, 0, {}
        self.source = lambda holes=None: versions.module(book, name, holes)
        exec(self.source(), scope)
        self.scope = {k: v for k, v in scope.items() if k not in self.ops and k not in self.kept}
        self.start, self.first = {k: scope[k] for k in self.kept}, {}
        if not self.opening:                                    # a kept thing's first value is a node too
            self.first = {int(code[1:-1]): k for k, code in book['state'].get(name, {}).items()}
        self.names = [n for n in self.ops if n != self.opening]
        self.holes = {n: [h[1] for h in o['holes']] for n, o in self.ops.items()}
        self.blocks = {n: self.block([(len(line) - len(line.lstrip()), line.strip()) for line in o['lines']])
                       for n, o in self.ops.items()}

    def block(self, lines):
        """Lines as nested nodes: ('if', arms), ('for', hole, body), ('do', statement, its holes)."""
        made, i = [], 0
        while i < len(lines):
            depth, text = lines[i]
            end = next((j for j in range(i + 1, len(lines)) if lines[j][0] <= depth), len(lines))
            head = re.match(r'(if|elif|for _ in range\(|else)\s*(?:{(\d+)}\)?)?: ?(.*)', text)
            if not head:
                name = re.fullmatch(r'(\w+) = {(\d+)}', text)
                made.append(('do', text, [int(h) for h in re.findall(r'{(\d+)}', text)], name and name[1]))
                i += 1
                continue
            body = self.block([(depth + 1, head[3])] * bool(head[3]) + lines[i + 1:end])
            hole = head[2] and int(head[2])
            if head[1].startswith('for'):
                made.append(('for', hole, body))
            elif head[1] == 'if':
                made.append(('if', [(hole, body)]))
            else:
                made[-1][1].append((hole, body))
            i = end
        return made

    def code(self, text, mode):
        made = self.compiled.get((text, mode))
        if not made:
            made = self.compiled[text, mode] = compile(text, 'rows', mode)
        return made

    def answer(self, value):
        name = type(value).__name__
        return (name, tuple((f, getattr(value, f, None)) for f in self.fields[name])) if name in self.fields else (name, value)

    def value(self, text, env):
        """What a hole gives here: (True, value) or (False, the refusal it raises)."""
        self.work += 1
        try:
            return True, eval(self.code(text, 'eval'), self.scope, env)
        except Exception as error:
            return False, ('refuses', type(error).__name__)

    def outcome(self, item, holes, env):
        """What a statement does here: (the answer that ends the operation or None, {name: new value})."""
        _, text, inside, name = item
        if name:
            good, got = self.value(holes[inside[0]], env)
            return (None, {name: got}) if good else (got, {})
        text = text.format(*holes) if inside else text
        if text == 'break':
            return BREAK, {}
        if text.startswith('return '):
            good, got = self.value(text[7:], env)
            return (self.answer(got) if good else got), {}
        now, ends = dict(env), None
        head, _, last = text.rpartition('; ')                   # `count = 0; return Refusal(...)`
        self.work += 1
        try:
            exec(self.code(head if last.startswith('return ') else text, 'exec'), self.scope, now)
        except Exception as error:
            ends = 'refuses', type(error).__name__
        if not ends and last.startswith('return ') and head:
            good, got = self.value(last[7:], now)
            ends = self.answer(got) if good else got
        return ends, {k: v for k, v in now.items() if k not in env or v is not env[k]}

    def run(self, op, env, over=None, watch=None, at=None):
        """The operation, from the start or from `at`: (answer, what is then kept). over: {hole: other code}."""
        if not watch and not at:                                # nothing to watch for: as ordinary code
            return self.whole(op, env, over)
        holes = self.holes[op]
        if over:
            holes = [*holes]
            for i, code in over.items():
                holes[i] = code
        stack = at or [[self.blocks[op], 0, 0, None]]           # block, node, arm of an if, turns left of a loop
        while stack:
            block, node, arm, turns = frame = stack[-1]
            if node == len(block):
                if turns:
                    frame[1], frame[3] = 0, turns - 1
                else:
                    stack.pop()
                continue
            item = block[node]
            if item[0] == 'do':
                got, asked = self.outcome(item, holes, env), item[2]
            else:
                hole = item[1] if item[0] == 'for' else item[1][arm][0]
                got, asked = self.value(holes[hole], env) if hole is not None else (True, True), [hole]
            if watch:
                watch(stack, item, asked, got, env)
            ended = self.move(stack, item, got, env)
            if ended:
                return ended, env
        return ('NoneType', None), env

    def whole(self, op, env, over):
        key = op, *(over or {}).items()
        scope = self.compiled.get(key)
        if not scope:
            scope = self.compiled[key] = dict(self.scope)
            exec(versions.source(op, self.ops[op], over, before=f"global {', '.join(self.kept)}" * bool(self.kept)), scope)
        scope.update({k: env[k] for k in self.kept})
        try:
            answer = self.answer(scope[op](*(env[p] for p in self.ops[op]['params'])))
        except Exception as error:
            answer = 'refuses', type(error).__name__
        return answer, {k: scope[k] for k in self.kept}

    def move(self, stack, item, got, env):
        """Take what a node gave and go on to the next node. The answer when the operation ends here."""
        frame = stack[-1]
        if item[0] == 'do':
            ended, changed = got
            env.update(changed)
            if ended is BREAK:
                while stack.pop()[3] is None:
                    pass
                return None
            frame[1] += 1
            return ended
        good, value = got
        if not good:
            return value
        if item[0] == 'for':
            if type(value) is not int and type(value) is not bool:
                return 'refuses', 'TypeError'
            frame[1] += 1
            if value > 0:
                stack.append([item[2], 0, 0, value - 1])
        elif value:
            body = item[1][frame[2]][1]
            frame[1], frame[2] = frame[1] + 1, 0
            stack.append([body, 0, 0, None])
        elif frame[2] + 1 < len(item[1]):
            frame[2] += 1
        else:
            frame[1], frame[2] = frame[1] + 1, 0
        return None

    def other(self, item, hole, code, got, holes, env):
        """What a wrong version's hole does at this node, or None when it does the same."""
        if item[0] == 'do':
            mine = self.outcome(item, [code if i == hole else h for i, h in enumerate(holes)], env)
            if mine[0] == got[0] and repr(mine[0]) == repr(got[0]) and mine[1].keys() == got[1].keys() and all(
                    same(v, got[1][k]) for k, v in mine[1].items()):
                return None
            return mine, ('do', repr(mine[0]), [(k, key(v)) for k, v in sorted(mine[1].items())])
        mine = self.value(code, env)
        if item[0] == 'if':
            mine = (True, bool(mine[1])) if mine[0] else mine
            got = (True, bool(got[1])) if got[0] else got
        return None if mine[0] == got[0] and same(mine[1], got[1]) else (mine, (item[0], repr(mine)))

    def step(self, name, given, kept):
        return {**kept, **dict(zip(self.ops[name]['params'], given))}

    def keep(self, env):
        return {k: env[k] for k in self.kept}


class Sieve:
    """The wrong versions still alive, and the one run they all ride on.

    wrong: [(words, hole, other code)] for a change at one node, [(words, None, module)] for one that changes more,
    which runs alone."""

    def __init__(self, rows, wrong):
        self.rows, self.wrong, self.alive = rows, wrong, set(range(len(wrong)))
        self.at, self.apart, self.branches = {}, {}, 0
        for i, (_, hole, code) in enumerate(wrong):
            if hole is None:
                self.apart[i] = Alone(rows, code)
            else:
                self.at.setdefault(hole, []).append(i)

    def begin(self, alive):
        """What is kept at first, and {wrong version: what it keeps instead}."""
        env, mine = dict(self.rows.start), {}
        for hole, name in self.rows.first.items():
            for i in self.at.get(hole, ()):
                good, value = self.rows.value(self.wrong[i][2], {}) if i in alive else (False, None)
                if good and not same(value, env[name]):
                    mine[i] = {**env, name: value}
        return env, mine

    def feed(self, steps, alive=None):
        """One run past every wrong version that is alive: those it tells apart."""
        alive, dead, answers = self.alive if alive is None else alive, set(), []
        env, mine = self.begin(alive)
        for name, *given in steps:
            answer, env, mine = self.step(name, given, env, mine, alive, dead)
            answers.append(answer)
        for i in self.apart:
            if i in alive and repr(self.apart[i](*steps)) != repr(tuple(answers)):
                dead.add(i)
        return dead

    def step(self, name, given, env, mine, alive, dead):
        """One operation of the shared run: (its answer, what is then kept, {wrong version: what it keeps instead}).
        Those it tells apart go into dead."""
        rows, wrong, left, own, gone = self.rows, self.wrong, {}, {}, set()     # mine: those with a state of their own
        start, holes = rows.step(name, given, env), getattr(rows, 'holes', {}).get(name)

        def watch(stack, item, asked, got, now):
            for hole in asked:
                for i in self.at.get(hole, ()):
                    if i in alive and i not in dead and i not in mine and i not in gone:
                        found = rows.other(item, hole, wrong[i][2], got, holes, now)
                        if found:
                            gone.add(i)
                            loop = any(f[3] is not None for f in stack)         # the node may come again: it goes alone
                            left.setdefault((id(item), stack[-1][2], repr(found[1]), i if loop else None), (
                                [[*f] for f in stack], item, found[0], dict(now), []))[4].append(i)
        answer, after = rows.run(name, start, watch=watch)
        env = rows.keep(after)
        for stack, item, got, now, group in left.values():
            self.branches += 1
            ended = rows.move(stack, item, got, now)
            if not ended:
                ended, now = rows.run(name, now, {wrong[group[0]][1]: wrong[group[0]][2]}, at=stack)
            self.settle(group, ended, now, answer, env, dead, own)
        for i, kept in mine.items():
            if i not in dead:
                self.branches += 1
                ended, now = rows.run(name, rows.step(name, given, kept), {wrong[i][1]: wrong[i][2]})
                self.settle([i], ended, now, answer, env, dead, own)
        return answer, env, own

    def settle(self, group, ended, now, answer, env, dead, own):
        if ended != answer or repr(ended) != repr(answer):
            dead.update(group)
        elif not all(same(now[k], v) for k, v in env.items()):
            own.update({i: self.rows.keep(now) for i in group})


def joints(book, of):
    """Every wrong way to hand one result to the next: (words, {feature: its module instead})."""
    op, ops = book['joins'][of], book['ops']
    for words, n, how in versions.handoff(op['inner'], op['outer'], ops):
        yield f"{op['rule']}: {words}", {ops[n]['owner']: versions.module(book, ops[n]['owner'], swap={n: how})}


def rivals(book, name, rows):
    """Every wrong version of a feature: [(words, hole, other code)], or [(words, None, module)] when more than one
    node changes."""
    op, half, below = next(iter(rows.ops.values())), 0, 0
    if not rows.kept:
        near = sorted({n for o in rows.ops.values() for n in numbers(o)})
        results = {a[1] for g in itertools.product(near, repeat=len(op['params']))
                   for a in [rows.run(rows.names[0], rows.step(rows.names[0], g, {}))[0]] if a[0] == 'int'}
        top = max(results, default=0)
        half, below = (top + 1) // 2, max(results - {top}, default=0)
    one = [(words, hole, code) for hole, words, code in versions.changes(op, half, below, book['state'].get(name, ()))]
    whole, text = [], rows.source()
    if rows.kept:
        whole += [(': ' + words, code) for n in rows.names for words, code in [versions.remembers(n, text)]]    # no one row's
        whole += [(f'{rule}: ' + words, code) for rule, pair in book['orders'].items() for a, b in (pair, pair[::-1])
                  if {a, b} <= {*rows.names} for words, code in [versions.unseen(a, b, text, book['state'][name])]]
    for n in rows.names:
        for r in rows.ops[n]['yields']:
            asked = [i for q, i, _ in versions.refusals(rows.ops[n]) if q == r]
            whole.append((f'{r}: is asked first', versions.module(book, name, swap={n: dict(
                lines=sorted(rows.ops[n]['lines'], key=lambda line: line not in asked))})))
    made = [*one, *((words, None, code) for words, code in whole)]
    if rows.opening:                                            # one that can't even open shows nothing about a row
        opens = lambda r: Alone(rows, r[2] if r[1] is None else rows.source({r[1]: r[2]}))(started(rows, rows.opening, 1))[0][0] != 'refuses'
        made = [r for r in made if r[1] not in {h for _, _, hs, _ in rows.blocks[rows.opening] for h in hs} and r[1] is not None or opens(r)]
    return made


class App:
    """Two features joined, as one that is run by itself: the operations of the one that keeps something, and the join."""

    def __init__(self, book, of, text):
        op, ops = book['joins'][of], book['ops']
        inner, outer = ops[op['inner']], ops[op['outer']]
        owners, holes = {inner['owner'], outer['owner']} & {*book['state']}, inner['holes'] + outer['holes']
        self.ops = {n: dict(o, holes=holes) for n, o in ops.items() if o['owner'] in owners}
        self.ops[of] = dict(inner, holes=holes, yields=[])
        self.kept, self.opening = [k for o in owners for k in book['state'][o]], book['opening']
        self.fields, self.refuse, self.first = book['fields'], {'refuses', *book['refuse']}, {}
        self.names, self.alone = [n for n in self.ops if n != self.opening], Alone(self, text)
        self.start = {k: self.alone.start[k] for k in self.kept}
    answer, step, keep = Rows.answer, Rows.step, Rows.keep

    def run(self, name, env, over=None, watch=None):
        answer, now = self.alone.step(name, [env[p] for p in self.ops[name]['params']], self.keep(env))
        return answer, self.keep(now)


class Alone:
    """A whole module that is run by itself. What it keeps can be taken out and put back."""

    def __init__(self, rows, text):
        self.rows, self.scope = rows, {}
        exec(compile(text, 'rows', 'exec'), self.scope)
        self.holds = [k for k, v in self.scope.items() if not callable(v) and not k.startswith('__')]
        self.start = self.now()

    def now(self):
        return {k: v.copy() if type(v) in (dict, list) else v for k, v in ((k, self.scope[k]) for k in self.holds)}

    def step(self, name, given, mine):
        self.scope.update({k: v.copy() if type(v) in (dict, list) else v for k, v in mine.items()})
        try:
            outer, _, inner = name.rstrip(')').partition('(')     # 'ride(fare)' is one step
            answer = self.rows.answer(self.scope[outer](self.scope[inner](*given)) if inner else self.scope[outer](*given))
        except Exception as error:
            answer = 'refuses', type(error).__name__
        return answer, self.now()

    def __call__(self, *steps):
        found, mine = [], self.start
        for name, *given in steps:
            answer, mine = self.step(name, given, mine)
            found.append(answer)
        return tuple(found)


# ---- what is thrown

def names(code):
    return {*re.findall(r'[A-Za-z_]\w*', code)}


class Marks:
    """The numbers the rows name, and the inputs made from them."""

    def __init__(self, rows, more=()):
        one = [dict(holes=o['holes'] + [[0, code] for code in more]) for o in rows.ops.values()]
        self.rows, self.near = rows, sorted({n for o in one for n in numbers(o)})
        self.top = max(self.near)
        odd = lambda near: [*{key(x): x for g in sorted({1, *(n for n in near if n > 0)}) for x in versions.bad(g)}.values(), False]
        self.odd = odd(self.near)
        self.takes = {n: o.get('takes') or [None] * len(o['params']) for n, o in rows.ops.items()}
        self.typed = {n: {p for p in o['params'] for h in o['holes'] if h[0] == 'TY' and f'type({p})' in h[1]} for n, o in rows.ops.items()}
        self.opens = [n for n in rows.ops if n == rows.opening]
        self.names = rows.names
        self.long = {n for n, o in rows.ops.items() if any('for _' in line for line in o['lines'])}
        # what an input or a kept thing is compared with, there or in the operation after it
        asked = [h for h in next(iter(rows.ops.values()))['holes'] + [['ED', code] for code in more]]
        self.words = sorted({repr(n.value) for h in asked if h[0] in ('ED', 'CA') for n in ast.walk(ast.parse(re.sub(r'^\w+ = ', '', h[1])))
                             if isinstance(n, ast.Constant) and type(n.value) is str})
        self.edges = {k: numbers(dict(holes=[h for h in asked if h[0] in ('ED', 'RP') or 'min(' in h[1] if k in names(h[1])]))
                      for k in rows.kept}
        self.about = {}
        for n, o in rows.ops.items():
            for p in o['params']:
                into = {h[3] for h in o['holes'] if h[3:] and p in names(h[1])} & {*rows.kept}
                met = [h for h in asked if h[0] in ('ED', 'CA', 'RP') and names(h[1]) & {p, *into} and not (h[0] == 'CA' and '=' in h[1])]
                near = numbers(dict(holes=met))
                if n in self.long:                              # half a repetition shows nothing that a short one doesn't
                    near = [v for v in near if v < 100 or {v - 1, v, v + 1} & {
                        int(w) for h in met for w in re.findall(r'\b\d+\b', h[1])}]
                self.about[n, p] = near, {k for h in met for k in names(h[1])} & {*rows.kept}, odd(near)

        own = {n: [o['holes'][int(i)][0] for line in o['lines'] for i in re.findall(r'{(\d+)}', line)] for n, o in rows.ops.items()}
        self.said = {n: None if 'RE' in own[n] else eval(f"lambda {', '.join(o['params'])}: " + (' and '.join(o['given']) or 'True'))
                     for n, o in rows.ops.items()}

    def may(self, name, given):
        """Whether the rows say anything about this input: a wrong kind only where a row refuses one."""
        fits = all(v in listed if listed else type(v) is int or p in self.typed[name] for p, v, listed in zip(
            self.rows.ops[name]['params'], given, self.takes[name]))
        return fits and (not self.said[name] or self.said[name](*given) is True)

    def kinds(self, env):
        """The kind of state this is: where each kept thing lies among the numbers it is compared with."""
        return tuple(self.kind(env[k], self.edges[k]) for k in self.rows.kept)

    def kind(self, value, edges):
        if type(value) is int:
            at = bisect.bisect_left(edges, value)
            return at * 2 + (at < len(edges) and edges[at] == value)
        if type(value) is tuple:
            return 'many', self.kind(len(value), edges), key(value[-1:])
        if type(value) in (dict, list):                             # none, one or several, and what came last
            last = [*(value.values() if type(value) is dict else value)][-1:]
            held = repr(value) if self.words else ''                 # and which of the words the rows ask for are in it
            return type(value).__name__, min(len(value), 2), tuple(w for w in self.words if w in held), *(
                self.kind(v, edges) if type(v) in (int, dict, list) else type(v).__name__ for v in last)
        return key(value)

    def steps(self, env, *others):
        """Every step worth taking from a state: every operation with every kind of input there."""
        for name in self.names:
            values = []
            for p, listed in zip(self.rows.ops[name]['params'], self.takes[name]):
                near, kept, odd = self.about[name, p]
                kept = {v if type(v) is int else len(v) for e in (env, *others) for v in (e[k] for k in kept) if type(v) in (int, tuple)}
                some = {*near, *(s * n - t * v for v in kept for n in {0, *near} for s, t in ((1, 1), (1, -1)))}
                values.append([*listed] if listed else [
                    *(n for n in sorted(some, key=lambda n: (abs(n), n)) if name not in self.long or n <= max(near)), *odd])
            for given in itertools.product(*values):
                if self.may(name, given):
                    yield name, *given

    def cost(self, step):
        return 1 + sum(max(v, 0) for v in step[1:] if type(v) is int) * (step[0] in self.long)


def started(rows, name, seed):
    """The step that opens the feature; an opening that takes nothing is one step for every seed."""
    return (name, seed)[:1 + bool(rows.ops[name]['params'])]


def tree(rows, marks, seed):
    """One blind tree's run: numbers the rows name, their neighbours, others between, now and then a wrong kind."""
    draw = random.Random(seed)

    def some(name, p, last):
        r, near = draw.random(), marks.about[name, p][0]
        if r < .08 and rows.ops[name]['params']:
            return draw.choice(marks.odd)
        if r < .3 and type(last) is int:                        # a distance the rows name from the input before it
            return last + draw.choice((-1, 1)) * draw.choice(near)
        if r < .65:
            return draw.choice(near)
        return draw.randint(0, 5) if r < .75 else draw.randint(-1, 2 * max(near)) if name not in marks.long else int(
            max(near) ** draw.random() ** 2)
    steps = [started(rows, n, draw.choice([0, 1, seed, marks.top])) for n in marks.opens]
    for _ in range(draw.randint(1, 2 * len(marks.names) + 2) if rows.kept else 1):
        name, given = draw.choice(marks.names), []
        for p, listed in zip(rows.ops[name]['params'], marks.takes[name]):
            given.append(draw.choice(listed) if listed else some(name, p, given[-1] if given else None))
        if marks.may(name, given):
            steps.append((name, *given))
    return tuple(steps)


def look(sieve, marks, nodes, alive):
    """Take every step from these states once, with every wrong version of one node on it.

    -> ({wrong version: the run that tells it apart}, [(kind of state, run)] reached,
        {wrong version: [(kinds of the two states, run)]} where it now keeps something else)"""
    told, reached, own = {}, {}, {}
    for steps in nodes:
        env, mine = sieve.begin(alive)
        for name, *given in steps:
            _, env, mine = sieve.step(name, given, env, mine, alive, set())
        for i, kept in mine.items():
            own.setdefault(i, {}).setdefault((marks.kinds(env), marks.kinds(kept)), steps)
        for name, *given in marks.steps(env):
            dead, run = set(), (*steps, (name, *given))
            _, after, others = sieve.step(name, given, env, {}, alive - told.keys(), dead)
            told.update(dict.fromkeys(dead, run))
            reached.setdefault(marks.kinds(after), run)
            for i, kept in others.items():
                own.setdefault(i, {}).setdefault((marks.kinds(after), marks.kinds(kept)), run)
    return told, [*reached.items()], {i: [*found.items()] for i, found in own.items() if i not in told}


def chase(sieve, i, starts):
    """(ending, run) for one wrong version that keeps something else after each of these runs. Right and wrong go side
    by side from there until an answer differs, they keep the same again, or every kind of state has been seen."""
    rows, (_, hole, code) = sieve.rows, sieve.wrong[i]
    marks, alone = Marks(rows, [code] if hole is not None else ()), sieve.apart.get(i)
    begin = {**sieve.begin({i})[0], **sieve.begin({i})[1].get(i, {})} if hole is not None else alone.start

    def go(name, given, mine):
        if alone:
            return alone.step(name, given, mine)
        ended, now = rows.run(name, rows.step(name, given, mine), {hole: code})
        return ended, rows.keep(now)
    more = [k for k in alone.holds if k not in rows.kept] if alone else []      # what it keeps beside what the rows keep

    def last(value):
        value = [*value.items()][-1:] if type(value) is dict else value
        return tuple(map(last, value)) if type(value) in (list, tuple) else marks.kind(value, marks.near)

    def pair(env, mine):
        way = tuple((mine[k] > env[k]) - (mine[k] < env[k]) if type(mine[k]) is type(env[k]) is int else 0 for k in rows.kept)
        return marks.kinds(env), marks.kinds(mine), way, tuple(last(mine[k]) for k in more)
    todo, seen, order = [], set(), itertools.count()            # the cheapest run first

    def offer(cost, env, mine, steps):
        for step in marks.steps(env, mine):
            heapq.heappush(todo, (cost + marks.cost(step), next(order), step, env, mine, steps))
    for steps in starts:
        env, mine = dict(rows.start), begin
        for name, *given in steps:
            env, mine = rows.keep(rows.run(name, rows.step(name, given, env))[1]), go(name, given, mine)[1]
        offer(sum(map(marks.cost, steps)), env, mine, steps)
    while todo:
        cost, _, (name, *given), env, mine, steps = heapq.heappop(todo)
        (answer, after), (ended, now) = rows.run(name, rows.step(name, given, env)), go(name, given, mine)
        run, after = (*steps, (name, *given)), rows.keep(after)
        if repr(answer) != repr(ended):
            return 'told', run
        if not more and all(same(now[k], v) for k, v in after.items()):
            continue
        found = pair(after, now)
        if found not in seen:
            seen.add(found)
            offer(cost, after, now, run)
    return 'same', None


def around(rows, marks, name):
    return (given for given in _around(rows, marks, name) if marks.may(name, given))


def _around(rows, marks, name):
    """Every kind of input of an operation that keeps nothing: each number the rows name, those beside, between and
    beyond them, each such distance from one input to the next, and one input of a wrong kind at a time."""
    near, count = marks.near, len(rows.ops[name]['params'])
    if any(marks.takes[name]):
        yield from itertools.product(*(listed or near for listed in marks.takes[name]))
        return
    if count == 1:
        middle = {(a + b) // 2 for a, b in itertools.pairwise(near)}
        many = sorted({*near, *middle, *(k * n for n in near for k in (2, 4))})
        yield from ((x,) for x in itertools.chain(many, marks.odd, range(-1, 4 * marks.top + 1)))
        return

    def far(rest, last):
        if not rest:
            yield ()
            return
        for x in near if last is None else sorted({last + s * n for n in near for s in (1, -1)}):
            for tail in far(rest - 1, x):
                yield (x, *tail)
    yield from far(count, None)
    good = next((g for g in far(count, None) if not refuses(rows.run(name, rows.step(name, g, rows.start))[0], rows)), (1,) * count)
    for i, j in itertools.combinations(range(count), 2):
        for x, y in itertools.product(near, repeat=2):
            yield (*good[:i], x, *good[i + 1:j], y, *good[j + 1:])
    yield from ((*good[:n], x, *good[n + 1:]) for n in range(count) for x in marks.odd)


def beside(sieve, i):
    """An operation that keeps nothing: every kind of input. `prove` asks the rest, when the rows bound them."""
    rows, (_, hole, code) = sieve.rows, sieve.wrong[i]
    marks = Marks(rows, [code] if hole is not None else ())
    for name in marks.names:
        for given in around(rows, marks, name):
            if i in sieve.feed(((name, *given),), {i}):
                return 'told', ((name, *given),)
    return 'same', None


def refuses(answer, rows):
    return answer[0] in rows.refuse


def bounds(rows, op):
    """The whole range of every input, when the rows refuse all below and all above it."""
    found = []
    for name in op['params']:
        edges = [h[1].split(' ') for h in op['holes'] if h[0] == 'ED' and re.fullmatch(name + r' [<>] -?\d+', h[1])]
        low, high = [int(n) for _, s, n in edges if s == '<'], [int(n) for _, s, n in edges if s == '>']
        if not low or not high:
            return None
        found.append(range(max(low), min(high) + 1))
    return found


def told_here(call, given):
    try:
        return call(*given)
    except Exception as error:
        return 'refuses', type(error).__name__


def _proof(job):
    """The first input in this part that tells each of these modules from the rows."""
    modules, name, first, rest = job
    calls, found = {}, {}
    for i, text in {None: _shared.source(), **modules}.items():
        scope = {}
        exec(text, scope)
        calls[i] = scope[name]
    rows, right = _shared, calls.pop(None)
    for given in itertools.product(first, *rest):
        a = told_here(right, given)
        for i, call in calls.items():
            b = told_here(call, given)
            if b is not a and not same(a, b) and i not in found and repr(rows.answer(a)) != repr(rows.answer(b)):
                found[i] = ((name, *given),)
    return found


def everywhere(rows, modules, cores=None):
    """Ask every input there is of whole modules, in one pass: {module: the first run whose answer is not the rows'}.
    None when the feature keeps something or the rows don't bound every input."""
    global _shared
    ranges = {} if rows.kept else {n: bounds(rows, o) for n, o in rows.ops.items()}
    if not ranges or not all(ranges.values()):
        return None
    _shared, cores = rows, cores or processors()
    jobs = [(modules, n, first[k::cores * 4], rest) for n, (first, *rest) in ranges.items() for k in range(cores * 4)]
    with multiprocessing.get_context('fork').Pool(cores, _idle) as pool:
        late = pool.map(_proof, jobs, 1)
    return {i: min(part[i] for part in late if i in part) for i in modules if any(i in part for part in late)}


def prove(rows, wrong, found, cores=None):
    """Ask every input there is of the survivors that are the same in every kind of state.

    It changes their ending to `proven`, or to `told` with one more run. Nothing has to wait for it."""
    survivors = [i for i, e in found['endings'].items() if e == 'same' and wrong[i][1] is not None]
    late = everywhere(rows, {i: rows.source({wrong[i][1]: wrong[i][2]}) for i in survivors}, cores) if survivors else None
    for i in survivors if late is not None else ():
        found['endings'][i] = 'told' if i in late else 'proven'
        if i in late:
            found['runs'].append(late[i])
    return found


# ---- the enclosure

def _idle():
    """Only what the agents leave over. A stop is the parent's to answer."""
    signal.signal(signal.SIGTERM, signal.SIG_DFL)
    try:
        os.sched_setscheduler(0, os.SCHED_IDLE, os.sched_param(0))
    except (AttributeError, OSError):
        try:
            os.nice(19)
        except (AttributeError, OSError):
            pass


def processors():
    return len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else os.cpu_count() or 1


def _packet(job):
    """One tree: as many runs as there are wrong versions. The first run that tells each of them apart."""
    number, alive = job
    sieve, marks = _shared
    alive, found = set(alive), []
    for n in range(len(sieve.wrong)):
        steps = tree(sieve.rows, marks, number * len(sieve.wrong) + n)
        dead = sieve.feed(steps, alive)
        if dead:
            alive -= dead
            found.append((n, steps, dead))
    return found


def _aimed(job):
    i, starts = job
    return chase(_shared[0], i, starts) if _shared[0].rows.kept else beside(_shared[0], i)


def _look(job):
    return look(*_shared, *job)


class Stopped(Exception):
    pass


def enclose(rows, wrong, cases=(), cores=None, tell=lambda state: None, stop=lambda: False):
    """Build the runs that close the enclosure.

    -> {'runs': [run], 'endings': {i: ending}, 'states': [a run to each kind of state], 'cases', 'thrown', 'aims'}
    tell(state) is called whenever the sieve changes. When stop() says so the search ends with what it has: a wrong
    version that is still alive is `open`."""
    global _shared
    sieve, marks = Sieve(rows, wrong), Marks(rows)
    runs, endings, thrown, aims = [], {}, 0, 0
    _shared = sieve, marks

    def strike(steps, dead):
        sieve.alive -= dead
        runs.append(steps)
        endings.update(dict.fromkeys(dead, 'told'))
        tell(dict(runs=len(runs), alive=[wrong[i][0] for i in sorted(sieve.alive)]))

    def when(work):                                             # what a processor brings, unless it is stopped first
        while not work.ready():
            if stop():
                raise Stopped
            work.wait(.05)
        return work.get()
    for steps in cases:
        strike(steps, sieve.feed(steps))
    each = [i for i, (_, hole, _) in enumerate(wrong) if hole is not None]
    states, cores = [], cores or processors()
    pool = multiprocessing.get_context('fork').Pool(cores, _idle) if sieve.alive or each and rows.kept else None
    try:
        flying, number, before = deque(), 0, 2 * len(wrong)
        while sieve.alive and 2 * len(sieve.alive) < before:    # blind, as long as a tree halves what is left
            before = len(sieve.alive)
            while len(flying) < cores:
                flying.append(pool.apply_async(_packet, ((number, sorted(sieve.alive)),)))
                number += 1
            for n, steps, dead in when(flying.popleft()):       # in the trees' order, whoever was first
                if dead & sieve.alive:
                    strike(steps, dead & sieve.alive)
            thrown += len(wrong)
        own, seen = {}, set()                                   # aimed: every kind of state once, all survivors on it
        nodes = [*dict.fromkeys((started(rows, n, seed),) for n in marks.opens for seed in (1, 0, marks.top))] or [()] if rows.kept and each else []
        while nodes:
            states, grown = states + sorted(nodes, key=repr), {}
            for work in [pool.apply_async(_look, (([n], {*sieve.alive}),)) for n in sorted(nodes, key=repr)]:
                told, reached, apart = when(work)
                for i, steps in sorted(told.items()):
                    if i in sieve.alive:
                        strike(steps, sieve.feed(steps))
                for kind, steps in reached:
                    grown[kind] = min(grown.get(kind, steps), steps, key=lambda s: (len(s), repr(s)))
                for i, found in apart.items():
                    for kind, steps in found:
                        own.setdefault(i, {}).setdefault(kind, steps)
            nodes = [steps for kind, steps in grown.items() if kind not in seen]
            seen |= grown.keys()
        todo, flying = deque(), deque()                         # then a survivor for each processor, from where it differs
        for i in sorted(sieve.alive):
            starts = [*own.get(i, {}).values()] if wrong[i][1] is not None else [
                *dict.fromkeys((started(rows, n, seed),) for n in marks.opens for seed in (1, 0, marks.top))] or [()]
            todo.append((i, starts))
        while todo or flying:
            while todo and len(flying) < cores:
                i, starts = todo.popleft()
                if i in sieve.alive:
                    flying.append((i, pool.apply_async(_aimed, ((i, starts),))))
            if not flying:
                break
            i, aimed = flying.popleft()
            if i not in sieve.alive:                            # another one's test told it: thrown away
                continue
            aims += 1
            ending, steps = when(aimed)
            if ending == 'told':
                strike(steps, sieve.feed(steps))
            else:
                endings[i] = ending
                sieve.alive.discard(i)
    except Stopped:
        endings.update(dict.fromkeys(sieve.alive, 'open'))
    finally:
        if pool:
            pool.terminate()
            pool.join()
    return dict(runs=runs, endings=endings, states=states, thrown=thrown, aims=aims, cases=len(cases))


def _shown(steps):
    return _shared[0].feed(steps, _shared[1])


def shown(rows, wrong, told, runs, cores=None):
    """What each of these runs tells apart, among these wrong versions."""
    global _shared
    _shared = Sieve(rows, wrong), told
    with multiprocessing.get_context('fork').Pool(cores or processors(), _idle) as pool:
        return pool.map(_shown, runs)


def trimmed(rows, wrong, found):
    """The runs without which some wrong version would pass, the rows' own cases always. Fewest told goes first."""
    told = {i for i, e in found['endings'].items() if e == 'told'}
    tells = shown(rows, wrong, told, found['runs'])
    keep, times = set(range(len(tells))), {i: sum(i in s for s in tells) for i in told}
    for n in sorted(range(found['cases'], len(tells)), key=lambda n: (len(tells[n]), -len(found['runs'][n]), n)):
        if all(times[i] > 1 for i in tells[n]):
            keep.discard(n)
            for i in tells[n]:
                times[i] -= 1
    return [(found['runs'][n], tells[n]) for n in sorted(keep)]
