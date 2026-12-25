"""A keyed book of operators: one line per node, so any piece is found and checked alone.

A line is key@revision, a tab, then the node as compact JSON with sorted keys. Every node has
"kind" and "name". Its key says where it stands: one section for each kind, and an "in" or "out"
under its own operator. Append new nodes, so that no number moves. Its revision is the line's JSON. Lines may be stored or sent joined together; each still checks by itself, and
`keys.py resolve STORE KEY@REVISION` returns any one of them.

usage: book.py build NODES.json STORE NAMESPACE   write STORE/book.txt, index.json, objects/
       book.py check STORE                        recompute every hash, follow every reference
       book.py entry STORE NAME                   an operator or a rule with steps, with ports and edges
       book.py walk STORE KEY@REVISION            follow "transform" nodes back to "piece" nodes

STORE may also be a marked FILE for check, entry and parse. There each entry is
<!-- begin key@revision -->, the node's JSON, <!-- end key -->, and the file states its
namespace once, so entries cut out and joined again in any order still check.

Node kinds read here: op; in and out (with "op", and "outside" naming a party when the value
comes from or goes to something that is not an operator); edge ("from", "to", "recipient",
written as "@kind name" in NODES.json and replaced by that node's reference); transform ("in"
and "out", lists of references); rule with "subject" and "token" (a word or mark written
after the subject; "op" names its operator, or is null when nothing defines it). A rule
with subject "*" repeats the steps written before it, at most "max_rounds" times.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from keys import Store, supergit

BLOCK = re.compile(r'^<!-- begin ([^\s@]+)@([0-9a-f]{64}) -->\n(.*)\n<!-- end \1 -->$', re.M)
NAMESPACE = re.compile(r'^<!-- namespace (\S+) -->$', re.M)
REF = re.compile(r'^[a-z][a-z0-9_-]*:[0-9a-f]{20}@[0-9a-f]{64}$')


def dump(node):
    return json.dumps(node, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def build(nodes, directory, namespace, hashing=None):
    """Plain nodes first, then the ones that name others with "@kind name"."""
    store, refs, lines = Store(directory, hashing), {}, []
    ops = {n['name']: n for n in nodes if n['kind'] == 'op'}

    def place(node):
        port = node['kind'] in ('in', 'out')
        parent = place(ops[node['op']]) if port else store.place(
            store.top(namespace), 'section', node['kind'])
        return store.place(parent, 'piece', f"{node['kind']} {node['name']}" if port else node['name'])

    for node in sorted(nodes, key=lambda n: n['kind'] == 'edge'):
        if node['kind'] == 'edge':                  # only an edge names other nodes
            node = dict(node, **{k: refs[node[k].lstrip('@')]
                                 for k in ('from', 'to', 'recipient')})
        label = f"{node['kind']} {node['name']}"
        if label in refs:
            raise ValueError('two nodes called ' + label)
        text = dump(node)
        refs[label] = store.put(place(node), text)
        lines.append(f'{refs[label]}\t{text}\n')
    (store.root/'book.txt').write_text(''.join(lines), encoding='utf-8', newline='')
    (store.root/'index.json').write_text(json.dumps(
        dict(namespace=namespace, nodes=refs), indent=1, sort_keys=True))
    return refs


def load(directory):
    """(namespace, {reference: node}, {reference: stored text}) from a store or a marked file."""
    root = Path(directory)
    if root.is_file():
        marked = root.read_text(encoding='utf-8')
        blocks = BLOCK.findall(marked)
        if len(blocks) != len(re.findall(r'^<!-- (?:begin|end) ', marked, re.M)) / 2:
            raise ValueError('a begin or end mark has no partner')
        texts = {f'{key}@{revision}': text for key, revision, text in blocks}
        if len(texts) != len(blocks):
            raise ValueError('an entry is marked twice')
        spaces = set(NAMESPACE.findall(marked))
        if len(spaces) != 1:
            raise ValueError('a marked file states one namespace')
        return spaces.pop(), {r: json.loads(t) for r, t in texts.items()}, texts
    namespace = json.loads((root/'index.json').read_text())['namespace']
    nodes, texts = {}, {}
    for line in (root/'book.txt').read_text(encoding='utf-8').split('\n'):
        if line:
            reference, _, text = line.partition('\t')
            nodes[reference], texts[reference] = json.loads(text), text
    return namespace, nodes, texts


def mark(directory, target):
    """Write the store's entries to one file, each between marks that carry its key."""
    namespace, nodes, texts = load(directory)
    group = dict(rule='Grammar', op='Operators', edge='Links', position='Positions')
    sections = {title: [] for title in group.values()}
    for reference, node in nodes.items():
        owner = node['op'] if node['kind'] in ('in', 'out') else node['name']
        key = reference.partition('@')[0]
        sections[group.get(node['kind'], 'Operators')].append(
            (owner if node['kind'] in ('op', 'in', 'out') else '', node['kind'] != 'op',
             f'<!-- begin {reference} -->\n{texts[reference]}\n<!-- end {key} -->\n'))
    out = [f'# Book of operators\n\n<!-- namespace {namespace} -->\n\n'
           'Cut one entry with `book.py cut`, check them all with `book.py check`.\n']
    for title, blocks in sections.items():
        out.append(f'\n## {title}\n\n' + ''.join(block for *_, block in sorted(blocks, key=lambda b: b[:2])))
    Path(target).write_text(''.join(out), encoding='utf-8', newline='')
    return len(nodes)


def cut(path, wanted, hashing=None):
    """The one marked block for a key or key@revision, after recomputing both."""
    hashing = hashing or supergit()
    namespace, nodes, texts = load(path)
    found = [r for r in texts if wanted in (r, r.partition('@')[0])]
    if len(found) != 1:
        raise LookupError('no single entry for ' + wanted)
    reference, node = found[0], nodes[found[0]]
    key, revision = reference.split('@')
    if hashing.position(key)['namespace'] != namespace \
            or revision != hashing.revision(dict(text=texts[reference])):
        raise LookupError('the entry does not match its marks: ' + wanted)
    return f'<!-- begin {reference} -->\n{texts[reference]}\n<!-- end {key} -->\n'


def pages(book, views):
    """{file name: text} for the two views. They name entries by key and copy none of them."""
    _, nodes, _ = load(book)
    views = json.loads(Path(views).read_text(encoding='utf-8'))
    key = {r: f"`{r.partition('@')[0]}`" for r in nodes}
    of = lambda kind: [(r, n) for r, n in nodes.items() if n['kind'] == kind]
    ops = {n['name']: r for r, n in of('op')}
    edges = [n for _, n in of('edge')]
    apart = {item['operator']: item['is'] for item in views['not_patrons']}

    def operator(name, level):
        lines = [f"\n{level} {name} {key[ops[name]]}\n"]
        for kind, side, far, arrow in (('in', 'to', 'from', 'from'), ('out', 'from', 'to', 'to')):
            for reference, node in of(kind):
                if node['op'] != name:
                    continue
                others = [f"{nodes[e[far]]['name']} {key[e[far]]}" for e in edges if e[side] == reference]
                others += node.get('outside', [])
                lines.append(f"- {kind} {node['name'][len(name) + 1:]} {key[reference]} "
                             f"{arrow} {', '.join(others) or 'nobody'}")
        return '\n'.join(lines) + '\n'

    def grammar(prefix):
        found = []
        for reference, node in of('rule'):
            named = {node.get('op'), *node.get('steps', []), *str(node.get('means', '')).split()}
            if any(n in ops and n.split('.')[0] == prefix and n not in apart for n in named if n):
                found.append(f"- {node['name']} {key[reference]}")
        return '\nGrammar that calls it:\n\n' + '\n'.join(sorted(found)) + '\n' if found else ''

    head = 'Names and keys only. Read an entry with `book.py cut book.md KEY`.\n'
    stage = '# Operators by stage\n\n' + head
    for group in views['stages']:
        stage += f"\n## {group['name']}\n" + ''.join(operator(n, '###') for n in group['operators'])
    patron = '# Operators by Patron\n\n' + head
    for item in views['patrons']:
        patron += f"\n## {item['name']}\n\n{item['does']}\n"
        patron += ''.join(operator(n, '###') for g in views['stages'] for n in g['operators']
                          if n.split('.')[0] == item['prefix'] and n not in apart)
        patron += grammar(item['prefix'])
    patron += '\n## Not Patrons\n'
    for name, what in apart.items():
        patron += f'\n{name} is {what}.\n' + operator(name, '###')
    return {'by-stage.md': stage, 'by-patron.md': patron}


def check_views(book, views, directory):
    """Faults: an operator missing or repeated on a page, a key that resolves to nothing, or a
    page that no longer matches the entries."""
    _, nodes, _ = load(book)
    keys_known = {r.partition('@')[0] for r in nodes}
    ops = sorted(n['name'] for n in nodes.values() if n['kind'] == 'op')
    faults = []
    for name, expected in pages(book, views).items():
        path = Path(directory)/name
        text = path.read_text(encoding='utf-8') if path.is_file() else ''
        if text != expected:
            faults.append(name + ' is not what the entries give')
        shown = sorted(re.findall(r'^### (\S+) `', text, re.M))
        if shown != ops:
            odd = sorted({o for o in ops + shown if shown.count(o) != 1 or o not in ops})
            faults.append(f'{name}: not exactly once: {", ".join(odd)}')
        faults += [f'{name}: no entry for {k}' for k in re.findall(r'`([a-z][a-z0-9_-]*:[0-9a-f]{20})`', text)
                   if k not in keys_known]
    return faults


def check(directory, hashing=None):
    """(faults, gaps). A fault is a hash or reference that does not hold; a gap is a port with
    nobody on the other end."""
    store = None if Path(directory).is_file() else Store(directory, hashing)
    hashing = store.hashing if store else hashing or supergit()
    namespace, nodes, texts = load(directory)
    faults, gaps = [], []
    ops = {n['name']: r.split('@')[0] for r, n in nodes.items() if n['kind'] == 'op'}
    held = [r.split('@')[0] for r in nodes]
    for reference, node in nodes.items():
        key, revision = reference.split('@')
        if revision != hashing.revision(dict(text=texts[reference])):
            faults.append('hash mismatch: ' + reference)
            continue
        if held.count(key) > 1 or node['kind'] in ('in', 'out') \
                and hashing.position(key)['parent'] != ops.get(node['op']):
            faults.append('out of place: ' + reference)
        try:
            if store and store.get(reference) != texts[reference]:
                faults.append('stored object differs: ' + reference)
        except LookupError as error:
            faults.append(str(error))
        for value in node.values():
            for item in value if isinstance(value, list) else [value]:
                if isinstance(item, str) and REF.match(item) and item not in nodes:
                    faults.append(f"{node['name']} points at a missing node: {item}")
    ops = {n['name'] for n in nodes.values() if n['kind'] == 'op'}
    joined = {end for n in nodes.values() if n['kind'] == 'edge' for end in (n['from'], n['to'])}
    for reference, node in nodes.items():
        if node['kind'] in ('in', 'out'):
            if node['op'] not in ops:
                faults.append(f"{node['name']} belongs to no operator")
            if reference not in joined and not node.get('outside'):
                gaps.append(('input with no producer: ' if node['kind'] == 'in'
                             else 'output with no recipient: ') + node['name'])
    return faults, sorted(gaps)


def entry(directory, name):
    """The lines for one operator: itself, its ports, and each edge touching them. For a rule
    that names steps: the rule, then those lines for each step."""
    _, nodes, texts = load(directory)
    chosen = [r for r, n in nodes.items() if n['kind'] == 'rule' and n['name'] == name and 'steps' in n]
    for op_name in (nodes[chosen[0]]['steps'] if chosen else [name]):
        ports = [r for r, n in nodes.items() if n['kind'] in ('in', 'out') and n['op'] == op_name]
        ops = [r for r, n in nodes.items() if n['kind'] == 'op' and n['name'] == op_name]
        if not ops:
            raise LookupError('no operator ' + op_name)
        chosen += ops + ports + [r for r, n in nodes.items() if n['kind'] == 'edge'
                                 and {n['from'], n['to']} & set(ports) and r not in chosen]
    return ''.join(f'{r}\t{texts[r]}\n' for r in chosen)


def walk(directory, reference, hashing=None):
    """(steps, breaks) from one output back to the pieces it came from."""
    store = Store(directory, hashing)
    nodes = {}
    for path in (store.root/'objects').iterdir():
        try:
            node = json.loads(path.read_bytes())
        except ValueError:
            continue
        if isinstance(node, dict) and 'in' in node and 'out' in node:
            nodes[path.name] = node
    made = {out: node for node in nodes.values() for out in node['out']}
    pieces = set()
    index = store.root/'pieces.json'
    if index.is_file():
        pieces = set(json.loads(index.read_text()))
    steps, breaks, seen, queue = [], [], set(), [reference]
    while queue:
        current = queue.pop()
        if current in seen or current in pieces:
            continue
        seen.add(current)
        try:
            store.get(current)
        except LookupError as error:
            breaks.append(str(error))
            continue
        if current not in made:
            breaks.append('no transform records how this was made: ' + current)
            continue
        node = made[current]
        steps.append((current, node.get('op'), node.get('step'), node['in']))
        queue.extend(node['in'])
    return steps, breaks


def parse(directory, text):
    """{steps, repeat, undefined} for one short call, read only from the book's rules."""
    rules = [n for n in load(directory)[1].values() if n['kind'] == 'rule' and 'token' in n]
    words = ' '.join(text.split())
    subjects = [r['subject'] for r in rules
                if words == r['subject'] or words.startswith(r['subject'] + ' ')]
    if not subjects:
        raise LookupError('no rule names the subject of: ' + text)
    subject = max(subjects, key=len)
    known = {r['token']: r for r in rules if r['subject'] in (subject, '*')}
    marks = sorted((t for t in known if not t.isalpha() or len(t) == 1), key=len, reverse=True)
    pattern = '|'.join(map(re.escape, marks))
    tokens = []
    for chunk in words[len(subject):].split():
        if pattern and re.fullmatch(f'(?:{pattern})+', chunk):
            tokens += re.findall(pattern, chunk)
        else:
            tokens.append(chunk)
    out = dict(subject=subject, steps=[], repeat=None, undefined=[])
    for item in tokens:
        rule = known.get(item)
        if rule is None:
            out['undefined'].append(item)
        elif rule['subject'] == '*':
            if not out['steps'] or item != tokens[-1]:
                raise ValueError(item + ' closes the steps before it and comes last')
            out['repeat'] = dict(over=list(out['steps']), max_rounds=rule['max_rounds'])
        else:
            out['steps'].append(rule['op'] or 'UNDEFINED:' + item)
            if not rule['op']:
                out['undefined'].append(item)
    return out


if __name__ == '__main__':
    command, *args = sys.argv[1:] or ['']
    if command == 'build' and len(args) == 3:
        refs = build(json.loads(Path(args[0]).read_text(encoding='utf-8')), args[1], args[2])
        print(f'{len(refs)} nodes')
    elif command == 'mark' and len(args) == 2:
        print(f'{mark(*args)} entries')
    elif command == 'cut' and len(args) == 2:
        sys.stdout.write(cut(*args))
    elif command == 'views' and len(args) == 3:
        for name, text in pages(args[0], args[1]).items():
            (Path(args[2])/name).write_text(text, encoding='utf-8', newline='')
    elif command == 'check-views' and len(args) == 3:
        faults = check_views(*args)
        print(json.dumps(dict(faults=faults), indent=1))
        sys.exit(1 if faults else 0)
    elif command == 'check' and len(args) == 1:
        faults, gaps = check(args[0])
        print(json.dumps(dict(nodes=len(load(args[0])[1]), faults=faults, gaps=gaps), indent=1))
        sys.exit(1 if faults else 0)
    elif command == 'entry' and len(args) == 2:
        sys.stdout.write(entry(*args))
    elif command == 'parse' and len(args) == 2:
        print(json.dumps(parse(*args), indent=1))
    elif command == 'walk' and len(args) == 2:
        steps, breaks = walk(*args)
        print(json.dumps(dict(steps=steps, breaks=breaks), indent=1))
        sys.exit(1 if breaks else 0)
    else:
        raise SystemExit(__doc__)
