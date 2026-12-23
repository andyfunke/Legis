"""Admission splits a spec into keyed pieces once; each worker gets only the pieces it reaches.

Plain code, no model call. Reads markdown: rule lines 'R07 • Title • names', table rows, and
prose between them. Relevance comes from table headings (Epoch, Producer, Consumer, Command,
Epochs, Rules, Row) and from names that one piece uses and another defines.

Rule ids may carry a prefix ('TA-R07 • Title • TA-P01 to TA-P03. ...'). In such a spec a bare
R07 or P14 cites another specification: name it with --cite, and only the cited rules and rows
are stored and sent. A prerequisite is an epoch name or its number.

usage: slices.py admit SPEC.md STORE NAMESPACE [--cite OTHER.md]
                                                  split, check and write STORE/index.json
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

RULE = re.compile(r'^((?:[A-Z]{1,4}-)?R\d+) •')
NOTATION = re.compile(r'\bR\d+\b')
LOCAL = re.compile(r'(?<![\w-])[A-Z]{1,4}-R\d+(?![\w-])')
EPOCH_ID = re.compile(r'(?<![\w-])[A-Z]{1,4}-P\d+(?![\w-])')
CITED = re.compile(r'(?<![\w.-])([RP])(\d+)(?:\s+to\s+\1(\d+))?(?![\w-])')
# Sections every worker needs: the shared shapes its neighbours rely on.
SHARED = re.compile(r'\b(wire|storage|interface|schema|format)s?\b', re.I)
# Sections only the whole-product position needs, beside the rules.
WHOLE = re.compile(r'\b(acceptance|invocations?)\b', re.I)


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


def prefixed(pieces):
    return any(p['kind'] == 'rule' and '-' in p['name'] for p in pieces)


def expand(text):
    """'TA-P01 to TA-P03' names every epoch in the range."""
    def every(m):
        width = len(m[2])
        return ' '.join(f'{m[1]}{n:0{width}}' for n in range(int(m[2]), int(m[3]) + 1))
    return re.sub(r'\b([A-Z]{1,4}-P)(\d+)\s+to\s+\1(\d+)', every, text)


def applies(rule):
    """The epochs a rule says it applies to."""
    parts = rule['text'].split('•')
    field = parts[2] if len(parts) > 2 else ''
    return expand(field.split('. ')[0]) if '-' in rule['name'] else field


def following(pieces, i):
    """A rule's own tables and paragraphs: what follows it up to the next rule or heading."""
    found = []
    for k in range(i + 1, len(pieces)):
        p = pieces[k]
        if p['kind'] in ('rule', 'heading') or p.get('columns', [''])[0] == 'Epoch':
            break
        found.append(k)
    return found


def closure(pieces, start):
    """Add what the chosen pieces name: rules, types, commands and named sections."""
    defined = {}
    whole = prefixed(pieces)
    for i, p in enumerate(pieces):
        if p['kind'] == 'rule':
            defined[p['name']] = [i] + (following(pieces, i) if whole else [])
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
        if whole and pieces[i]['kind'] == 'rule':
            queue.extend(following(pieces, i))
        text = expand(pieces[i]['text']) if whole else pieces[i]['text']
        for name, targets in defined.items():
            if mentions(text, name):
                queue.extend(targets)
    return chosen


def select(pieces, epoch):
    """The pieces one epoch reaches."""
    start, whole = [], prefixed(pieces)
    for i, p in enumerate(pieces):
        if p['kind'] == 'rule':
            field = applies(p)
            if mentions(field, epoch) or 'all epochs' in field:
                start.append(i)
        elif whole and (SHARED.search(p['section'].replace('-', ' '))
                        or (p['kind'] == 'text' and mentions(expand(p['text']), epoch))):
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
    if prefixed(pieces):
        start += [i for i, p in enumerate(pieces) if p['kind'] in ('text', 'row')
                  and p.get('columns', [''])[0] != 'Epoch'
                  and any(x.search(p['section'].replace('-', ' ')) for x in (SHARED, WHOLE))]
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
    whole = prefixed(pieces)
    # In a prefixed spec a bare R07 is a citation; only the prefixed ids are its own.
    used = {r for p in pieces for r in (LOCAL if whole else NOTATION).findall(p['text'])}
    groups = {}
    for name in rules | used:
        head, number = name.rsplit('R', 1)
        groups.setdefault(head, []).append(int(number))
    for head, numbers in groups.items():
        found += [f'missing rule {head}R{n:02}' for n in range(min(numbers), max(numbers) + 1)
                  if f'{head}R{n:02}' not in rules]
    for p in pieces:
        if whole and p['kind'] == 'rule':
            field = applies(p)
            named_epochs = EPOCH_ID.findall(field)
            found += [f'{p["name"]} applies to unknown epoch {e}' for e in named_epochs
                      if e not in epochs]
            if not named_epochs and 'all epochs' not in field:
                found.append(f'{p["name"]} applies to no epoch')
    for name, chosen in packets.items():
        if not any(pieces[i]['kind'] == 'rule' for i in chosen):
            found.append(f'{name}: no rule reaches it')
    found += prerequisites(pieces, epochs)[1]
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


def prerequisites(pieces, cards):
    """(edges, problems) from the first field of each epoch's contract."""
    edges, problems, numbered = [], [], {}
    for card in cards:
        tail = re.search(r'P0*(\d+)$', card)
        if tail:
            numbered.setdefault(int(tail[1]), []).append(card)
    for p in pieces:
        contract = next((c for c in p.get('row', []) if ' ~ ' in c), None)
        if not (p['kind'] == 'row' and p['columns'][0] == 'Epoch' and p['row'][0] in cards
                and contract):
            continue
        for name in re.split(r'[,\s]+', contract.split(' ~ ')[0]):
            if name.lower() in ('', '-', 'none', 'and'):
                continue
            short = re.fullmatch(r'P?0*(\d+)', name)
            found = [name] if name in cards else numbered.get(int(short[1]), []) if short else []
            if len(found) == 1:
                edges.append((found[0], p['row'][0]))
            else:
                problems.append(f'{p["row"][0]}: unresolved prerequisite {name}')
    return edges, problems


def citations(text):
    """Every bare R07 or P14, ranges opened out."""
    found = []
    for m in CITED.finditer(text):
        last = int(m[3]) if m[3] else int(m[2])
        found += [f'{m[1]}{n:0{len(m[2])}}' for n in range(int(m[2]), last + 1)]
    return found


def cited_pieces(text, source):
    """name -> the text of that rule or epoch row in the cited specification."""
    other = split(source)
    table = {p['name']: p['text'] for p in other
             if p['kind'] == 'row' and p['columns'][0] == 'Epoch'}
    table.update({p['name']: p['text'] + ''.join(other[k]['text'] for k in following(other, i))
                  for i, p in enumerate(other) if p['kind'] == 'rule'})
    return {name: table.get(name) for name in citations(text)}


def admit(text, directory, namespace, required=None, hashing=None, cite=None):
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
    if prefixed(pieces):
        other = cited_pieces(text, cite) if cite else {n: None for n in citations(text)}
        stored = {name: store.put(namespace + '-cited', 'cited', slug(name), body)
                  for name, body in other.items() if body is not None}
        missing = sorted(set(other) - set(stored))
        if missing:
            index['gaps'].append(
                'unresolved citation ' + ', '.join(missing) if cite else
                'cites ' + ', '.join(missing) + ' and no cited specification was named (--cite)')
        for version in set(re.findall(r'uberspec (\d+\.\d+)', text)):
            if cite and version not in cite.split('\n', 3)[0]:
                index['gaps'].append(f'cites uberspec {version}; the named file is another')
        index['pieces'] = refs + list(stored.values())
        for name, chosen in packets.items():
            wanted = dict.fromkeys(c for i in chosen for c in citations(pieces[i]['text']))
            index['packets'][name] += [stored[c] for c in wanted if c in stored]
        index['cited'] = stored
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
    if not refs:
        raise LookupError(f'empty slice for {name}')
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
    edges, problems = prerequisites(pieces, cards)
    if problems:
        raise ValueError('; '.join(problems))
    return dict(commission=commission, authority=authority, execution=execution, cards=cards,
                crossings=[dict(id=f'{a}:{b}', **{'from': a, 'to': b}) for a, b in edges])


def changed(old, new):
    a, b = load(old)['packets'], load(new)['packets']
    return sorted(name for name in set(a) | set(b) if a.get(name) != b.get(name))


if __name__ == '__main__':
    command, *args = sys.argv[1:] or ['']
    if command == 'admit' and (len(args) == 3 or len(args) == 5 and args[3] == '--cite'):
        cite = Path(args[4]).read_text(encoding='utf-8') if len(args) == 5 else None
        index = admit(Path(args[0]).read_text(encoding='utf-8'), args[1], args[2], cite=cite)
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
