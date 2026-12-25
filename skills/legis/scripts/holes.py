"""What the rows and the types already settle, and the spots they leave open. No model.

usage: holes.py SPEC.md [ROWS.md]       prints one JSON object; ROWS.md holds rows frozen apart from the spec

features   name -> language, path, port, takes (the features its create(...) is given, in order), reads (those whose
           operations it calls), opens (the call a row says it is opened with, or null), told (the clause that says how it is created,
           when only a model can follow it: then no engine writes the feature), keeps ('row', 'open' or
           'nothing') and its operations in the order of the spec, each with args, gives and `by`:
           row     a row declares it; `rows` names them
           passes  the same operation, by name, arguments and answer, of one feature it is given; `to` names it
           pick    operations it is given that take and answer the same under another name; `choices` names them
           open    nothing settles it
spots      what is left for the model, in the same order, each with
           spot    feature/operation, feature/keeps, or feature/words and a number
           asks    'pick' (one of `choices`), 'rule' (a row, or code where no row can say it), 'code' (the feature is a builder's) or 'keeps'
           gives   the type of the answer
stops      features whose rows can't be read or say more than the rules, with the reason. They are not built.

The spec is taken as it stands. Nothing here judges it.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import declarants
from contracts_gen import parse, split_top

RULE = re.compile(r'(?m)^(?:[A-Z]{1,4}-)?R\d+ • .*$')
ENDINGS = {'.py': 'python', '.ts': 'typescript', '.tsx': 'typescript', '.html': 'html'}


def tick(cell):
    return cell.strip('`')


def operations(cell):
    """`f(a: int, b: Name): Item; g(): void` -> [(name, [(argument, type)], answer)]"""
    found = []
    for part in split_top(tick(cell), ';'):
        name, args, gives = re.fullmatch(r'(\w+)\((.*)\)\s*:\s*(.+)', part).groups()
        found.append((name, [tuple(x.strip() for x in a.split(':', 1)) for a in split_top(args, ',')], gives.strip()))
    return found


def together(text, rows=''):
    """The spec with the frozen rows, which answer for their own sentences and not for the spec's. Rows that only draw have no
    sentences of their own, and the spec's stay."""
    return text + '\n' + rows if not RULE.search(rows) else RULE.sub('', text) + '\n' + rows


def construction(text, names):
    """What sentences say of how a feature is created: ({feature: producers that are not arguments of its create}, {feature: a clause
    only a model can follow}). "from a to b and c ... are not constructor arguments" is read; a create written out in words is not."""
    name = r'(?<![-\w])(' + '|'.join(map(re.escape, sorted(names, key=len, reverse=True))) + r')(?![-\w])'
    away, told = {}, {}
    for clause in [c for rule in RULE.findall(text) for c in re.split(r'[.;]\s+(?=\w)', rule.split(' • ')[-1])] if names else ():
        if re.search(r'\bnot (constructor arguments|arguments of create)\b', clause):
            groups = re.findall(r'\bfrom ' + name + r' to ((?:(?!\bfrom\b).)*)', clause)
            for who, to in groups:
                for n in re.findall(name, to):
                    away.setdefault(n, set()).add(who)
            if not groups:
                told.update(dict.fromkeys(re.findall(name, clause), clause))
        else:
            told.update((n, clause) for n in [*re.findall(name + r' exports `?create\(', clause), *re.findall(r'\barguments? of ' + name, clause)])
    return away, told


def before(text, names):
    """feature -> the features named in the first field of its contract, in that order, without those a sentence takes out."""
    found, (away, _) = {}, construction(text, names)
    for r in declarants.table(text, 'Epoch', 'Contract'):
        first = re.split(r'[,\s]+', r['Contract'].split(' ~ ')[0])
        found[r['Epoch']] = [n for n in first if n in names and n not in away.get(r['Epoch'], ())]
    return found


def features(text):
    """name -> language, path, port and operations, as the tables of the spec say it."""
    paths = {r['Epoch']: r.get('Module') or tick(next((v for k, v in r.items() if 'path' in k.lower()), ''))
             for r in [*declarants.table(text, 'Epoch', 'Module'), *declarants.table(text, 'Epoch', 'Language')]}
    spoken = {r['Epoch']: r['Language'].lower() for r in declarants.table(text, 'Epoch', 'Language')}
    ports = {r['Producer']: r for r in declarants.table(text, 'Port', 'Producer', 'Operations')}
    return {name: dict(language=spoken.get(name) or ENDINGS.get(Path(path).suffix), path=path,
                       port=ports.get(name, {}).get('Port'), given=operations(ports[name]['Operations']) if name in ports else [])
            for name, path in paths.items()}


def reads(text):
    """consumer -> {producer: the operations it may call}"""
    found = {}
    for r in declarants.table(text, 'Consumer', 'Producer', 'Operations used'):
        found.setdefault(r['Consumer'], {}).setdefault(r['Producer'], []).extend(r['Operations used'].split(', '))
    for r in declarants.table(text, 'Port', 'Producer', 'Consumer', 'Operations') if not found else ():
        for who in r['Consumer'].split(', '):
            found.setdefault(who, {}).setdefault(r['Producer'], []).extend(o[0] for o in operations(r['Operations']))
    return found


def settle(text, rows=''):
    """-> dict(types, features, spots, stops)"""
    try:
        types = {n: list(d) for n, d in parse(text)[0].items()}
    except ValueError:                                               # a spec of plain numbers and text has no such table
        types = {}
    made, use, spots, stops, whole = features(text), reads(text), [], [], together(text, rows)
    after, (away, told) = before(text, made), construction(text, made)
    if not made:
        raise ValueError('no table names the features and their language or module')
    ruled = {r['Row'].partition('-')[2] for r in declarants.table(whole, 'Row', 'Kind', 'Declares')}

    ports = {name: feature.pop('given') for name, feature in made.items()}
    for name, feature in made.items():
        given, near = [*ports[name]], {w: ops for w, ops in use.get(name, {}).items() if w not in away.get(name, ())}
        book = declarants.read(whole, name, tuple(near)) if name in ruled else dict(ops={}, open=[], state={}, opening=None)
        said = [w for _, who, w in book['open'] if who]
        words = [w.removeprefix('no row for: ') for w in said if w.startswith('no row for: ')]
        half = {w.removesuffix(': no Calculation row') for w in said if w.endswith(': no Calculation row')}
        why = [w for w in said if not w.startswith('no row for: ') and w.partition(': no Calculation')[0] not in half]
        if why:
            stops.append(dict(feature=name, why=why))
        opens = book['ops'].pop(book['opening'], None)
        done = {o: op for o, op in book['ops'].items() if o not in half}
        listed = {o[0] for o in given}
        given += [(o, [(p, None) for p in op['params']], None) for o, op in done.items() if o not in listed]
        out = []
        for op, args, gives in given:
            here = dict(name=op, args=[list(a) for a in args], gives=gives)
            twins = [[who, o] for who, ops in near.items() if who in made for o, theirs, answer in
                     ports[who] if o in ops and ([t for _, t in theirs], answer) == ([t for _, t in args], gives)
                     and 'Element' not in [t for _, t in args]]      # what draws is no look-alike of another that draws
            same = [t for t in twins if t[1] == op]
            if op in done:
                here.update(by='row', rows=list(dict.fromkeys(
                    done[op]['holes'][int(i)][2] for line in done[op]['lines'] for i in re.findall(r'{(\d+)}', line) if done[op]['holes'][int(i)][2])))
            elif len(same) == 1:
                here.update(by='passes', to=same[0])
            elif twins:
                here.update(by='pick', choices=twins)
            else:
                here.update(by='open')
            out.append(here)
        left, ask = [o for o in out if o['by'] in ('pick', 'open')], 'code' if name in told and not opens else 'rule'
        feature.update(takes=after.get(name, []), reads=[w for w in near if w in made], opens=opens and opens['opens'], told=None if opens else told.get(name), operations=out,
                       keeps='open' if left else 'row' if book['state'] else 'nothing')
        if left:
            spots.append(dict(spot=f'{name}/keeps', asks='keeps', gives=None))
        spots += [dict(spot=f"{name}/{o['name']}", asks='pick' if o['by'] == 'pick' else ask, gives=o['gives'],
                       **({'choices': o['choices']} if o['by'] == 'pick' else {})) for o in left]
        spots += [dict(spot=f'{name}/words/{i}', asks=ask, gives=None, words=w) for i, w in enumerate(words, 1)]
    return dict(types=types, features=made, spots=spots, stops=stops)


if __name__ == '__main__':
    print(json.dumps(settle(*(Path(p).read_text() for p in sys.argv[1:3])), indent=1, ensure_ascii=False))
