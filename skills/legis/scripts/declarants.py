"""Take one epoch's declarants from its Jacquard rows, field by field, word for word. No model.

A row is one duty in the table `| Row | Operation | Kind | When | Declares | Positive | Adverse twin |
Invariant twin | Witness | Unresolved | Source |`. Its name is the rule it comes from, a number and its
epoch: R04.1-Fee. Nothing outside the rows is interpreted. Source quotes the rules it stands for, with … between quotes; a part of
a rule that no row quotes comes back open, and so does a row with a missing or malformed field, by name.

Operation  `ride(price)`; `-` for a Kept thing, a Join or an Order.
Kind       Kept thing    `balance = 0`: kept between calls, and what it starts as; `last, total` start as nothing.
           Refusal       `ValueError` when `type(price) is not int or price < 1`; nothing changes. Two refusals that
                         meet stay open, unless the later one says `otherwise, balance + cents > 10000`.
           Part          `charge = 150 * ceil(minutes / 30)`: a step on the way.
           Transition    `balance = balance - price; last = price`: after the parts. What it leaves out stays.
           Calculation   `result = balance`: the answer, after the transitions.
           Join          `ride(fare(zones))`: one answer goes straight into the next operation.
           Given         `parse('two') -> Deck(rows=('#.', '.#'))`: what an earlier feature answers, in the three cases.
           Opening       `create(LaunchOptions(seed=seed), CardParser)` for `create(seed)`: how a run starts. A kept
                         thing may start from its inputs; a port's name stands for the given answers.
           Order         `top_up, ride`: Positive and Adverse twin run the same steps in the two orders.
           Inapplicable  why this part of the rule asks nothing of this epoch.
When       a condition, `otherwise`, or `-` for always. A Transition may repeat: `each of count`, then
           `each of count, x < y` and `each of count, otherwise`, in row order; `stop` ends it there.
Values     (test-grammar/axes.py) number, text `'a'`, sequence `rows[0]`, `rows[:n]`, `rows + (x,)`, `len(rows)`, and record
           `State(picks=picks)`. Only the fields the rows state are judged. A refusal that is returned, not
           raised, is a record too: `Refusal(code='bad_count')`; a condition may ask `type(deck) is Refusal`.
Positive, Adverse twin (the nearest change that must come out differently) and Invariant twin (a harmless
change that must not): `top_up(500); ride(120) -> 380`, a refusal by its name.
Witness    where it shows: `val`, `sig` (a refusal) or `state` (a later call), from test-grammar/axes.py.

An operation becomes code lines with numbered holes, one declarant per hole: [kind, code, row].
Kinds: TY type, ED edge, RE refusal, CA calculation, VA value.
"""
import ast
import re

RULE = re.compile(r'((?:[A-Z]{1,4}-)?R\d+) • [^•]+ • ([^.]+)\. (.*)')
FIELDS = ('Row', 'Operation', 'Kind', 'When', 'Declares', 'Positive', 'Adverse twin', 'Invariant twin',
          'Witness', 'Unresolved', 'Source')
ALLOWED = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.USub, ast.Add, ast.Sub, ast.Mult, ast.FloorDiv, ast.Mod,
           ast.Compare, ast.cmpop, ast.BoolOp, ast.boolop, ast.Name, ast.Load, ast.Constant,
           ast.Tuple, ast.Subscript, ast.Slice, ast.Attribute, ast.Call, ast.keyword)


def table(text, *names):
    """Rows of the Markdown table whose heading has these columns."""
    lines, rows = text.splitlines(), []
    for i, line in enumerate(lines):
        head = [c.strip() for c in line.strip('| ').split('|')]
        if line.startswith('|') and set(names) <= set(head) and set(lines[i + 1]) <= set('|-: '):
            for row in lines[i + 2:]:
                if not row.startswith('|'):
                    break
                rows.append(dict(zip(head, (c.strip() for c in row.strip()[1:-1].split('|')))))
    return rows


def formula(code, known):
    """The formula as code; ValueError when it uses anything not declared or not allowed."""
    tree = ast.parse(re.sub(r'ceil\((\w+) / (\w+)\)', r'-(-\1 // \2)', code), mode='eval')
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):                               # a record names its fields; nothing else is called
            if node.func.id[0].isupper() == bool(node.args):
                raise ValueError
            known = known | {'len'} | ({node.func.id} if node.func.id[0].isupper() else set())
        if not isinstance(node, ALLOWED) or isinstance(node, ast.Name) and node.id not in known:
            raise ValueError
    return tree.body


def case(text):
    """`top_up(5); ride(fare(3)) -> 4` as (('top_up', 5), ('ride(fare)', 3)), answer."""
    steps, _, want = text.strip('`').partition(' -> ')
    run = []
    for step in ast.parse(steps).body:
        inner = step.value.args[0] if step.value.args and isinstance(step.value.args[0], ast.Call) else None
        run.append((step.value.func.id + (f'({inner.func.id})' if inner else ''),
                    *map(ast.literal_eval, (inner or step.value).args)))
    if re.fullmatch(r'[A-Z]\w+', want) and want not in ('None', 'True', 'False'):
        return tuple(run), ('refuses', want)
    node = ast.parse(want, mode='eval').body
    if isinstance(node, ast.Call):
        return tuple(run), (node.func.id, tuple(sorted((k.arg, ast.literal_eval(k.value)) for k in node.keywords)))
    return tuple(run), (type(ast.literal_eval(node)).__name__, ast.literal_eval(node))


def records(rows):
    """(record -> the fields every row states, the records that refuse)."""
    fields, refuse = {}, set()
    for row in rows:
        for cell in ('Declares', 'Positive', 'Adverse twin', 'Invariant twin'):
            for part in row.get(cell, '').strip('`').split(' -> '):
                try:
                    calls = [n for n in ast.walk(ast.parse(part)) if isinstance(n, ast.Call) and n.keywords]
                except SyntaxError:
                    continue
                for n in calls:
                    names = {k.arg for k in n.keywords}
                    fields[n.func.id] = fields.get(n.func.id, names) & names
                    refuse |= {n.func.id} if row.get('Kind') == 'Refusal' and cell == 'Declares' else set()
    return {n: sorted(f) for n, f in fields.items()}, refuse


def read(text, scope, settled=()):
    """-> dict(ops, joins, examples, open, state) of one epoch. ops: name -> dict(owner, module, params, lines, holes).
    settled: the epochs this one reads. Their rules and rows, where it cites them, are not read again."""
    modules = {r['Epoch']: r['Module'] for r in table(text, 'Epoch', 'Module')}
    ops, joins, orders, examples, unread, state, shared, given, opening = {}, {}, {}, [], [], {}, [], {}, None
    ours = lambda owner: owner == scope or owner not in settled and (scope == 'ROOT' or ' ' in owner)
    every = [r for r in table(text, 'Row', 'Kind', 'Declares') if ours(r['Row'].partition('-')[2])]
    kept = list(dict.fromkeys(
        k for r in every if r.get('Kind') == 'Kept thing' for k in r.get('Declares', '').strip('`').split(' = ')[0].split(', ')))
    fields, refuse = records(every)
    quotes = sorted({q for r in every for q in r.get('Source', '').split(' … ')}, key=len, reverse=True)
    rules = ''
    for line in text[re.search(rf'(?m)^## |^{RULE.pattern}|\Z', text).start():].splitlines():
        rule = RULE.match(line)
        if rule and ours(rule[2]):                                   # every part of a rule is some row's source
            left = rule[3]
            for quote in quotes:
                left = left.replace(quote, '\n')
            rules += rule[3]
            unread += [(rule[1], scope, f'no row for: {part.strip()}') for part in left.split('\n') if re.search(r'\w', part)]
        elif not rule and line.strip() and line[0] not in '#|':
            rules += line
            unread += [] if line in quotes else [('', '', line)]

    unread += [('', scope, f'no rule says: {q}') for q in quotes if q not in rules]

    def hole(op, kind, code, *kept_name):
        op['holes'].append([kind, code, row['Row'], *kept_name])
        return '{%d}' % (len(op['holes']) - 1)

    def side(node):
        return ast.unparse(node).replace(' ', '')

    def test(op, code):
        """One hole per comparison, joined by `and` or `or`."""
        code = re.sub(r'type\((\w+)\) is not (int|str)\b', r'\1 != type_\2', code)
        code = re.sub(r'type\((\w+)\) is ([A-Z]\w+)', r"\1.kind == '\2'", code)
        tree = formula(code, op['known'] | {'type_int', 'type_str'})
        many = isinstance(tree, ast.BoolOp)
        out = []
        for c in tree.values if many else [tree]:
            if isinstance(c, ast.Name):
                c = ast.parse(f'{c.id} == True', mode='eval').body
            sign = re.search(r' (<=|>=|==|!=|<|>|is not|is) ', ast.unparse(c))[1]
            left, right = side(c.left).replace('.kind', '.__class__.__name__'), side(c.comparators[0])
            out.append(hole(op, 'TY', f'type({left}) not in ({right[5:]},)') if right.startswith('type_') else
                       hole(op, 'ED', f'{left} {sign} {right}'))
        return out, ' or ' if many and isinstance(tree.op, ast.Or) else ' and '

    def value(op, code, *kept_name):
        code = ast.unparse(formula(code, op['known']))
        return hole(op, 'VA' if re.fullmatch(r"-?\d+|None|True|False|\(\)|'[^']*'", code) else 'CA', code, *kept_name)

    for row in every:
        name, kind, field = row['Row'], row.get('Kind'), 'Row'
        try:
            for field in FIELDS:
                if not row.get(field) or field == 'Unresolved' and row[field] != '-':
                    raise ValueError
            if kind == 'Inapplicable':
                continue
            field = 'Operation'
            call = re.fullmatch(r'`(\w+)\(((?:\w+(?:, \w+)*)?)\)`', row[field])
            if bool(call) == (kind in ('Kept thing', 'Join', 'Order')):
                raise ValueError
            if call and kind != 'Given':
                params = [p for p in call[2].split(', ') if p]
                op = ops.setdefault(call[1], dict(
                    owner=scope, module=modules[scope], params=params, given=[], rows=[], holes=shared if kept else [],
                    known={*params, *kept, *given}, first=name, yields=[], checks=[], parts=[], sets={}, times='', loop=[], gives=[]))
                if op['params'] != params:
                    raise ValueError
            field, declares, when = 'Declares', row['Declares'].strip('`'), row['When'].strip('`')
            if kind == 'Kept thing':
                thing, _, start = declares.partition(' = ')
                for k in [] if start else thing.split(', '):          # nothing until an operation sets it
                    state[k] = hole(dict(holes=shared), 'NO', 'None')
                if not start:
                    continue
                state[thing] = value(opening or dict(holes=shared, known=set(), params=[]), start, *[thing] * bool(opening))
                if opening:
                    opening['sets'][thing] = state[thing]
            elif kind == 'Given':
                given.setdefault(call[1], []).extend((run[0][1:], want) for run, want in [
                    case(row[f]) for f in ('Positive', 'Adverse twin', 'Invariant twin')])
            elif kind == 'Opening':
                ast.parse(declares)
                op.update(opens=declares, gives=['return None'])
                opening = op
            elif kind == 'Join':
                join = re.fullmatch(r'(\w+)\((\w+)\((\w+(?:, \w+)*)\)\)', declares)
                joins[f'{join[1]}({join[2]})'] = dict(outer=join[1], inner=join[2], params=join[3].split(', '),
                                                      rule=name, owner=scope)
            elif kind == 'Order':
                orders[name] = tuple(re.fullmatch(r'(\w+), (\w+)', declares).groups())
            elif kind == 'Refusal':
                field = 'When'
                if when.startswith('otherwise, '):                       # the refusals above it come first
                    op['yields'].append(name)
                tests, word = test(op, when.removeprefix('otherwise, '))
                field = 'Declares'
                gives = 'raise ' + declares if re.fullmatch('[A-Z][A-Za-z]+', declares) else 'return ' + ast.unparse(formula(declares, op['known']))
                uses = {n.id for n in ast.walk(ast.parse(when.removeprefix('otherwise, '))) if isinstance(n, ast.Name)} & (
                    op['known'] - {*op['params'], *kept, *given})
                if uses:                                             # it asks about a part: rows run in their order
                    op['checks'], op['parts'] = op['checks'] + op['parts'], []
                for t in tests if word == ' or ' else [word.join(tests)]:
                    op['checks'].append(f"if {t}: {hole(op, 'RE', gives)}")
            elif kind == 'Transition' and when.startswith('each of '):
                often, _, when = when.removeprefix('each of ').partition(', ')
                field = 'When'
                op['moves'], inner = name, '    '
                if op['times'] not in ('', often):
                    raise ValueError
                op['loop'] += [] if op['times'] else [f"for _ in range({hole(op, 'RP', ast.unparse(formula(often, op['known'])))}):"]
                op['times'] = often
                if when:
                    tests, word = test(op, when) if when != 'otherwise' else ([], '')
                    op['loop'].append('    ' + (f'if {word.join(tests)}:' if tests else 'else:'))
                    inner = '        '
                field = 'Declares'
                for part in declares.split('; '):
                    thing, _, code = part.partition(' = ')
                    if thing not in kept and part != 'stop':
                        raise ValueError
                    op['loop'].append(inner + (f'{thing} = {value(op, code, thing)}' if code else hole(op, 'ST', 'break')))
            elif kind == 'Transition' and when == '-':
                op['moves'] = name
                for thing, code in (s.split(' = ') for s in declares.split('; ')):
                    if thing not in kept or thing in op['sets'] or {*re.findall(r'\w+', code)} & {*op['sets']}:
                        raise ValueError                             # not kept, set twice, or made from one already set
                    op['sets'][thing] = value(op, code, thing)
            elif kind in ('Part', 'Calculation'):
                target, _, code = declares.partition(' = ')
                lines, before = op['parts' if kind == 'Part' else 'gives'], [t for t, *_ in op['rows'] if t == target]
                field = 'When'
                if (target == 'result') != (kind == 'Calculation') or (when == 'otherwise') and not before:
                    raise ValueError
                asked = ''
                if when not in ('-', 'otherwise'):
                    tests, word = test(op, when)
                    asked = f"{'el' * bool(before)}if {word.join(tests)}: "
                    op['rows'].append((target, False, word.join(tests).format(*(h[1] for h in op['holes']))))
                field, most = 'Declares', re.fullmatch(r'min\((\w+), (\d+)\)', code)
                if most and most[1] in op['known']:
                    found = hole(op, 'ED', f'min({most[1]}, {most[2]})')
                else:
                    found = value(op, code)
                lines.append(('else: ' if when == 'otherwise' else asked) + f'{target} = {found}')
                op['known'].add(target)
            else:
                field = 'Kind' if kind != 'Transition' else 'When'
                raise ValueError
            for field in ('Positive', 'Adverse twin', 'Invariant twin') if kind != 'Opening' else ():
                run, want = case(row[field])
                examples.append(dict(rule=name, of=scope if kept else run[-1][0], run=run, want=want, field=field))
            if kind == 'Opening':
                continue
            answers = [e['want'] for e in examples[-3:]]
            if kind == 'Given':
                del examples[-3:]
                continue
            field = 'Adverse twin' if answers[0] == answers[1] else 'Invariant twin'
            one, two = (sorted(map(repr, e['run'])) for e in examples[-3:-1])
            if answers[0] == answers[1] or answers[0] != answers[2] or kind == 'Order' and one != two:
                raise ValueError
            field = 'Witness'
            if row[field] != ('sig' if answers[0][0] in ('refuses', *refuse) else 'state' if len(examples[-3]['run']) > 1 + bool(opening) else 'val'):
                raise ValueError
        except (ValueError, SyntaxError, KeyError, AttributeError, TypeError, IndexError):
            unread.append((name, scope, f"{name}, {field}: {row.get(field) or 'missing'}"))
    unread += [('', scope, f'{k} is both an operation and a kept thing') for k in kept if k in ops]
    for name, op in ops.items():
        if not op['gives']:
            unread.append((op['first'], scope, f'{name}: no Calculation row'))
        row = dict(Row=op.pop('moves', ''))
        looped = {line.split(' = ')[0].strip() for line in op['loop']}
        op['takes'] = [next(([g[0] for g, _ in given[c]] for h in op['holes'] for c in given if f'{c}({p})' in h[1]), None)
                       for p in op['params']]                        # an input only an earlier feature reads
        for thing in [k for k in kept if (op['sets'] or looped) and k not in {*op['sets'], *looped}]:    # what no row sets stays
            op['sets'][thing] = hole(op, 'CA', thing)
        op['lines'] = [*op.pop('checks'), *op.pop('parts'), *(f'{k} = {code}' for k, code in op.pop('sets').items()),
                       *op.pop('loop'), *op.pop('gives'), *['return result'] * ('opens' not in op)]
        op.pop('known')
    return dict(ops=ops, joins=joins, orders=orders, examples=examples, open=unread, state={scope: state} if state else {},
                fields=fields, refuse=refuse, given=given, opening=next((n for n, o in ops.items() if 'opens' in o), None),
                owners={*modules, *settled, 'ROOT'})
