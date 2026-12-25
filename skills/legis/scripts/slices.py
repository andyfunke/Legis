"""Genesis: read the spec once, at the start, and fill the run's AST with a keyed node for every
piece, every epoch and every handoff. Every later step looks its slice up by key.

Plain code, no model call. Reads markdown: rule lines 'R07 • Title • names', table rows, and
prose between them. Relevance comes from table headings (Epoch, Producer, Consumer, Command,
Epochs, Rules, Row) and from names that one piece uses and another defines.

Rule ids may carry a prefix ('XX-R07 • Title • XX-P01 to XX-P03. ...'). In such a spec a bare
R07 or P14 cites another specification: name it with --cite, and only the cited rules and rows
are stored and sent. A prerequisite is an epoch name or its number.

usage: slices.py admit SPEC.md AST NAMESPACE [--cite OTHER.md]
                                                  fill AST, which is the run's own SESSION/ast
       slices.py packet AST EPOCH|FROM:TO        print one worker's pieces
       slices.py manifest SPEC.md COMMISSION     print the run manifest from the epoch table
Exit 1 when the check finds a gap; nothing should be dispatched then.
"""
import functools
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


@functools.lru_cache(maxsize=None)
def mentions(text, name):
    return re.search(rf'(?<![\w-]){re.escape(name)}(?![\w-])', text) is not None


def epochs_of(pieces):
    """Names in the first column of the table whose first heading is Epoch and that has a contract."""
    return [p['row'][0] for p in pieces if p['kind'] == 'row' and p['columns'][0] == 'Epoch'
            and any(' ~ ' in c for c in p['row'])]


def prefixed(pieces):
    return any(p['kind'] == 'rule' and '-' in p['name'] for p in pieces)


def expand(text):
    """'XX-P01 to XX-P03' names every epoch in the range."""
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
    """The whole-product position: every rule and shared contract, and the epoch table, which holds
    the order in which the parts are handed to each other. Not the other per-epoch rows."""
    wanted = ('Port', 'Type', 'Consumer', 'Command', 'Quantity')
    start = [i for i, p in enumerate(pieces)      # ROOT's own rows (Row '...-ROOT') are its joins
             if p['kind'] == 'rule' or (p['kind'] == 'row' and (p['columns'][0] in wanted
                                                              or p['columns'][0] == 'Row' and p['row'][0].endswith('-ROOT')))]
    if prefixed(pieces):
        start += [i for i, p in enumerate(pieces) if p['kind'] in ('text', 'row')
                  and p.get('columns', [''])[0] != 'Epoch'
                  and any(x.search(p['section'].replace('-', ' ')) for x in (SHARED, WHOLE))]
    table = {i for i, p in enumerate(pieces) if p['kind'] == 'row' and p['columns'][0] == 'Epoch'}
    return closure(pieces, start) | table       # as it stands: what its rows name is not pulled in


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


def why(pieces, i, epoch):
    """The reason a piece is in an epoch's slice."""
    p = pieces[i]
    if p['kind'] in ('heading', 'header', 'text'):
        return 'surrounds it'
    if p['kind'] == 'rule' and (epoch == 'ROOT' or 'all epochs' in applies(p)):
        return 'rule for all'
    if p['kind'] == 'rule':
        return 'rule names it' if mentions(applies(p), epoch) else 'named by a piece'
    if epoch in (p['row'][0], column(p, 'producer'), column(p, 'consumer')):
        return 'its own row'
    return 'named by a piece'


def handed(pieces, a, b):
    """What the wiring of one handoff reads: both contracts, its port, and the rules for all."""
    rows = [i for i, p in enumerate(pieces) if p['kind'] == 'row']
    uses = [i for i in rows if column(pieces[i], 'producer') == a
            and column(pieces[i], 'consumer') == b]
    ports = {column(pieces[i], 'port') for i in uses}
    ends = {i for i in rows if pieces[i]['columns'][0] == 'Epoch' and pieces[i]['row'][0] in (a, b)}
    start = uses + [i for i in rows if pieces[i]['columns'][0] == 'Port' and (
        pieces[i]['row'][0] in ports or not uses and column(pieces[i], 'producer') == a)]
    start += [i for i, p in enumerate(pieces) if p['kind'] == 'rule' and 'all epochs' in applies(p)]
    return with_context(pieces, closure(pieces, start) | ends)


def admit(text, directory, namespace, required=None, hashing=None, cite=None):
    """Fill the AST from the spec and return its top node. No model is called."""
    store = Store(directory, hashing)
    top, pieces = store.top(namespace), split(text)

    def node(parent, kind, name, body):
        return store.put(store.place(parent, kind, name), json.dumps(body, sort_keys=True))

    def piece(p):
        return node(store.place(top, 'section', p['section']), 'piece',
                    f"{p['kind']} {p['slug']}", p)

    epochs = epochs_of(pieces)
    edges, _ = prerequisites(pieces, epochs)
    refs = [piece(p) for p in pieces]
    packets = {e: with_context(pieces, select(pieces, e)) for e in epochs}
    packets['ROOT'] = with_context(pieces, root(pieces))
    used = {i for chosen in packets.values() for i in chosen}
    found = gaps(pieces, packets, epochs, required)
    cited = {}
    if prefixed(pieces):
        other = cited_pieces(text, cite) if cite else {n: None for n in citations(text)}
        cited = {name: piece(dict(kind='cited', name=name, section='cited', slug=name, text=body))
                 for name, body in other.items() if body is not None}
        missing = sorted(set(other) - set(cited))
        if missing:
            found.append(
                'unresolved citation ' + ', '.join(missing) if cite else
                'cites ' + ', '.join(missing) + ' and no cited specification was named (--cite)')
        for version in set(re.findall(r'uberspec (\d+\.\d+)', text)):
            if cite and version not in cite.split('\n', 3)[0]:
                found.append(f'cites uberspec {version}; the named file is another')
    if not epochs:
        found.append('no epoch table found')

    def reached(chosen, epoch=None):
        """[reference, reason] for each piece, in the order the spec has them."""
        named = dict.fromkeys(c for i in chosen for c in citations(pieces[i]['text']))
        return [[refs[i], why(pieces, i, epoch) if epoch else 'handed over'] for i in chosen] + [
            [cited[c], 'cited'] for c in named if c in cited]

    nodes = {e: node(top, 'epoch', e, dict(
        op='epoch', name=e, pieces=reached(chosen, e), after=[a for a, b in edges if b == e],
        before=[b for a, b in edges if a == e])) for e, chosen in packets.items()}
    nodes.update({f'{a}:{b}': node(top, 'handoff', f'{a}:{b}', dict(
        op='handoff', pieces=reached(handed(pieces, a, b)), **{'from': a, 'to': b}))
        for a, b in edges})
    made = dict(sg='node', op='spec', step='spec', to=None, scope=None, status='settled',
                spec_sha256=store.revision(text), out=refs + list(cited.values()), slices=nodes,
                unassigned=[refs[i] for i in range(len(refs)) if i not in used], gaps=found,
                **{'in': [], 'from': []})
    (store.root/'genesis.json').write_text(json.dumps(store.put(top, json.dumps(made, sort_keys=True))))
    return made


def genesis(directory):
    """The reference of the top node the last admission made, or None."""
    path = Path(directory)/'genesis.json'
    return json.loads(path.read_text()) if path.is_file() else None


def packet(store, name, top=None):
    """(reference, pieces) of one epoch or handoff, every reference resolved and checked."""
    made = json.loads(store.get(top or genesis(store.root)))
    if made['gaps']:
        raise LookupError('specification gaps: ' + '; '.join(made['gaps'][:5]))
    if name not in made['slices']:
        raise LookupError(f'no slice for {name}')
    reference = made['slices'][name]
    found = [dict(json.loads(store.get(r)), key=r)
             for r, _ in json.loads(store.get(reference))['pieces']]
    if not found:
        raise LookupError(f'empty slice for {name}')
    return reference, found


def joined(pieces):
    return ''.join(p['text'] for p in pieces)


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
    refs = [store.put(store.place(store.top(slug(patron)), 'section',
                                  slug(s.split('\n')[0].lstrip('# '))), s) for s in chosen]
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


if __name__ == '__main__':
    command, *args = sys.argv[1:] or ['']
    if command == 'admit' and (len(args) == 3 or len(args) == 5 and args[3] == '--cite'):
        cite = Path(args[4]).read_text(encoding='utf-8') if len(args) == 5 else None
        made = admit(Path(args[0]).read_text(encoding='utf-8'), args[1], args[2], cite=cite)
        store = Store(args[1])
        sizes = {n: sum(len(json.loads(store.get(r))['text'])
                        for r, _ in json.loads(store.get(ref))['pieces'])
                 for n, ref in made['slices'].items()}
        print(json.dumps(dict(pieces=len(made['out']), slice_chars=sizes,
                              unassigned=[json.loads(store.get(r))['text'].strip()[:80]
                                          for r in made['unassigned']], gaps=made['gaps']), indent=1))
        sys.exit(1 if made['gaps'] else 0)
    elif command == 'packet' and len(args) == 2:
        sys.stdout.write(joined(packet(Store(args[0]), args[1])[1]))
    elif command == 'manifest' and len(args) == 2:
        print(json.dumps(manifest(Path(args[0]).read_text(encoding='utf-8'), args[1]), indent=1))
    else:
        raise SystemExit(__doc__)
