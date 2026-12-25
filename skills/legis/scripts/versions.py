"""Rules as code, and every wrong version of them: one change at one declarant. No model."""
import ast
import re

KINDS = {'a bool': 'type({p}) is bool', 'a whole number as a fraction': 'type({p}) is float and {p} == int({p})',
         'a fraction': 'type({p}) is float and {p} != int({p})', 'text': "type({p}) is str and {p} != ''",
         'empty text': "type({p}) is str and {p} == ''", 'bytes': 'type({p}) is bytes',
         'nothing': '{p} is None', 'a list': 'type({p}) is list and {p}', 'an empty list': '{p} == []',
         'a record': 'type({p}) is dict'}


def bad(good):
    """One input of each kind that is no whole number, near a good one."""
    return True, float(good), good + 0.5, str(good), '', b'5', None, [good], [], {'a': good}


WANTS = {'int': (), 'str': ('text', 'empty text'), 'list': ('a list', 'an empty list'), 'dict': ('a record',)}
TURN = {'>': ('>=', '<'), '>=': ('>', '<='), '<': ('<=', '>'), '<=': ('<', '>=')}
PAIRS = {'min': 'max', 'max': 'min', 'any': 'all', 'all': 'any'}
ASKS = {ast.Lt: '<', ast.LtE: '<=', ast.Gt: '>', ast.GtE: '>=', ast.Eq: '==', ast.NotEq: '!=', ast.Is: 'is', ast.IsNot: 'is not',
        ast.In: 'in', ast.NotIn: 'not in'}
AGAINST = {'==': '!=', '!=': '==', 'is': 'is not', 'is not': 'is', 'in': 'not in', 'not in': 'in'}
SIGN = {ast.Add: '+', ast.Sub: '-', ast.Mult: '*', ast.FloorDiv: '//', ast.Mod: '%'}


def source(name, op, holes=None, params=None, before='', lines=None):
    """The operation as product code, with some holes filled differently."""
    codes = [h[1] for h in op['holes']]
    for i, code in (holes or {}).items():
        codes[i] = code
    body = [before] * bool(before) + [line.format(*codes) for line in lines or op['lines']]
    return f"def {name}({', '.join(params or op['params'])}):\n" + ''.join(f'    {b}\n' for b in body)


RECORD = '''class NAME:
    def __init__(self, **fields): self.__dict__.update(fields)
    def __repr__(self): return 'NAME(' + ', '.join(f'{k}={v!r}' for k, v in self.__dict__.items()) + ')'
    def __eq__(self, other): return type(other).__name__ == 'NAME' and repr(sorted(self.__dict__.items())) == repr(sorted(other.__dict__.items()))
'''


def module(book, owner, holes=None, swap=None):
    """A feature's whole module. swap: operation -> how its source is written differently."""
    ops, kept = {n: o for n, o in book['ops'].items() if o['owner'] == owner}, book['state'].get(owner, {})
    codes, given = [h[1] for h in next(iter(ops.values()))['holes']], book['given'] if owner == book.get('name') else {}
    record = lambda r: f"{r[0]}({', '.join(f'{k}={v!r}' for k, v in r[1])})" if r[0] in book['fields'] else repr(r[1])
    for i, code in (holes or {}).items():
        codes[i] = code
    shared = [f"global {', '.join(kept)}"] * bool(kept)
    return ''.join(RECORD.replace('NAME', n) for n in book['fields']) + ''.join(
        f"def {n}(*given):\n    return next(a for g, a in [{', '.join(f'({g!r}, {record(a)})' for g, a in cases)}] if g == given)\n"
        for n, cases in given.items()) + ''.join(f"{n} = {None if book['opening'] else code.format(*codes)}\n" for n, code in kept.items()) + '\n'.join(source(
        n, dict(o, lines=shared + (swap or {}).get(n, {}).get('lines', o['lines'])), holes,
        **{k: v for k, v in (swap or {}).get(n, {}).items() if k != 'lines'}) for n, o in ops.items())


def calculation(code, params):
    """Every one-place change inside one calculation."""
    def up(node):                                                       # -(-a // b)
        return (isinstance(node, ast.UnaryOp) and isinstance(node.operand, ast.BinOp)
                and isinstance(node.operand.op, ast.FloorDiv))
    text = lambda n: ast.unparse(n)
    done = set()
    for node in ast.walk(ast.parse(code, mode='eval').body):
        put = lambda new: code[:node.col_offset] + f'({new})' + code[node.end_col_offset:]
        if node in done:
            continue
        if up(node):
            a, b = text(node.operand.left.operand), text(node.operand.right)
            done |= {node.operand, node.operand.left}
            for words, new in (('rounded down', f'{a} // {b}'), ('not rounded', f'{a} / {b}'),
                               ('rounded to the nearest', f'(2*({a}) + {b}) // (2*{b})'),
                               ('one more than rounded down', f'{a} // {b} + 1'), ('not divided', a)):
                yield words, put(new)
        elif isinstance(node, ast.Constant) and type(node.value) in (str, bool):
            new = repr('' if type(node.value) is str else not node.value)
            yield f'{node.value!r} becomes {new}', put(new)
        elif isinstance(node, ast.Constant) and node.value is not None:
            for d in (-1, 1):
                yield f'{node.value} becomes {node.value + d}', put(node.value + d)
        elif isinstance(node, ast.Name):
            for other in params:
                if node.id in params and other != node.id:
                    yield f'{other} is used for {node.id}', put(other)
        elif isinstance(node, ast.BinOp):
            a, b, sign = text(node.left), text(node.right), SIGN[type(node.op)]
            yield f'only {a} is used', put(a)
            yield f'only {b} is used', put(b)
            if isinstance(node.right, (ast.Tuple, ast.List)):        # reorder and dup, from test-grammar/axes.py
                yield f'{b} goes to the front', put(f'{b} + {a}')
                yield f'{b} is added twice', put(f'{a} + {b} + {b}')
                continue
            yield f"{sign} becomes {'-' if sign == '+' else '+'}", put(f"({a}) {'-' if sign == '+' else '+'} ({b})")
            if sign == '-':
                yield 'the two sides swapped', put(f'({b}) - ({a})')
            if sign in '+-':
                yield f'{b} is used twice', put(f'({a}) {sign} ({b}) {sign} ({b})')
        elif isinstance(node, ast.Compare) and len(node.ops) == 1:
            sign = ASKS[type(node.ops[0])]
            for other in TURN.get(sign) or (AGAINST[sign],):
                yield f'{sign} becomes {other}', put(f'{text(node.left)} {other} {text(node.comparators[0])}')
        elif isinstance(node, ast.IfExp):
            a, b, c = text(node.body), text(node.orelse), text(node.test)
            for words, new in ((f'always {a}', a), (f'always {b}', b), ('the two change places', f'{b} if {c} else {a}')):
                yield words, put(new)
        elif isinstance(node, (ast.ListComp, ast.GeneratorExp, ast.DictComp)):
            for g in node.generators:
                for i, test in enumerate(g.ifs):
                    was, g.ifs[i] = g.ifs[i], ast.Constant(True)
                    yield f'{text(test)} is not asked', put(text(node))
                    g.ifs[i] = was
        elif isinstance(node, ast.Dict) and None in node.keys:       # {**table, key: value}
            old = ', '.join('**' + text(v) for k, v in zip(node.keys, node.values) if k is None)
            new = ', '.join(f'{text(k)}: {text(v)}' for k, v in zip(node.keys, node.values) if k is not None)
            yield 'nothing is put in', put('{' + old + '}')
            yield 'everything else is lost', put('{' + new + '}')
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr in ('strip', 'lower', 'upper'):
                yield f'without {node.func.attr}', put(text(node.func.value))
            elif node.func.attr in ('startswith', 'endswith'):
                yield f'anywhere instead of {node.func.attr}', put(f'{text(node.args[0])} in {text(node.func.value)}')
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in (*PAIRS, 'sorted', 'sum'):
            name, given = node.func.id, text(node.args[0])
            if name == 'sorted':
                back = any(k.arg == 'reverse' for k in node.keywords)
                rest = ''.join(f', {k.arg}={text(k.value)}' for k in node.keywords if k.arg != 'reverse')
                yield 'not sorted', put(f'list({given})')
                yield 'sorted the other way', put(f"sorted({given}{rest}{'' if back else ', reverse=True'})")
            elif name == 'sum':
                yield 'the last one is left out', put(f'sum([*({given})][:-1])')
                yield 'the largest instead of all', put(f'max([*({given})], default=0)')
            else:
                yield f'{name} becomes {PAIRS[name]}', put(PAIRS[name] + code[node.func.end_col_offset:node.end_col_offset])
    whole = ast.parse(code, mode='eval').body
    if isinstance(whole, ast.Call) and isinstance(whole.func, ast.Name) and whole.func.id[0].isupper():
        pass
    elif isinstance(whole, (ast.ListComp, ast.List, ast.Dict, ast.DictComp, ast.Compare, ast.IfExp, ast.JoinedStr)) or isinstance(
            whole, ast.Call) and (isinstance(whole.func, ast.Attribute) or whole.func.id in ('sorted', 'any', 'all', 'list', 'tuple')):
        return
    if isinstance(whole, ast.Call) and whole.func.id[0].isupper():                                  # a record: fields that get each other's value, or none
        values = {k.arg: text(k.value) for k in whole.keywords}
        made = lambda new: f"{text(whole.func)}({', '.join(f'{k}={v}' for k, v in {**values, **new}.items())})"
        for one, two in zip(values, [*values][1:] + [*values][:1]):
            yield f'{one} is missing', made({one: 'None'})
            yield f'{one} and {two} change places', made({one: values[two], two: values[one]})
        return
    if isinstance(whole, ast.Tuple) or isinstance(whole, ast.Subscript) and isinstance(whole.slice, ast.Slice):
        yield 'in reverse order', f'({code})[::-1]'
        yield 'without its last item', f'({code})[:-1]'
    if isinstance(whole, (ast.Tuple, ast.Subscript, ast.Attribute)) or '(' in code and isinstance(getattr(whole, 'right', None), ast.Tuple):
        return
    for d in ('- 1', '+ 1'):
        yield f'the result {d}', f'({code}) {d}'


def other(name, start):
    """What a kept thing could wrongly become, by its value kind."""
    if start in ('True', 'False'):
        return f'not {name}',
    return ('()', f'{name} + (0,)') if start == '()' else (0, f'({name} or 0) + 1')


def changes(op, half, below, kept=()):
    """(hole, words, new code) for every change at every declarant. half, below: half its largest
    result, and the largest result under it.
    kept: what the operations keep; a refusal may not change it."""
    values = {h[1] for h in op['holes'] if h[0] == 'VA'}
    for i, (kind, code, rule, *name) in enumerate(op['holes']):
        made = [(f'{n} is left as it was', n) for n in name if n != code]
        if kind == 'RE':
            made += [(f'{n} changes on a refusal', f'{n} = {v}; {code}') for n in kept for v in other(n, op['holes'][int(kept[n][1:-1])][1])]
            made += [('gives nothing instead of refusing', 'return None')] + [
                (f'refuses as {e}', 'raise ' + e) for e in ('ValueError', 'TypeError') if e not in code] + [
                (f'answers {w}', w) for w in sorted({h[1] for h in op['holes'] if h[0] == 'RE' and h[1] != code and h[1] > 'return'})]
        elif kind == 'TY':
            p, own = code[5:code.index(')')], WANTS[code[code.index('(', 5) + 1:-2]] if '(int,)' not in code else ()
            made = [(words + ' is accepted', f'{code} and not ({test.format(p=p)})')
                    for words, test in KINDS.items() if words not in own] + [('what is asked for is refused', 'True')]
        elif kind == 'VA':
            n, flip = int(code) if code.isdigit() else None, {'True': 'False', 'False': 'True'}.get(code)
            made += [('left out', 'None')] * (code != 'None') + [(f'becomes {v}', v) for v in sorted(
                ({str(n - 1), str(n + 1)} if n is not None else {flip} if flip else values) - {code})]
        elif kind == 'CA':
            made += list(calculation(code, op['params']))
            if half:
                made.append((f'starts again at {half}', f'({code}) % {half}'))
        elif kind == 'NO':
            made = []
        elif kind == 'RP':
            made = [('one time fewer', f'{code} - 1'), ('one time more', f'{code} + 1'), ('not repeated', '1')]
        elif kind == 'ST':
            made = [('goes on where it should stop', 'pass')]
        elif code.startswith('min('):
            inner, top = code[4:-1].rsplit(', ', 1)
            made = [(f'{top} becomes {int(top) + d}', f'min({inner}, {int(top) + d})') for d in (-1, 1)]
            made += [('no limit', inner), ('0 past the limit', f'({inner} if {inner} <= {top} else 0)'),
                     ('refuses past the limit', f'({inner} if {inner} <= {top} else [][0])')]
            made += [('the limit starts early', f'({inner} if {inner} < {below} else {top})')]
        else:
            asked = ast.parse(code, mode='eval').body
            sign = ASKS[type(asked.ops[0])]
            left, right = code.split(' ')[::2] if code.count(' ') == 2 else (f'({ast.unparse(asked.left)})', f'({ast.unparse(asked.comparators[0])})')
            made = [('never applies', 'False'), ('always applies', 'True')]
            if sign in TURN:
                made += [(f'{sign} becomes {s}', f'{left} {s} {right}') for s in TURN[sign]]
            if sign in ('in', 'not in'):
                made.append((f'{sign} becomes {AGAINST[sign]}', f'{left} {AGAINST[sign]} {right}'))
            if re.search('[%*/]', left) or re.search(r'\bfor\b|\.\w+\(|\b(any|all|sum|min|max|sorted)\(', left):
                made += [(w, f'{new} {sign} {right}') for w, new in calculation(left, op['params'])]
            if sign in (*TURN, '==', '!=') and re.fullmatch(r'-?\d+|[a-z_]\w*|len\(\w+\)', right):
                made += [(f'the edge moves by {d}', f'{left} {sign} {right} {d}') for d in ('- 1', '+ 1')]
        for words, new in made:
            yield i, f"{rule}: `{' = '.join([*name, code])}` {words}", new


def handoff(inner, outer, ops):
    """(words, operation changed, how) for every wrong way to hand one result to the next."""
    a, b = ops[inner], ops[outer]
    given, last = b['params'][0], a['params'][-1]
    yield 'one more is handed on', outer, dict(before=f'{given} += 1')
    yield 'one less is handed on', outer, dict(before=f'{given} = max(0, {given} - 1)')
    yield f'{outer} is skipped', outer, dict(before=f'return {given}')
    if a['params'][1:]:
        yield 'the inputs are swapped', inner, dict(params=a['params'][::-1])
    yield f'{inner} is skipped', inner, dict(before=f'return {last}')
    for i, line in enumerate(a['lines']):
        if line.startswith('else: ') and 'result' not in line:
            part = line[6:].split(' ')[0]
            yield f'{part} is handed on', inner, dict(lines=a['lines'][:i + 1] + [f'return {part}'])


def answers(book):
    """The earlier features' operations as methods of one stand-in."""
    record = lambda r: f"{r[0]}({', '.join(f'{k}={v!r}' for k, v in r[1])})" if r[0] in book['fields'] else repr(r[1])
    return ''.join(f'    def {n}(self, *given):\n        return next(a for g, a in [' + ', '.join(
        f'({g!r}, {record(a)})' for g, a in cases) + '] if g == given)\n' for n, cases in book['given'].items())


def opened(op, given):
    """`create(LaunchOptions(seed=seed), CardParser)` as a test writes it: the inputs filled in, a port as the stand-in."""
    tree = ast.parse(op['opens'], mode='eval').body
    for node in ast.walk(tree):
        for keyword in getattr(node, 'keywords', ()):
            if isinstance(keyword.value, ast.Name):
                keyword.value = ast.Constant(dict(zip(op['params'], given))[keyword.value.id])
    tree.args = [ast.Name('Given()') if isinstance(a, ast.Name) else a for a in tree.args]
    return ast.unparse(tree)


def wrapped(op):
    """The rules as code, opened the way the product is: the same call, and an object with the operations."""
    tree = ast.parse(op['opens'], mode='eval').body
    where = {k.value.id: f'_{i}.{k.arg}' for i, a in enumerate(tree.args) for k in getattr(a, 'keywords', ()) if isinstance(k.value, ast.Name)}
    return f"""
def {tree.func.id}({', '.join(f'_{i}' for i in range(len(tree.args)))}):
    import sys
    _open({', '.join(where[p] for p in op['params'])})
    return sys.modules[__name__]
"""


def remembers(name, text):
    """(words, code): a feature that keeps something answers a repeated input with its old answer."""
    return f'{name} remembers an old answer', text.replace(f'def {name}(', f'def _{name}(') + f"""
_old = {{}}
def {name}(*given):
    if repr(given) not in _old: _old[repr(given)] = _{name}(*given)
    return _old[repr(given)]
"""


def watched(book, owner, fault=None):
    """A feature's module that notes which rows act, in their order. fault: (hole of which operation, its number,
    new code, rows): that hole goes wrong, but only once those rows have acted in the same run."""
    ops = {n: o for n, o in book['ops'].items() if o['owner'] == owner}
    kept, swap = book['state'].get(owner, {}), {}
    for name, op in ops.items():
        holes = [h[1] for h in op['holes']]
        for i, (kind, code, row, *_) in enumerate(op['holes']):
            if fault and fault[:2] == (owner if kept else name, i):
                holes[i] = f'(({fault[2]}) if {set(fault[3])} <= {{*_acted}} else ({code}))'
            if kind == 'RE':
                holes[i] = f'_acted[{row!r}] = 1; {code}'
            elif kind in ('CA', 'VA') or code.startswith('min('):
                more = f" + '+' * ({code} != {code[4:].split(',')[0]})" if code.startswith('min(') else ''
                holes[i] = f'(_acted.update({{{row!r}{more}: 1}}), {holes[i]})[1]'    # R05.1+: the limit was reached
        swap[name] = dict(lines=[line.format(*holes) .replace('{', '{{').replace('}', '}}') for line in op['lines']])
    return ('import builtins\n_acted = builtins.__dict__.setdefault("_acted", {})\n_acted.clear()\n'
            + module(book, owner, swap=swap))


def unseen(first, then, text, kept):
    """(words, code): `then` right after `first` works on what was kept before `first`."""
    names = ', '.join(kept)
    for name in (first, then):
        text = text.replace(f'def {name}(', f'def _{name}(')
    return f'{then} does not see what {first} just did', text + f"""
_before = None
def {first}(*given):
    global _before
    _before = ({names},)
    return _{first}(*given)

def {then}(*given):
    global _before, {names}
    if _before: ({names},), _before = _before, None
    return _{then}(*given)
"""


def refusals(op):
    """[(row, its line, what it raises)], in the order they are asked."""
    found = [(line, op['holes'][int(line.rsplit('{', 1)[1][:-1])]) for line in op['lines'] if line.startswith('if ') and line[-1] == '}']
    return [(h[2], line, h[1].removeprefix('raise ').removeprefix('return ')) for line, h in found if h[0] == 'RE']


def meeting(name, op):
    """An operation that names every refusal an input meets, not only the first."""
    asked, lines = {line: (row, word) for row, line, word in refusals(op)}, ['met = []']
    for line in op['lines'][:max([i + 1 for i, line in enumerate(op['lines']) if line in asked], default=0)]:
        lines += ['try:', f"    {line.rsplit(': ', 1)[0]}: met.append({asked[line]!r})", 'except TypeError: pass'] if line in asked else [line]
    return source('_met_' + name, op, lines=[*lines, 'return tuple(met)'])


def repeated(name, op):
    """(words, code) for every way an operation can answer wrongly only when it is asked again."""
    for words, code in (
            ('keeps its first answer', 'kept.append(r); r = kept[0]'),
            ('keeps its last answer', 'kept.append(r); r = kept[-2] if kept[1:] else r'),
            ('keeps refusing after one refusal', 'kept += [r] * (r[0] is not None); r = (kept or [r])[0]'),
            ('answers a repeated input with one more',
             'r = (r[0], r[1] + 1 if given in kept and type(r[1]) is int else r[1]); kept.append(given)')):
        yield words, (source('_right', op) + f"""kept = []
def {name}(*given):
    global kept
    try: r = None, _right(*given)
    except Exception as error: r = error, None
    {code}
    if r[0] is not None: raise r[0]
    return r[1]
""")
