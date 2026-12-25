#!/usr/bin/env python3
"""English tests to rows, for a feature whose rules no table settles. This file asks; agents and programs answer.

sentences  Hecate writes the feature's tests as English sentences, expanded and then reduced.
rules      Megistus turns each sentence into the half of a row that says the rule, or says that no row can.
cases      a second Megistus, at the same time and without seeing it, gives each sentence its worked examples.
ask        a program lays the halves together and picks the inputs on which a wrong rule would show.
answers    the second Megistus's place again: it answers those inputs from the sentences alone.
rows       a program freezes the rows both agree on. What they disagree on, or no row can say, is left to English.

next(feature, folder, spec) -> the steps that can run now, [] when done. Steps of one list can run at the same time.
tell(step, feature, folder) -> the text for the agent. It comes after the feature's slice of the spec.
take(step, feature, folder, reply)   keeps the reply, or raises ValueError with what is wrong with it.
perform(frame, tests, paths, active, stop)   the program steps `holes`, `ask` and `rows`, called as mechanical.perform is.

Halves that can't be read or don't agree go back to both writers once, with the input. An operation is in the rows only
if every sentence about it is, so the rows never tell half of an operation. Everything lies in `folder` as one JSON
file for each step: a cut run goes on from there. Nothing here judges the spec.

usage: english.py ask|rows SPEC.md FEATURE FOLDER        english.py holes SPEC.md FOLDER"""
import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.append(os.environ.get('TESTGEN') or next((str(p/'testgen') for p in HERE.parents[1:4] if (p/'testgen/mechanical.py').is_file()), str(HERE)))
import declarants
import holes
import slices

KINDS = ('Kept thing', 'Refusal', 'Part', 'Transition', 'Calculation')
TWINS = dict(positive='Positive', adverse='Adverse twin', invariant='Invariant twin')
HEAD = '| ' + ' | '.join(declarants.FIELDS) + ' |\n' + '|---' * len(declarants.FIELDS) + '|\n'


def load(folder, name, default=None):
    path = Path(folder)/f'{name}.json'
    return json.loads(path.read_text()) if path.exists() else default


def save(folder, name, value):
    path = Path(folder)/f'{name}.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.with_suffix('.part').write_text(json.dumps(value, indent=1, ensure_ascii=False))
    path.with_suffix('.part').replace(path)
    return str(path)


def next(feature, folder, spec=None):
    """The steps that can run now."""
    has = lambda name: (Path(folder)/f'{name}.json').exists()
    if spec and not has('spec'):
        save(folder, 'spec', str(Path(spec).resolve()))
    if has('rows'):
        return []
    if not has('sentences'):
        return ['sentences']
    halves = [s for s in ('rules', 'cases') if not has(s)]
    if halves:
        return halves
    return [s for s in ('ask', 'answers', 'rows') if not has(s)][:1]


# What the agents are told and what they give

SENTENCES = '''Write the tests of the feature `{feature}` as English sentences. The specification is right; do not question it or add to it.

First list everything that its rules and tables ask of these operations. Then reduce: drop a sentence that says nothing
new, and write down each one you dropped, with the reason.

{operations}

Each sentence says exactly one thing that can be seen from outside, in one of these forms:
- what is there at the start: "The store starts empty."
- when an operation refuses, and how: "`put(item)` refuses an item smaller than 1 as `invalid`."
- what an operation answers: "`count()` answers how many items there are."
- what an operation changes: "`put(item)` keeps the item under its id."
An operation that changes something and answers something needs a sentence for each. Name every number and word that the
specification names. If refusals can meet, say in the later sentence which one comes first.
A sentence that is about no single operation has an empty `operation`.

Reply with JSON only:
{{"sentences": [{{"operation": "put", "text": "`put(item)` keeps the item under its id."}}], "dropped": [{{"text": "...", "why": "..."}}]}}
'''
RULES = '''Turn each sentence into the rule it states. Another agent writes worked examples for the same sentences without seeing yours.

{operations}

One sentence gives one rule: `operation` with the names of its inputs, `kind`, `when` and `declares`.

kind          declares                                             when
Kept thing    `items = {{}}`: what is kept between calls, and      `-`; `operation` is `-` too
              what it is at the start
Refusal       `Refusal(code='invalid')`, or `ValueError` where     `item.size < 1`; if a refusal above it comes first,
              the specification says it raises                     `otherwise, item.id in items`
Part          `total = price * count`: a step on the way           `-`, a condition, or `otherwise`
Transition    `items = {{**items, item.id: item}}; last = item.id`   `-`, or `each of count` when it is done count times
Calculation   `result = len(items)`: the answer. `result = None`   `-`, a condition, or `otherwise`
              for an operation that answers nothing
Refusals come first, then parts, transitions and the answer. The answer sees what the transitions left.

Python expressions, with nothing but: the inputs, kept things and parts by name; numbers, text, lists, tables, records with
every field named, such as `Item(id=id, size=1)`; `+ - * // %`, comparisons, `and`, `or`, `not`, `in`, `is None`, `a if c else b`;
`len sum min max any all sorted abs list tuple`; `strip lower upper split join replace startswith endswith get items keys values`;
`x[0]`, `x[1:]`, `[x for x in items if x.size > 1]`; the operations of earlier features{given}.
A condition is comparisons joined by `and`, or by `or`, not both.

A sentence that can't be said this way gets `none` and the reason, for example when it reads a file, waits, or tells a
listener. Never bend a rule to make it fit.

{sentences}
{again}
Reply with JSON only, every sentence once:
{{"rows": [{{"sentence": 1, "operation": "put(item)", "kind": "Refusal", "when": "item.size < 1", "declares": "Refusal(code='invalid')"}}, {{"sentence": 2, "none": "it writes a file"}}]}}
'''
CASES = '''Give each sentence three worked examples. Another agent writes the rule for the same sentences without seeing yours.

{operations}

An example is a run of calls and what the last one answers: `put(Item(id='a', size=2)); count() -> 1`.
- positive: the sentence at work.
- adverse: the nearest change of the input that must come out differently. Its answer differs from the positive one.
- invariant: another input that must come out the same. Its answer equals the positive one.
Every run starts afresh. Write inputs out in full: numbers, text in single quotes, lists, tables, records with every field
named. A refusal is `Refusal(code='invalid')`, or the name of the error where the specification says it raises. Work the answers out from the
sentences, by hand.
{given}
A sentence for which no such run exists gets `none` and the reason.

{sentences}
{again}
Reply with JSON only, every sentence once:
{{"cases": [{{"sentence": 1, "positive": "put(Item(id='a', size=0)) -> Refusal(code='invalid')", "adverse": "put(Item(id='a', size=1)) -> 1", "invariant": "put(Item(id='b', size=0)) -> Refusal(code='invalid')"{given_form}}}, {{"sentence": 2, "none": "..."}}]}}
'''
ANSWERS = '''Work out by hand, from these sentences alone, what each call answers. Every run starts afresh.

{operations}

{sentences}

{questions}

Give one answer for each call of a run, in order. Write it as a value: a number, text in single quotes, a list, a record with its
fields named, `None`, or the name of the error it raises. Where the sentences don't say, answer `?`.

Reply with JSON only, every run once:
{{"answers": [{{"run": 1, "answers": ["1", "Refusal(code='invalid')"]}}]}}
'''


def listed(feature, folder):
    """The operations the sentences are about, and those of earlier features they may use."""
    spec = Path(load(folder, 'spec')).read_text()
    made = holes.settle(spec)
    said = lambda o: f"{o['name']}({', '.join(a + (f': {k}' if k else '') for a, k in o['args'])})" + (f": {o['gives']}" if o['gives'] else '')
    mine = [o for o in made['features'][feature]['operations'] if o['by'] == 'open'] or made['features'][feature]['operations']
    near = [(f, o) for f in made['features'][feature]['reads'] for o in made['features'][f]['operations'] if o['name'] in holes.reads(spec)[feature][f]]
    return made, mine, near, '\n'.join(['Its operations:', *(f'- `{said(o)}`' for o in mine), *(['', 'Operations of earlier features it may call:'] if near else []),
                                        *(f'- `{said(o)}` of {f}' for f, o in near)])


def numbered(folder):
    return 'The sentences:\n' + '\n'.join(f"{i}. {s['text']}" for i, s in enumerate(load(folder, 'sentences')['sentences'], 1))


def tell(step, feature, folder):
    _, _, near, operations = listed(feature, folder)
    if step == 'sentences':
        return SENTENCES.format(feature=feature, operations=operations)
    if step == 'answers':
        runs = ['; '.join(q['calls']) for q in load(folder, 'ask')['questions']]
        return ANSWERS.format(operations=operations, sentences=numbered(folder), questions='The runs:\n' + '\n'.join(f'{i}. `{r}`' for i, r in enumerate(runs, 1)))
    notes, again = load(folder, 'again'), ''
    if notes:
        again = '\nThis was your reply:\n' + json.dumps(load(folder, f'{step}-first'), ensure_ascii=False) + '\n\nWhat is wrong with it. Look at each again and give the whole reply once more:\n' + '\n'.join(
            f'- sentence {n}: {why}' for n, why in notes[step]) + '\n'
    text = dict(rules=RULES, cases=CASES)[step]
    first = near[0][1] if near else None
    return text.format(operations=operations, sentences=numbered(folder), again=again, **(dict(
        given=' by name' if near else ': here there are none') if step == 'rules' else dict(
        given='\nWhere a run needs an answer of an earlier feature, add `given`: the calls and what they answer in this run.\n' if near else '',
        given_form=f''', "given": ["{first['name']}({', '.join("'x'" for _ in first['args'])}) -> ..."]''' if near else '')))


def read(reply):
    """The JSON object in a reply, also when words stand around it."""
    if not isinstance(reply, str):
        return reply
    try:
        return json.loads(reply[reply.index('{'):reply.rindex('}') + 1])
    except ValueError:
        raise ValueError('the reply is not one JSON object') from None


def take(step, feature, folder, reply):
    """Keeps a reply that has the right form. Whether it is right shows later, against the other half."""
    reply, wrong = read(reply), []
    name = dict(sentences='sentences', rules='rows', cases='cases', answers='answers')[step]
    if not isinstance(reply, dict) or not isinstance(reply.get(name), list) or not all(isinstance(r, dict) for r in reply[name]):
        raise ValueError(f'the reply needs a list `{name}`')
    count = len(load(folder, 'sentences', {}).get('sentences', []))
    if step == 'sentences':
        operations = {o['name'] for o in listed(feature, folder)[1]}
        for i, s in enumerate(reply[name], 1):
            text = s['text'] = ' '.join(str(s.get('text', '')).split())
            s['operation'] = str(s.get('operation') or '').partition('(')[0].strip('`- ')
            wrong += [f'sentence {i} has no text'] * (not text) + [f'sentence {i} holds a bar or a dot in the middle of the line'] * ('|' in text or ' • ' in text)
            wrong += [f"sentence {i}: `{s['operation']}` is none of the operations"] * bool(s['operation'] and s['operation'] not in operations)
            s['text'] += '' if text[-1:] in '.!?' else '.'
        texts = [s['text'] for s in reply[name]]
        wrong += ['there is no sentence'] * (not texts) + [f'this stands twice: {t}' for t in sorted({t for t in texts if texts.count(t) > 1})]
    else:
        key, many = ('run', len(load(folder, 'ask')['questions'])) if step == 'answers' else ('sentence', count)
        given = [r.get(key) for r in reply[name]]
        wrong += [f'{key} {n} is missing' for n in range(1, many + 1) if n not in given]
        wrong += [f'{key} {n} is given {given.count(n)} times or does not exist' for n in dict.fromkeys(given) if n not in range(1, many + 1) or given.count(n) > 1]
    if step in ('rules', 'cases'):
        fields = ('operation', 'kind', 'when', 'declares') if step == 'rules' else tuple(TWINS)
        for r in reply[name]:
            if r.get('none'):
                continue
            for f in fields:
                r[f] = ' '.join(str(r.get(f) or ('-' if f in ('when', 'operation') else '')).split()).replace('`', '')
                wrong += [f"sentence {r.get('sentence')}: `{f}` is missing"] * (not r[f]) + [f"sentence {r.get('sentence')}: `{f}` holds a bar"] * ('|' in r[f])
            if step == 'rules' and r['kind'] not in KINDS:
                wrong.append(f"sentence {r.get('sentence')}: the kind is one of {', '.join(KINDS)}")
    if step == 'answers' and not wrong:
        for q, r in zip(load(folder, 'ask')['questions'], sorted(reply[name], key=lambda r: r['run'])):
            if len(r.get('answers') or ()) != len(q['calls']):
                wrong.append(f"run {r['run']} has {len(q['calls'])} calls and needs as many answers")
    if wrong:
        raise ValueError('; '.join(wrong[:12]))
    save(folder, step, reply)


# What the programs do with it

def plain(kind, types):
    """A value to open a feature with, where any will do."""
    what, body = types.get(kind.rstrip('?'), ('', ''))
    if kind.endswith('?'):
        return 'None'
    if what == 'enum':
        return repr(body[0])
    return dict(bool='True', int='1', string="'data'").get(body if what == 'alias' else kind, '()' if kind.endswith('[]') else 'None')


class Sheet:
    """The rows of one feature as they stand: sentence number -> its two halves. `out` says why one is no row."""

    def __init__(self, spec, feature, folder):
        self.spec, self.feature, self.folder = Path(spec).read_text(), feature, Path(folder)
        self.made = holes.settle(self.spec)
        self.sentences = [dict(s, number=i) for i, s in enumerate(load(folder, 'sentences')['sentences'], 1)]
        self.rules = {r['sentence']: r for r in load(folder, 'rules')['rows']}
        self.order = [r['sentence'] for r in load(folder, 'rules')['rows']]
        self.cases = {r['sentence']: r for r in load(folder, 'cases')['cases']}
        self.out, self.orders, self.noted = {}, [], []
        self.classy = bool(self.made['types'])
        for s in self.sentences:
            n = s['number']
            if self.rules[n].get('none'):
                self.out[n] = self.rules[n]['none']
                continue
            call = self.rules[n]['operation'].partition('(')[0]
            if self.cases[n].get('none'):
                self.note(n, 'cases', 'the other agent wrote a rule for it, so it needs its three examples')
            if call != (s['operation'] or '-') and self.rules[n]['kind'] != 'Kept thing':
                self.note(n, 'rules', f"it is about `{s['operation'] or 'no single operation'}`, and the rule is about `{call}`")
        self.close()

    def note(self, n, who, why):
        """A fault: told to one writer or both the first time, the end of this row the second."""
        self.noted.append((n, who, why))
        self.out.setdefault(n, why)

    def close(self):
        """An operation is in the rows only when every sentence about it is."""
        while True:
            lost = {s['operation'] for s in self.sentences if s['number'] in self.out and s['operation']}
            more = [n for s in self.sentences if (n := s['number']) not in self.out and (s['operation'] in lost or any(
                re.search(rf'\b{o}\(', self.cases[n].get(f, '')) for o in lost for f in TWINS))]
            if not more:
                return
            self.out.update({n: 'another sentence about the same operation is no row' if self.sentences[n - 1]['operation'] in lost
                             else 'its examples need an operation that is not in the rows' for n in more})

    def rows(self):
        return [n for n in self.order if n not in self.out]

    def whole(self):
        """Sentences about no single operation that no row can say: they stand in the rows' file, and stay open there."""
        return [s for s in self.sentences if s['number'] in self.out and not s['operation'] and self.rules[s['number']].get('none')]

    def text(self):
        """The rows as the file that is frozen."""
        name, used, rows = self.feature, self.rows(), []
        cell = lambda *c: rows.append('| ' + ' | '.join(c) + ' |')
        start = 'create(); ' if self.classy else ''
        source = lambda n: self.sentences[n - 1]['text']
        extra = ''
        if self.classy:
            types, feature = self.made['types'], self.made['features'][name]
            takes = [f"LaunchOptions({', '.join(f'{f}={plain(k, types)}' for f, k in types['LaunchOptions'][1])})"] if 'LaunchOptions' in types else []
            takes += [self.made['features'][f]['port'] or f for f in feature['takes']]
            cell(f'R{used[0]:02}.0-{name}', '`create()`', 'Opening', '-', f"`create({', '.join(takes)})`", *'-----', source(used[0]))
            shared = declarants.table(self.spec, 'Type', 'Definition')
            port = [r for r in declarants.table(self.spec, 'Port', 'Producer', 'Operations') if r['Producer'] == name]
            lines = ['### Shared types', '']
            if not declarants.contract(self.spec)[2]:
                line = 'Identifiers are nonempty strings.'
                cell(f'R{used[0]:02}.00-{name}', '-', 'Inapplicable', '-', 'the form of an identifier', *'-----', line)
                lines += [line, '']
            lines += ['| Type | Definition |', '|---|---|', *(f"| {r['Type']} | {r['Definition']} |" for r in shared), '', '### Typed ports', '',
                      '| Port | Producer | Consumer | Operations |', '|---|---|---|---|', *(f"| {r['Port']} | {name} | - | {r['Operations']} |" for r in port), '']
            extra = '\n'.join(lines)
        given = {}
        for n in used:                                               # what earlier features answer in the examples
            for g in self.cases[n].get('given') or ():
                given.setdefault(g.partition('(')[0], {}).setdefault(g, n)
        for call, seen in given.items():
            args = ', '.join(f'given{i}' for i in range(len(declarants.case([*seen][0])[0][0]) - 1))
            seen = [*seen.items()]
            for i in range(0, len(seen), 3):
                three = (seen[i:i + 3] * 3)[:3]
                cell(f'R{three[0][1]:02}.{len(rows)}-{name}', f'`{call}({args})`', 'Given', '-', f'`{call}({args})`', *(f'`{g}`' for g, _ in three), 'val', '-', source(three[0][1]))
        refuse = {self.rules[n]['declares'].partition('(')[0] for n in used if self.rules[n]['kind'] == 'Refusal'}
        for n in used:
            half, three = self.rules[n], [start + self.cases[n][f] for f in TWINS]
            try:
                run, want = declarants.case(three[0])
                shows = 'sig' if want[0] in ('refuses', *refuse) else 'state' if len(run) > 1 + self.classy else 'val'
            except (ValueError, SyntaxError, AttributeError, IndexError, KeyError):
                shows = 'val'
            cell(f'R{n:02}.1-{name}', '-' if half['kind'] == 'Kept thing' else f"`{half['operation']}`", half['kind'],
                 half['when'] if half['when'] in ('-', 'otherwise') else f"`{half['when']}`", f"`{half['declares']}`", *(f'`{c}`' for c in three), shows, '-', source(n))
        for n, a, b, one, two, shows in self.orders:
            cell(f'R{n:02}.{len(rows)}-{name}', '-', 'Order', '-', f'`{a}, {b}`', f'`{one}`', f'`{two}`', f'`{one}`', shows, '-', source(n))
        said = [f'R{n:02} • English • {name}. {source(n)}' for n in sorted([*used, *(s['number'] for s in self.whole())])]
        path = Path(self.made['features'][name]['path'].removeprefix('src/'))
        path = path if path.suffix else path/'__init__.py'
        return (f'# Rows of {name}, written from its English tests and frozen\n\n## Rules\n\n' + '\n\n'.join(said) + '\n\n## Rows\n\n' + HEAD + '\n'.join(rows)
                + f'\n\n## Epochs\n\n| Epoch | Module | Contract |\n|---|---|---|\n| {name} | {path} | none ~ the rows above ~ R{used[0]:02} to R{used[-1]:02} |\n\n' + extra)

    def hold(self):
        """Read the rows; whatever can't be read, or does not give its own examples, is noted and taken out, until the rest
        stands. -> the book, or None when no row is left"""
        import mechanical
        import versions
        self.close()
        while self.rows():
            book, before = dict(declarants.read(self.text(), self.feature), name=self.feature), len(self.out)
            mechanical.FIELDS.update(book['fields']), mechanical.REFUSES.update(book['refuse'])
            for row, who, why in book['open']:
                n = int(re.match(r'R?(\d+)', row)[1]) if re.match(r'R?\d', row) else 0
                if why.startswith('no row for: ') and n in [s['number'] for s in self.whole()]:
                    continue
                if ', ' not in why or not n:
                    n = n or self.rows()[0]
                    self.note(n, 'rules', why.removeprefix(f'R{n:02}.1-{self.feature}, '))
                    continue
                field, _, said = why.partition(', ')[2].partition(': ')
                side = 'cases' if field in TWINS.values() or field == 'Witness' else 'rules'
                self.note(n, side, f'{field} can not be read or does not do what it must: {said}')
            if len(self.out) == before:
                right = mechanical.session(versions.module(book, self.feature))
                for e in book['examples']:
                    n = int(e['rule'][1:].partition('.')[0])
                    try:
                        got = right(*e['run'])[-1]
                    except Exception as error:
                        got = ('fails', type(error).__name__)
                    if n not in self.out and got != e['want']:
                        run = '; '.join(map(shown, e['run'][self.classy:]))
                        self.note(n, 'both', f'the rule and the examples do not agree on `{run}`. Work it out again from the sentence')
            if len(self.out) == before:
                return book
            self.close()
        return None

    def ordered(self, book):
        """Rows for two operations that leave something else behind when they change places: a run that shows it."""
        import mechanical
        import versions
        if not book['state']:
            return
        text = versions.module(book, self.feature)
        right, runs = mechanical.session(text), [e['run'] for e in book['examples']]
        steps = {}
        for r in runs:
            for s in r[self.classy:]:
                steps.setdefault(s[0], {})[repr(s)] = s
        last = [s for some in steps.values() for s in [*some.values()][:3]]
        for a, b in combinations([o for o in book['ops'] if o != book['opening']], 2):
            if a not in steps or b not in steps or not mechanical.ordered(text, book, a, b):
                continue
            starts = {repr(r[:i]): r[:i] for r in runs for i in range(self.classy, len(r))}
            found = min(((*pre, x, y, z) for pre in starts.values() for x in steps[a].values() for y in steps[b].values() for z in last
                         if right(*pre, x, y, z)[-1] != right(*pre, y, x, z)[-1]), key=lambda r: (len(r), repr(r)), default=None)
            if found:
                *pre, x, y, z = found
                other, write = (*pre, y, x, z), lambda run: '; '.join(map(shown, run)) + ' -> ' + told(right(*run)[-1])
                n = min(s['number'] for s in self.sentences if s['operation'] == a and s['number'] in self.rows())
                shows = 'sig' if right(*found)[-1][0] in ('refuses', *book['refuse']) else 'state'
                self.orders.append((n, a, b, write(found), write(other), shows))


def shown(step):
    """A step as a row writes it."""
    return f"{step[0]}({', '.join(map(repr, step[1:]))})"


def told(answer):
    name, value = answer
    return value if name == 'refuses' else f"{name}({', '.join(f'{f}={v!r}' for f, v in value)})" if isinstance(value, tuple) and value and all(
        isinstance(v, tuple) and len(v) == 2 and isinstance(v[0], str) for v in value) and name != 'tuple' else repr(value)


def agrees(said, want):
    """Whether the blind answer is the rule's. Of a record only the fields the rows state are compared."""
    try:
        name, value = declarants.case('f() -> ' + said.strip('` '))[1]
    except (ValueError, SyntaxError, AttributeError):
        return False
    if name == want[0] and isinstance(value, tuple) and isinstance(want[1], tuple) and name not in ('tuple', 'refuses'):
        stated = dict(value)
        return all(stated.get(f, v) == v for f, v in want[1])
    return name == want[0] and repr(value) == repr(want[1])


def again(sheet):
    """The first faults go back to both writers, each with what concerns it. -> the notes' path, or None the second time"""
    folder = sheet.folder
    if not sheet.noted or load(folder, 'again') is not None:
        return None
    notes = {side: [(n, why) for n, who, why in sheet.noted if who in (side, 'both')] for side in ('rules', 'cases')}
    for step in ('rules', 'cases'):
        save(folder, f'{step}-first', load(folder, step))
    path = save(folder, 'again', notes)
    for step in ('rules', 'cases', 'ask', 'answers'):
        (folder/f'{step}.json').unlink(missing_ok=True)
    return path


def ask(spec, feature, folder):
    """The two halves laid together, and the runs on which a wrong rule would show. -> the path of what was written"""
    import mechanical
    sheet = Sheet(spec, feature, folder)
    book, questions = sheet.hold(), {}
    path = again(sheet)
    if path:
        return path
    while book:
        sheet.orders = []
        sheet.ordered(book)
        frozen(sheet)
        store = mechanical.opened(sheet.folder/'ast', 'card:' + feature)
        whole = [s['number'] for s in sheet.whole()]
        store['open'] = [o for o in store['open'] if not (o[2].startswith('no row for: ') and int(re.match(r'R?(\d+)', o[0])[1]) in whole)]
        found, before = mechanical.suite(store, 'card:' + feature), len(sheet.out)
        for row, _, why in found['open']:
            if re.match(r'R\d', row):
                sheet.note(int(re.match(r'R(\d+)', row)[1]), 'rules', re.sub(r'R(\d+)\.\d+-\S+', lambda m: f'sentence {int(m[1])}', why))
        path = again(sheet)
        if path:
            return path
        if len(sheet.out) == before:
            break
        book = sheet.hold()
    if book:
        examples = {repr(e['run']) for e in book['examples'] if not any(e['rule'].startswith(f'R{n:02}.') and o for n, *o in sheet.orders)}
        for t in found['tests']:
            runs = zip(t['calls'], (w[1] for w in t['want'])) if t['keeps'] else ((((t['of'], *g),), (w,)) for g, w in zip(t['calls'], t['want']))
            for run, want in runs:
                if repr(tuple(run)) not in examples:
                    questions[repr(run)] = dict(calls=[shown(s) for s in run[sheet.classy:]], want=[repr(w) for w in want[sheet.classy:]],
                                                operations=sorted({s[0] for s in run[sheet.classy:]}))
    return save(folder, 'ask', dict(questions=[*questions.values()], out=sheet.out, orders=sheet.orders)) if questions else (
        save(folder, 'answers', dict(answers=[])), save(folder, 'ask', dict(questions=[], out=sheet.out, orders=sheet.orders)))[1]


def frozen(sheet):
    """The rows as a file, and in a store of their own."""
    path = sheet.folder/'rows'/f'{sheet.feature}.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(sheet.text(), encoding='utf8')
    shutil.rmtree(sheet.folder/'ast', ignore_errors=True)
    slices.admit(path.read_text(encoding='utf8'), sheet.folder/'ast', 'rows')
    return path


def rows(spec, feature, folder):
    """What both halves and the blind answers agree on, frozen. The rest is left to English."""
    sheet, asked = Sheet(spec, feature, folder), load(folder, 'ask')
    sheet.out, sheet.orders, sheet.noted = {int(n): why for n, why in asked['out'].items()}, [], []
    given = {r['run']: r['answers'] for r in load(folder, 'answers')['answers']}
    for i, q in enumerate(asked['questions'], 1):
        for call, said, want in zip(q['calls'], given[i], map(answer, q['want'])):
            if not agrees(said, want):
                name = call.partition('(')[0]
                for s in sheet.sentences:
                    if s['operation'] == name and s['number'] in sheet.rows():
                        sheet.note(s['number'], 'both', f"`{'; '.join(q['calls'])}` does not come out the same from the rule and from the sentences alone, at `{call}`. Work it out again")
                break
    path = again(sheet)
    if path:
        return path
    book, path, store = sheet.hold(), None, None
    if book:
        sheet.ordered(book)
        path, store = frozen(sheet), sheet.folder/'ast'
    english = sheet.made['features'][feature]['language'] != 'python'   # the mechanical Testgen writes Python
    whole = [s['number'] for s in sheet.whole()] if path else []        # these are open in the rows' own file, and owed there
    left = [dict(sentence=s['text'], operation=s['operation'], why=sheet.out.get(s['number'], 'the mechanical Testgen writes Python'))
            for s in sheet.sentences if s['number'] in sheet.out and s['number'] not in whole or english or not path]
    return save(folder, 'rows', dict(rows=path and str(path), store=None if english or not path else str(store), left=left,
                                     sha256=path and hashlib.sha256(path.read_bytes()).hexdigest()))


def answer(text):
    """What `want` holds, read back: it was written with repr."""
    name, value = eval(text, {'__builtins__': {}}, Records())
    return name, value


class Records(dict):
    """`Item(id='a')` in a written answer becomes the record it names."""

    def __missing__(self, name):
        return lambda **fields: declarants.Record(name, **fields)


def perform(frame, tests=None, paths=(), active=lambda kind: None, stop=lambda: False):
    """One program step for the bound runner. A step that fails says so in `error`, and never raises: the feature then goes to
    English Testgen as it is."""
    folder = Path(frame['folder'])
    try:
        folder.mkdir(parents=True, exist_ok=True)
        what = [frame['do'], frame['spec'], *([] if frame['do'] == 'holes' else [frame['feature']]), folder]
        with (folder/'errors.txt').open('w+') as errors, (folder/'told.txt').open('w+') as out:
            work = subprocess.Popen([sys.executable, '-B', __file__, *map(str, what)], stdout=out, stderr=errors, cwd=folder)
            try:
                while work.poll() is None:
                    active('tool')
                    if stop():
                        return dict(value=None, error='it was cut off')
                    time.sleep(.05)
            finally:
                if work.poll() is None:
                    work.kill()
                    work.wait()
            errors.seek(0), out.seek(0)
            if work.returncode:
                return dict(value=None, error=(errors.read().strip() or f'it ended with {work.returncode}')[-600:])
            return dict(value=out.read().strip().split('\n')[-1])
    except Exception as error:
        return dict(value=None, error=f'{type(error).__name__}: {error}'[:600])


if __name__ == '__main__':
    if len(sys.argv) not in (4, 5) or sys.argv[1] not in ('holes', 'ask', 'rows'):
        sys.exit(__doc__)
    if sys.argv[1] == 'holes':
        print(save(sys.argv[3], 'holes', holes.settle(Path(sys.argv[2]).read_text())))
    else:
        print(dict(ask=ask, rows=rows)[sys.argv[1]](*sys.argv[2:5]))
