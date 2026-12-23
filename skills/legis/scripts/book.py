"""A keyed book of operators: one line per node, so any piece is found and checked alone.

A line is key@revision, a tab, then the node as compact JSON with sorted keys. Every node has
"kind" and "name"; its key comes from those two and its revision from the line's JSON, both
through keys.py. Lines may be stored or sent joined together; each still checks by itself, and
`keys.py resolve STORE KEY@REVISION` returns any one of them.

usage: book.py build NODES.json STORE NAMESPACE   write STORE/book.txt, index.json, objects/
       book.py check STORE                        recompute every hash, follow every reference
       book.py entry STORE NAME                   an operator or a rule with steps, with ports and edges
       book.py walk STORE KEY@REVISION            follow "transform" nodes back to "piece" nodes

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
from keys import Store, slug

REF = re.compile(r'^[a-z][a-z0-9_-]*:[0-9a-f]{20}@[0-9a-f]{64}$')


def dump(node):
    return json.dumps(node, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def build(nodes, directory, namespace, hashing=None):
    """Plain nodes first, then the ones that name others with "@kind name"."""
    store, refs, lines = Store(directory, hashing), {}, []

    for node in sorted(nodes, key=lambda n: n['kind'] == 'edge'):
        if node['kind'] == 'edge':                  # only an edge names other nodes
            node = dict(node, **{k: refs[node[k].lstrip('@')]
                                 for k in ('from', 'to', 'recipient')})
        label = f"{node['kind']} {node['name']}"
        if label in refs:
            raise ValueError('two nodes called ' + label)
        text = dump(node)
        refs[label] = store.put(namespace, node['kind'], slug(node['name']), text)
        lines.append(f'{refs[label]}\t{text}\n')
    (store.root/'book.txt').write_text(''.join(lines), encoding='utf-8', newline='')
    (store.root/'index.json').write_text(json.dumps(
        dict(namespace=namespace, nodes=refs), indent=1, sort_keys=True))
    return refs


def load(directory):
    """(namespace, {reference: node}, {reference: stored text}) from book.txt."""
    root = Path(directory)
    namespace = json.loads((root/'index.json').read_text())['namespace']
    nodes, texts = {}, {}
    for line in (root/'book.txt').read_text(encoding='utf-8').split('\n'):
        if line:
            reference, _, text = line.partition('\t')
            nodes[reference], texts[reference] = json.loads(text), text
    return namespace, nodes, texts


def check(directory, hashing=None):
    """(faults, gaps). A fault is a hash or reference that does not hold; a gap is a port with
    nobody on the other end."""
    store = Store(directory, hashing)
    namespace, nodes, texts = load(directory)
    faults, gaps = [], []
    for reference, node in nodes.items():
        key = store.hashing.mint(namespace, node['kind'], slug(node['name']))['key']
        if reference != f'{key}@{store.revision(texts[reference])}':
            faults.append('hash mismatch: ' + reference)
            continue
        try:
            if store.get(reference) != texts[reference]:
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
