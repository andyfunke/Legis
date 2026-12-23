"""Admission splits a spec into keyed pieces once; each worker gets only the pieces it reaches.

Plain code, no model call. Reads markdown: rule lines 'R07 • Title • names', table rows, and
prose between them. Relevance comes from table headings (Epoch, Producer, Consumer, Command,
Epochs, Rules, Row) and from names that one piece uses and another defines.

usage: slices.py admit SPEC.md STORE NAMESPACE   split, check and write STORE/index.json
       slices.py packet STORE EPOCH              print one worker's pieces
       slices.py changed OLD_STORE NEW_STORE     epochs whose pieces changed
       slices.py manifest SPEC.md COMMISSION     print the run manifest from the epoch table
Exit 1 when the check finds a gap; nothing should be dispatched then.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from keys import Store, slug, supergit

RULE = re.compile(r'^(R\d+) •')
NOTATION = re.compile(r'\bR\d+\b')


def cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def split(text):
    """Pieces in order. Joining their text gives back the spec exactly."""
    lines = text.splitlines(keepends=True)
    pieces, section, header, i = [], 'preamble', None, 0

    def add(kind, name, body, **more):
        pieces.append(dict(kind=kind, name=name, section=section, text=body, **more))

    counts = {}
    while i < len(lines):
        line, j = lines[i], i + 1
        if line.startswith('#'):
            section, header = slug(line.lstrip('#')), None
            kind, name = 'heading', section
        elif RULE.match(line):
            kind, name, header = 'rule', RULE.match(line)[1], None
        elif line.startswith('|'):
            row = cells(line)
            if header is None:
                header = row
                if j < len(lines) and set(lines[j].strip()) <= set('|-: '):
                    j += 1
                kind, name = 'header', section
            else:
                kind, name = 'row', row[0]
        else:
            header = None
            while (j < len(lines) and lines[j].strip() and lines[j - 1].strip()
                   and not lines[j].startswith(('#', '|')) and not RULE.match(lines[j])):
                j += 1
            counts[section] = counts.get(section, 0) + 1
            kind, name = 'text', f'{section}/{counts[section]}'
        while j < len(lines) and not lines[j].strip():
            j += 1
        add(kind, name, ''.join(lines[i:j]),
            **(dict(columns=header, row=cells(line)) if kind == 'row' else {}))
        i = j
    seen = {}
    for p in pieces:
        identity = (p['kind'], slug(f"{p['section']}/{p['name']}"
                                    if p['kind'] in ('row', 'header') else p['name']))
        seen[identity] = seen.get(identity, 0) + 1
        p['slug'] = identity[1] + (f'.{seen[identity]}' if seen[identity] > 1 else '')
    assert ''.join(p['text'] for p in pieces) == text
    return pieces


def column(piece, *names):
    for name in names:
        for i, c in enumerate(piece.get('columns') or []):
            if c.lower() == name and i < len(piece['row']):
                return piece['row'][i]
    return None


def mentions(text, name):
    return re.search(rf'(?<![\w-]){re.escape(name)}(?![\w-])', text) is not None


def epochs_of(pieces):
    """Names in the first column of the table whose first heading is Epoch and that has a contract."""
    return [p['row'][0] for p in pieces if p['kind'] == 'row' and p['columns'][0] == 'Epoch'
            and any(' ~ ' in c for c in p['row'])]


def closure(pieces, start):
    """Add what the chosen pieces name: rules, types, commands and named sections."""
    defined = {}
    for i, p in enumerate(pieces):
        if p['kind'] == 'rule':
            defined[p['name']] = [i]
        elif p['kind'] == 'row' and p['columns'][0] in ('Type', 'Command', 'Port'):
            defined[p['name']] = [i]
    for i, p in enumerate(pieces):
        if p['kind'] == 'heading':
            title = p['text'].lstrip('#').strip()
            defined[title + ' section'] = [k for k, q in enumerate(pieces)
                                           if q['section'] == p['section']]
    chosen, queue = set(), list(start)
    while queue:
        i = queue.pop()
        if i in chosen:
            continue
        chosen.add(i)
        text = pieces[i]['text']
        for name, targets in defined.items():
            if mentions(text, name):
                queue.extend(targets)
    return chosen


def select(pieces, epoch):
    """The pieces one epoch reaches."""
    start = []
    for i, p in enumerate(pieces):
        if p['kind'] == 'rule':
            applies = p['text'].split('•')[2] if p['text'].count('•') > 1 else ''
            if mentions(applies, epoch) or 'all epochs' in applies:
                start.append(i)
        if p['kind'] != 'row':
            continue
        first, head = p['row'][0], p['columns'][0]
        if (head == 'Epoch' and first == epoch) or (head == 'Row' and first.endswith('-' + epoch)):
            start.append(i)
        elif column(p, 'producer') == epoch or column(p, 'consumer') == epoch:
            start.append(i)
        elif head == 'Frame' and any(mentions(c, epoch) for c in p['row'][1:2]):
            start.append(i)
        else:
            for name in ('registered by', 'invoked by', 'epochs'):
                if mentions(column(p, name) or '', epoch):
                    start.append(i)
                    break
    # The ports of the producers this epoch consumes, and rules its own row lists.
    ports = {column(pieces[i], 'port') for i in start if column(pieces[i], 'consumer') == epoch}
    rules = {r for i in start for r in NOTATION.findall(column(pieces[i], 'rules') or '')}
    for i, p in enumerate(pieces):
        if p['kind'] == 'row' and p['columns'][0] == 'Port' and p['row'][0] in ports:
            start.append(i)
        if p['kind'] == 'rule' and p['name'] in rules:
            start.append(i)
    return closure(pieces, start)


def root(pieces):
    """The whole-product position: every rule and shared contract, not the per-epoch rows."""
    wanted = ('Port', 'Type', 'Consumer', 'Command', 'Quantity')
    start = [i for i, p in enumerate(pieces)
             if p['kind'] == 'rule' or (p['kind'] == 'row' and p['columns'][0] in wanted)]
    return closure(pieces, start)


def with_context(pieces, chosen):
    """A row is unreadable without its section's heading, introduction and table header."""
    sections = {pieces[i]['section'] for i in chosen if pieces[i]['kind'] == 'row'}
    extra = {i for i, p in enumerate(pieces)
             if p['section'] in sections and p['kind'] in ('heading', 'header', 'text')}
    return sorted(chosen | extra)


def gaps(pieces, packets, epochs, required=None):
    """Every reason not to dispatch."""
    found = []
    rules = {p['name'] for p in pieces if p['kind'] == 'rule'}
    used = {r for p in pieces for r in NOTATION.findall(p['text'])}
    numbers = sorted(int(r[1:]) for r in rules | used)
    if numbers:
        found += [f'missing rule R{n:02}' for n in range(numbers[0], numbers[-1] + 1)
                  if f'R{n:02}' not in rules]
    types = {p['name'] for p in pieces if p['kind'] == 'row' and p['columns'][0] == 'Type'}
    named = types | {p['name'] for p in pieces
                     if p['kind'] == 'row' and p['columns'][0] == 'Port'}
    for p in pieces:
        if p['kind'] == 'row' and p['columns'][0] in ('Port', 'Type'):
            body = column(p, 'operations') or column(p, 'definition') or ''
            for name in re.findall(r'(?<![\w.])[A-Z][a-z]+[A-Z]\w*', body):
                if types and name not in named:
                    found.append(f'undefined type {name} in {p["row"][0]}')
        if p['kind'] == 'row' and column(p, 'consumer'):
            ports = {q['row'][0] for q in pieces
                     if q['kind'] == 'row' and q['columns'][0] == 'Port'}
            if column(p, 'port') and column(p, 'port') not in ports:
                found.append(f'undefined port {column(p, "port")}')
    for head in ('Row', 'Port'):
        rows = [p for p in pieces if p['kind'] == 'row' and p['columns'][0] == head]
        for epoch in epochs if rows else []:
            if not any(p['row'][0].endswith('-' + epoch) if head == 'Row'
                       else column(p, 'producer') == epoch for p in rows):
                found.append(f'{epoch}: no {"rubric" if head == "Row" else "port"} row')
    for name in required or []:
        if name not in packets:
            found.append(f'{name}: no epoch row in the specification')
    return sorted(set(found))


def admit(text, directory, namespace, required=None, hashing=None):
    store = Store(directory, hashing)
    pieces = split(text)
    epochs = epochs_of(pieces)
    refs = [store.put(namespace, p['kind'], p['slug'], p['text']) for p in pieces]
    packets = {e: with_context(pieces, select(pieces, e)) for e in epochs}
    packets['ROOT'] = with_context(pieces, root(pieces))
    used = {i for chosen in packets.values() for i in chosen}
    index = dict(namespace=namespace, spec_sha256=store.revision(text), pieces=refs,
                 packets={name: [refs[i] for i in chosen] for name, chosen in packets.items()},
                 unassigned=[refs[i] for i in range(len(refs)) if i not in used],
                 gaps=gaps(pieces, packets, epochs, required))
    if not epochs:
        index['gaps'].append('no epoch table found')
    (store.root/'index.json').write_text(json.dumps(index, indent=1, sort_keys=True))
    return index


def load(directory):
    return json.loads((Path(directory)/'index.json').read_text())


def packet(directory, name, hashing=None):
    """(references, text) for one epoch, every reference resolved and checked."""
    store, index = Store(directory, hashing), load(directory)
    if index['gaps']:
        raise LookupError('specification gaps: ' + '; '.join(index['gaps'][:5]))
    if name not in index['packets']:
        raise LookupError(f'no slice for {name}')
    refs = index['packets'][name]
    return refs, ''.join(store.get(r) for r in refs)


# Sections an operator needs, for Patrons too long to hand over whole. Others get every section
# except convergence recovery, which only horus.intervene runs.
DOCTRINE = {'hecate.enumerate': ('1. Admit a charter', 'Hard rules')}
RECOVERY = 'CC-01.1'


def doctrine(procedure, patron, operator, directory, hashing=None):
    """(references, text): the part of one pinned Patron procedure this operator runs."""
    path = Path(procedure)
    store = Store(directory, hashing)
    text = path.read_text(encoding='utf-8')
    sections = [s for s in re.split(r'(?m)^(?=## )', text) if s]
    wanted = DOCTRINE.get(operator)

    def keep(i, section):
        title = section.split('\n')[0].lstrip('# ').strip()
        if wanted:
            return i == 0 or title.startswith(wanted)
        return operator == 'horus.intervene' or not title.startswith(RECOVERY)

    chosen = [s for i, s in enumerate(sections) if keep(i, s)]
    refs = [store.put(slug(patron), 'doctrine', slug(s.split('\n')[0].lstrip('# ')), s)
            for s in chosen]
    return refs, ''.join(chosen)


def manifest(text, commission, authority='v1', execution='e1'):
    """The run manifest from the epoch table: cards, and an edge per named prerequisite."""
    pieces = split(text)
    cards = epochs_of(pieces)
    edges = []
    for p in pieces:
        contract = next((c for c in p.get('row', []) if ' ~ ' in c), None)
        if p['kind'] == 'row' and p['row'][0] in cards and p['columns'][0] == 'Epoch' and contract:
            before = contract.split(' ~ ')[0]
            edges += [(name, p['row'][0]) for name in re.split(r'[,\s]+', before) if name in cards]
    return dict(commission=commission, authority=authority, execution=execution, cards=cards,
                crossings=[dict(id=f'{a}:{b}', **{'from': a, 'to': b}) for a, b in edges])


def changed(old, new):
    a, b = load(old)['packets'], load(new)['packets']
    return sorted(name for name in set(a) | set(b) if a.get(name) != b.get(name))


if __name__ == '__main__':
    command, *args = sys.argv[1:] or ['']
    if command == 'admit' and len(args) == 3:
        index = admit(Path(args[0]).read_text(encoding='utf-8'), args[1], args[2])
        sizes = {n: len(packet_text) for n, packet_text in
                 ((n, ''.join(Store(args[1]).get(r) for r in refs))
                  for n, refs in index['packets'].items())}
        print(json.dumps(dict(pieces=len(index['pieces']), packet_chars=sizes,
                              unassigned=len(index['unassigned']), gaps=index['gaps']), indent=1))
        sys.exit(1 if index['gaps'] else 0)
    elif command == 'packet' and len(args) == 2:
        sys.stdout.write(packet(*args)[1])
    elif command == 'manifest' and len(args) == 2:
        print(json.dumps(manifest(Path(args[0]).read_text(encoding='utf-8'), args[1]), indent=1))
    elif command == 'changed' and len(args) == 2:
        print('\n'.join(changed(*args)))
    else:
        raise SystemExit(__doc__)
