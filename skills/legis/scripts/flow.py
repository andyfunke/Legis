"""Canary markers: lay them in product code and remove them exactly. Code only, no model.

A marker is one inserted line (Python) or one inserted span (TypeScript). Outside a test run it
does nothing. Removing every marker gives back the original bytes.

usage: flow.py lay PATH ...            mark product files under each path
       flow.py strip PATH ... [--key K]  remove markers; exit 2 and write nothing if one is damaged
       flow.py scan PATH ...           list the markers on disk
       flow.py counts BOX              each canary of the last run and how often it fired
       flow.py near BOX FEATURE        canaries by distance to a feature
"""
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import keys                                                           # noqa: E402

LIMIT = 8                                                             # canaries per function
SUFFIXES = ('.py', '.ts', '.tsx')
# The header of a marked file. Outside a test run there is no _flow and the calls do nothing;
# a runtime that raises, at import or at a call, is swallowed here.
HEAD = ('try:#~f:head', '    from _flow import _rha_f as _rha_x#~f:head', 'except Exception:#~f:head',
        '    _rha_x = None#~f:head', 'def _rha_f(key):#~f:head', '    try:#~f:head',
        '        _rha_x and _rha_x(key)#~f:head', '    except Exception:#~f:head',
        '        pass#~f:head')
NEWLINE = r'(?:\r\n|\r|\n)'
PY_HEAD = re.compile(''.join(re.escape(line) + NEWLINE for line in HEAD))
PY_MARK = re.compile(r'^[ \t]*_rha_f\("([0-9a-f]{20})"\)#~f:([0-9a-f]{8})$')
TS_MARK = re.compile(r'/\*~f:([0-9a-f]{8})\*/try\{\(globalThis as any\)\.__rha_flow\?\.'
                     r'\("([0-9a-f]{20})"\);\}catch\{\}/\*~f~\*/')
PY_LOOSE = re.compile(r'^[ \t]*_rha_f\(.*#~f:|#~f:head$')
TS_LOOSE = re.compile(r'/\*~f:[^*\n]*\*/.*?/\*~f~\*/')


class Damaged(ValueError):
    """Something looks like a marker and is not the one that was laid."""


def product(path):
    """A file that may carry canaries: code that is not a test and not the harness."""
    path = Path(path)
    name = path.name
    parts = path.parts
    inside = [i for i, part in enumerate(parts[:-1]) if part in ('src', 'source')]
    # A session may itself sit under a folder called tests; judge what is inside the source.
    folders = parts[inside[-1] + 1:-1] if inside else parts[-2:-1] if path.is_absolute() else parts[:-1]
    return (path.suffix in SUFFIXES and 'tests' not in folders
            and not {'node_modules', '__pycache__'} & set(parts)
            and not name.startswith('test') and name != '_flow.py'
            and not name.endswith(('.test.ts', '.test.tsx', '.d.ts')))


def check(key):
    return hashlib.sha256(key.encode()).hexdigest()[:8]


def home_of(key):
    """The file a marker's key belongs to: the key as far as its file's own four digits."""
    groups = re.findall('....', key)
    at = next((i for i, g in enumerate(groups) if g[0] == 'f'), None)
    return None if at is None else ''.join(groups[:at + 1])


def next_under(stem, digit, keys_seen):
    """The next unused number of one kind under a stem."""
    at = len(stem)
    return max((int(k[at + 1:at + 4], 16) for k in keys_seen if k.startswith(stem + digit)),
               default=0) + 1


def lines_of(text):
    """Lines as the parser counts them, each with its ending."""
    return re.findall(r'[^\r\n]*(?:\r\n|\r|\n)|[^\r\n]+$', text)


def ending(line):
    return line[len(line.rstrip('\r\n')):]


# ---------------------------------------------------------------- Python

def python_sites(text):
    """(sites, gaps). A site is where one line may go: before `line`, at its indent."""
    tree = ast.parse(text)
    lines = lines_of(text)
    sites, gaps = [], []

    def start(node):
        return min([node.lineno] + [d.lineno for d in getattr(node, 'decorator_list', [])])

    def add(function, kind, block):
        first = block[0]
        line = start(first)
        before = lines[line - 1]
        own = before.lstrip().startswith('@') if line != first.lineno else \
            not before.encode()[:first.col_offset].strip()
        if not own:
            gaps.append(dict(function=function, kind=kind, line=line, why='one line'))
            return
        sites.append(dict(position=line - 1, line=line, function=function, kind=kind,
                          indent=before[:len(before) - len(before.lstrip())],
                          block=hashlib.sha256(ast.dump(first).encode()).hexdigest()[:16]))

    def walk(function, body):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue                                              # visited on its own
            if isinstance(node, ast.If):
                add(function, 'arm', node.body)
                walk(function, node.body)
                chained = len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If) \
                    and lines[node.orelse[0].lineno - 1].lstrip().startswith('elif')
                if node.orelse and not chained:
                    add(function, 'arm', node.orelse)
                walk(function, node.orelse)
            elif isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
                add(function, 'loop', node.body)
                walk(function, node.body + node.orelse)
            elif isinstance(node, ast.Match):
                for case in node.cases:
                    add(function, 'arm', case.body)
                    walk(function, case.body)
            else:
                for field in ('body', 'orelse', 'finalbody'):
                    walk(function, getattr(node, field, []))
                for handler in getattr(node, 'handlers', []):
                    add(function, 'arm', handler.body)
                    walk(function, handler.body)

    def visit(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = prefix + child.name
                body = child.body
                if ast.get_docstring(child, clean=False) is not None:
                    body = body[1:]
                if body:
                    add(name, 'enter', body)
                    walk(name, body)
                else:
                    gaps.append(dict(function=name, kind='enter', line=child.lineno,
                                     why='docstring only'))
                visit(child, name + '.')
            elif isinstance(child, ast.ClassDef):
                visit(child, prefix + child.name + '.')
            else:
                visit(child, prefix)

    visit(tree, '')
    return sorted(sites, key=lambda s: s['position']), gaps


def head_line(text):
    """Index of the line the header goes before: after the docstring and __future__ imports."""
    for number, node in enumerate(ast.parse(text).body):
        docstring = number == 0 and isinstance(node, ast.Expr) \
            and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)
        future = isinstance(node, ast.ImportFrom) and node.module == '__future__'
        if not docstring and not future:
            return min([node.lineno] + [d.lineno for d in getattr(node, 'decorator_list', [])]) - 1
    return 0


# ---------------------------------------------------------------- TypeScript

def typescript_sites(text, suffix):
    done = subprocess.run(['node', str(HERE/'ts_nodes.mjs'), 'sites', suffix], input=text.encode(),
                          capture_output=True)
    if done.returncode:
        raise RuntimeError('TypeScript parser failed (set TYPESCRIPT): '
                           + done.stderr.decode(errors='replace')[-400:])
    found = json.loads(done.stdout)
    if found['errors']:
        raise SyntaxError(found['errors'][0])
    return sorted(found['sites'], key=lambda s: s['position']), found['gaps']


# ---------------------------------------------------------------- lay, remove, read

def read(text, suffix):
    """(original text, [(key, position in the original, line in this text)]). Exact."""
    bom = '\ufeff' if text.startswith('\ufeff') else ''
    body = text[len(bom):]
    found = []
    if suffix == '.py':
        head = PY_HEAD.search(body)
        kept = []
        number = 0
        rest = body[:head.start()] + body[head.end():] if head else body
        skipped = len(HEAD) if head else 0
        head_at = len(lines_of(body[:head.start()])) if head else None
        for line in lines_of(rest):
            mark = PY_MARK.match(line.rstrip('\r\n'))
            number += 1
            if mark and ending(line):
                if mark[2] != check(mark[1]):
                    raise Damaged(f'marker {mark[1]} does not match its check')
                shown = number + (skipped if head_at is not None and number > head_at else 0)
                found.append((mark[1], len(kept), shown))
            else:
                if '~f:' in line and '_rha_f' in line:
                    raise Damaged('a marker line was changed: ' + line.strip()[:80])
                kept.append(line)
        return bom + ''.join(kept), found
    out, last, length = [], 0, 0
    for mark in TS_MARK.finditer(body):
        if mark[1] != check(mark[2]):
            raise Damaged(f'marker {mark[2]} does not match its check')
        piece = body[last:mark.start()]
        out.append(piece)
        length += len(piece)
        found.append((mark[2], length + len(bom), body.count('\n', 0, mark.start()) + 1))
        last = mark.end()
    out.append(body[last:])
    original = bom + ''.join(out)
    if '~f:' in ''.join(out) and '__rha_flow' in ''.join(out):
        raise Damaged('a marker span was changed')
    return original, found


def strip(text, suffix, only=None):
    """The text without its markers, byte for byte as before. `only` keeps every other key."""
    original, found = read(text, suffix)
    if only is None:
        return original
    kept = [(k, p, n) for k, p, n in found if k not in only]
    return original if not kept else place(original, suffix, kept)


def clean(text, suffix):
    """Loose removal of anything marker shaped, for a file a worker has just edited."""
    if suffix == '.py':
        return ''.join(line for line in lines_of(text) if not PY_LOOSE.search(line.rstrip('\r\n')))
    return TS_LOOSE.sub('', text)


def place(original, suffix, marks):
    """Put markers [(key, position, _)] into unmarked text."""
    if not marks:
        return original
    bom = '\ufeff' if original.startswith('\ufeff') else ''
    body = original[len(bom):]
    if suffix != '.py':
        out = original
        for key, position, _ in sorted(marks, key=lambda m: -m[1]):
            span = (f'/*~f:{check(key)}*/try{{(globalThis as any).__rha_flow?.("{key}");}}'
                    'catch{}/*~f~*/')
            out = out[:position] + span + out[position:]
        return out
    lines = lines_of(body)

    def newline(at):
        for i in (at, at - 1):
            if 0 <= i < len(lines) and ending(lines[i]):
                return ending(lines[i])
        return '\n'
    inserts = {}
    head = head_line(body)
    inserts.setdefault(head, []).append(''.join(line + newline(head) for line in HEAD))
    for key, position, _ in marks:
        line = lines[position]
        indent = line[:len(line) - len(line.lstrip())]
        inserts.setdefault(position, []).append(
            f'{indent}_rha_f("{key}")#~f:{check(key)}{newline(position)}')
    for position in sorted(inserts, reverse=True):
        lines[position:position] = inserts[position]
    return bom + ''.join(lines)


def lay(text, suffix, home=None, named=None):
    """(marked text, placements, gaps). Laying twice gives the same text.

    `home` is the hex of the file's own key without its trailing zeros; a marker's key is that,
    its function and its number there. A marker that came from another file or function gets a key
    here. `named` gives keys by (function, kind, number), for a file whose markers were just
    rewritten. Without `home` the file keeps the one its markers name."""
    try:
        original, found = read(text, suffix)
    except Damaged:
        original, found = clean(text, suffix), []
    keep = {position: key for key, position, _ in found}
    seen = [k for k in [*keep.values(), *(named or {}).values()] if k]
    home = home or next((h for h in map(home_of, seen) if h), None)
    bom = '\ufeff' if original.startswith('\ufeff') else ''
    body = original[len(bom):]

    def refused(why):
        return text, [], [dict(function=None, kind=None, line=1, why=why)]
    if '_rha_f' in body or '__rha_flow' in body or '~f:' in body:
        return refused('name taken')
    try:
        if suffix == '.py':
            sites, gaps = python_sites(body)
        else:
            sites, gaps = typescript_sites(original, suffix)
    except (SyntaxError, ValueError):
        return refused('does not parse')
    if not home:
        return refused('no key for this file')
    chosen, counts, per, functions, taken = [], {}, {}, {}, set()
    for site in sites:
        function = site['function']
        per[function] = per.get(function, 0) + 1
        if per[function] > LIMIT:
            gaps.append(dict(function=function, kind=site['kind'], line=site['line'], why='limit'))
            continue
        chosen.append(site)
        which = (function, site['kind'])
        counts[which] = counts.get(which, 0) + 1
        for old in (keep.get(site['position']), (named or {}).get((*which, counts[which]))):
            stem = old and old[:len(home) + 4]
            if old and old not in taken and stem[:-3] == home + 'd' and functions.get(
                    function, stem if stem not in functions.values() else None) == stem:
                functions[function] = stem
                site['key'] = old
                taken.add(old)
                break
    for site in chosen:
        if 'key' not in site:
            used = [*seen, *taken]
            stem = functions.setdefault(site['function'],
                                        f"{home}d{next_under(home, 'd', used):03x}")
            site['key'] = f"{stem}c{next_under(stem, 'c', used):03x}".ljust(20, '0')
            taken.add(site['key'])
    out = place(original, suffix, [(s['key'], s['position'], None) for s in chosen])
    try:
        if suffix == '.py':
            ast.parse(out.lstrip('\ufeff'))
        else:
            typescript_sites(out, suffix)
    except (SyntaxError, ValueError):
        return refused('lay failed')
    lines = {key: line for key, _, line in read(out, suffix)[1]}
    placements = [dict(key=s['key'], line=lines[s['key']], function=s['function'], kind=s['kind'],
                       block=s['block']) for s in chosen]
    return out, placements, gaps


def load(path):
    return Path(path).read_bytes().decode('utf-8')


def save(path, text):
    """Replace a file in one step, keeping its mode."""
    path = Path(path)
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix='.flow-')
    with os.fdopen(handle, 'wb') as out:
        out.write(text.encode('utf-8'))
    os.chmod(temp, path.stat().st_mode & 0o7777)
    os.replace(temp, path)


def relay(path, home=None, named=None):
    """Lay a file again after a worker wrote it, keeping the keys of the markers still in it."""
    path = Path(path)
    try:
        text = load(path)
    except UnicodeDecodeError:
        return [], [dict(function=None, kind=None, line=1, why='not utf-8')]
    out, placements, gaps = lay(text, path.suffix, home, named)
    if out != text:
        save(path, out)
    return [dict(p, file=str(path)) for p in placements], gaps


def files_under(roots):
    for root in map(Path, roots):
        if root.is_file():
            yield root, root.name
        for path in sorted(root.rglob('*')) if root.is_dir() else []:
            if path.is_file() and product(path.relative_to(root)):
                yield path, path.relative_to(root).as_posix()


def scan(roots):
    """Every marker on disk, with the function and kind it marks."""
    found = []
    for path, name in files_under(roots):
        if path.suffix not in SUFFIXES:
            continue
        try:
            original, marks = read(load(path), path.suffix)
            if not marks:
                continue
            sites = python_sites(original.lstrip('\ufeff'))[0] if path.suffix == '.py' \
                else typescript_sites(original, path.suffix)[0]
        except (Damaged, SyntaxError, UnicodeDecodeError) as error:
            found.append(dict(key=None, file=str(path), name=name, why=str(error)[:200]))
            continue
        at = {s['position']: s for s in sites}
        for key, position, line in marks:
            site = at.get(position, {})
            found.append(dict(key=key, file=str(path), name=name, line=line,
                              function=site.get('function'), kind=site.get('kind'),
                              block=site.get('block')))
    return found


def numbered(path):
    """(function, kind, number) -> key for the markers now in one file."""
    counts, found = {}, {}
    for mark in scan([path]):
        which = (mark.get('function'), mark.get('kind'))
        counts[which] = counts.get(which, 0) + 1
        found[(*which, counts[which])] = mark['key']
    return found


# ---------------------------------------------------------------- the canary box
#
# BOX/box.json              run number, last green paths, reds still open
# BOX/runs/NNNN/*.log       firings of the last full pass, one file per feature
# BOX/runs/NNNN/run.json    placements, paths, the traversal graph, the old table's rows, counts
# BOX/old/canary.sqlite     the old canary table
# BOX/study.jsonl           which graph had named what was repaired

def read_json(path, default):
    return json.loads(path.read_text()) if path.is_file() else default


def open_run(box):
    """A new run folder. Test logs go here."""
    box = Path(box)
    state = read_json(box/'box.json', dict(version=1, runs=0, green={}, open={}))
    state['runs'] += 1
    folder = box/'runs'/f"{state['runs']:04d}"
    folder.mkdir(parents=True, exist_ok=True)
    (box/'box.json').write_text(json.dumps(state))
    return folder


def log_of(folder, feature):
    # Names that slug alike, such as "Foo Bar" and "foo-bar", must not share a log.
    mark = hashlib.sha256(feature.encode()).hexdigest()[:8]
    return Path(folder)/f'{keys.slug(feature)}-{mark}.log'


def last_run(box):
    runs = sorted(Path(box).glob('runs/*/run.json'))
    if not runs:
        raise LookupError(f'no run recorded in {box}')
    return json.loads(runs[-1].read_text())


def placements_of(plan):
    """key -> placement. A canary's column is the feature whose own source folder holds it."""
    found, seen, bare, shared = {}, set(), [], set()
    for feature in sorted(plan['features'], key=lambda f: f['name'] == 'ROOT'):
        own = Path(feature['source'][-1]).resolve()
        if own in seen or not own.is_dir():
            continue
        seen.add(own)
        marked = set()
        for mark in scan([own]):
            marked.add(mark['file'])
            if mark['key'] in found and found[mark['key']]['path'] != mark['file']:
                shared.add(mark['key'])
            if mark['key'] and mark['key'] not in found:
                found[mark['key']] = dict(column=feature['name'], file=mark['name'], path=mark['file'],
                                          line=mark['line'], function=mark['function'],
                                          kind=mark['kind'], block=mark['block'])
        bare += [str(p) for p, _ in files_under([own]) if str(p) not in marked
                 and p.suffix in SUFFIXES
                 and re.search(r'\bdef |\bfunction\b|=>|\) *\{', p.read_text(errors='replace'))]
    return found, bare, sorted(shared)


def fingerprints(plan):
    """'column:file::function' -> fingerprint of the code without its markers."""
    import spot_heal
    found = {}
    for feature in plan['features']:
        own = Path(feature['source'][-1])
        if own.is_dir():
            source = spot_heal.Source(own, [])
            for file, held in source.files.items():
                for node in held['nodes']:
                    name = f"{feature['name']}:{file}::{node.get('qualified', node['name'])}"
                    found.setdefault(name, node['fingerprint'])
    return found


def function_of(mark):
    return f"{mark['column']}:{mark['file']}::{mark['function']}"


def paths_of(folder, plan):
    """'feature/test' -> keys in firing order, and whether any log was cut short."""
    paths, truncated = {}, False
    for feature in plan['features']:
        log = log_of(folder, feature['name'])
        for line in log.read_text(errors='replace').splitlines() if log.is_file() else []:
            parts = line.split('\t')
            if len(parts) == 4:
                paths.setdefault(f"{feature['name']}/{parts[2]}", []).append(parts[3])
            truncated = truncated or line == 'truncated'
    return paths, truncated


def spec_line(spec, column):
    """'file:line' of the column's row in the spec's Epoch table, found by parsing, not search."""
    import slices
    before = 0
    for piece in slices.split(Path(spec).read_text(encoding='utf-8')):
        if piece['kind'] == 'row' and piece['columns'][0] == 'Epoch' and piece['name'] == column:
            return f'{spec}:{before + 1}'
        before += piece['text'].count('\n')
    return None


def duties(spec, column):
    """The rules that say they apply to this column. All are equally near."""
    import slices
    return [p['name'] for p in slices.split(Path(spec).read_text(encoding='utf-8'))
            if p['kind'] == 'rule' and slices.mentions(slices.applies(p), column)]


def spoken(path, marks):
    steps = []
    for key in path:
        mark = marks.get(key)
        name = f"{mark['function']}:{mark['kind']}" if mark else 'unknown'
        if steps and steps[-1][0] == name:
            steps[-1][1] += 1
        else:
            steps.append([name, 1])
    return ', '.join(name if count == 1 else f'{name} ×{count}' for name, count in steps)


def old_table(box, paths, tests, state):
    """The old canary table, fed the same firings. It expects the path of the last green run."""
    where = Path(os.environ.get('CANARY') or HERE.parents[1]/'canary/scripts/canary.py')
    if not where.is_file():
        return 'not available', []
    import importlib.util
    spec = importlib.util.spec_from_file_location('canary', where)
    canary = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(canary)
    registry = canary.Canary(box/'old', 'flow', 'report')
    rows = []
    for test in tests:
        record = state['green'].get(test, dict(expected=[], ever=[]))
        expected, seen = record['expected'], list(dict.fromkeys(paths.get(test, [])))
        for key in record['ever']:
            registry.declare(test, key, site='flow',
                             guard='applicable' if key in expected else 'excluded')
        with registry.transaction() as db:
            attempt = 1 + db.execute('SELECT COUNT(*) FROM attempts WHERE consumer=?',
                                     (test,)).fetchone()[0]
        registry.register_attempt(test, attempt, {k: canary.digest(k.encode()) for k in expected})
        for key in seen:
            registry.observe_read(test, key, attempt, key.encode(), site='flow')
        rows.append((test, attempt))
    attempts = dict(rows)
    found = [[r['consumer'], r['producer'], r['disposition']] for r in registry.matrix()
             if attempts.get(r['consumer']) == r['attempt'] and r['disposition'] != 'excluded']
    return 'ok', found


def study(box, state, tests, paths, marks, old, functions):
    """A graph is credited when it had named what was then repaired."""
    for test, status in tests.items():
        opened = state['open'].get(test)
        if status == 'red' and not opened:
            named = {function_of(marks[k]) for k in paths.get(test, []) if k in marks}
            off = {function_of(marks[k]) for t, k, said in old
                   if t == test and said in ('missing', 'unexpected') and k in marks}
            state['open'][test] = dict(traversal=sorted(named), old=sorted(off),
                                       functions=functions)
        elif status == 'green' and opened:
            was = opened['functions']
            repaired = {f for f in set(was) | set(functions) if was.get(f) != functions.get(f)}
            if repaired:
                entry = {graph: dict(credited=int(bool(repaired & set(opened[graph]))),
                                     named=len(opened[graph])) for graph in ('traversal', 'old')}
                with (box/'study.jsonl').open('a') as out:
                    out.write(json.dumps(dict(entry, test=test)) + '\n')
            del state['open'][test]
    lines = (box/'study.jsonl').read_text().splitlines() if (box/'study.jsonl').is_file() else []
    entries = [json.loads(line) for line in lines]
    return dict(faults=len(entries), **{graph: {field: sum(e[graph][field] for e in entries)
                                                for field in ('credited', 'named')}
                                        for graph in ('traversal', 'old')})


def record(folder, plan, rows, changed_tests=0):
    """Write the run into the box and give each test row its path. Judges nothing."""
    folder = Path(folder)
    box = folder.parent.parent
    state = read_json(box/'box.json', dict(version=1, runs=0, green={}, open={}))
    previous = sorted(p for p in box.glob('runs/*/run.json') if p.parent != folder)
    previous = json.loads(previous[-1].read_text()) if previous else None
    marks, bare, shared = placements_of(plan)
    paths, truncated = paths_of(folder, plan)
    tests = {f"{r['feature']}/{r['test']}": r['status'] for r in rows if r['test'] != 'wiring'}
    laid = set(marks)
    fired = {k for path in paths.values() for k in path} & laid
    newly = quiet = None
    if previous:
        before_laid, before_fired = set(previous['canaries']), set(previous['fired'])
        newly = sorted((fired & before_laid) - before_fired)
        quiet = sorted((before_fired & laid) - fired)
    functions = fingerprints(plan)
    status, old = old_table(box, paths, sorted(tests), state)
    totals = study(box, state, tests, paths, marks, old, functions)
    for test, result in tests.items():
        if result == 'green':
            path = list(dict.fromkeys(paths.get(test, [])))
            ever = state['green'].get(test, {}).get('ever', [])
            state['green'][test] = dict(expected=path, ever=list(dict.fromkeys(ever + path)))
    graph = {}
    for path in paths.values():
        for pair in zip(path, path[1:]):
            graph[pair] = graph.get(pair, 0) + 1
    specs = {f['name']: f.get('spec') for f in plan['features']}
    for row in rows:
        path = paths.get(f"{row['feature']}/{row['test']}", [])
        if row['test'] == 'wiring' or not (path or row['status'] == 'red'):
            continue
        last = next((dict(marks[k], key=k) for k in reversed(path) if k in marks), None)
        spec = specs.get(last['column'] if last else row['feature'])
        column = last['column'] if last else row['feature']
        readable = spec and Path(spec).is_file()
        row['flow'] = dict(path=spoken(path, marks), keys=path[-50:], last=last,
                           spec=spec_line(spec, column) if readable else None,
                           duties=duties(spec, column) if readable else [])
    counts = dict(laid=len(laid), fired=len(fired), never_fired=len(laid - fired),
                  newly_firing=None if newly is None else len(newly),
                  gone_quiet=None if quiet is None else len(quiet),
                  red=sum(r['status'] == 'red' for r in rows),
                  not_run=sum(r['status'] == 'not_run' for r in rows),
                  changed_tests=changed_tests)
    summary = dict(counts=counts, study=totals, old_table=status, box=str(box), run=folder.name,
                   newly_firing=newly or [], gone_quiet=quiet or [], truncated=truncated,
                   files_without_canaries=bare, shared_keys=shared,
                   not_recorded=[f['name'] for f in plan['features']
                                 if any((Path(s)/'_flow.py').is_file() for s in f['source'])])
    edges = [list(e) for e in plan.get('edges', [])]
    (folder/'run.json').write_text(json.dumps(dict(
        canaries=marks, paths=paths, fired=sorted(fired), edges=edges,
        columns=[f['name'] for f in plan['features']], old=old, functions=functions,
        graph=[[a, b, n] for (a, b), n in sorted(graph.items())], counts=counts), indent=1))
    (box/'box.json').write_text(json.dumps(state))
    return summary


def page(summary, rows):
    """The report's section, as lines."""
    lines = ['', '## Canary flow', '']
    if 'error' in summary:
        return lines + ['NOT RECORDED: ' + summary['error']]
    counts = summary['counts']
    if not counts['laid']:
        lines += ['**CANARIES LAID: 0** (product code ran with no canary in it)', '']
    words = dict(laid='laid', fired='fired', never_fired='never fired',
                 newly_firing='newly firing', gone_quiet='gone quiet', red='red',
                 not_run='not run', changed_tests='changed tests')
    lines.append(' · '.join(f"{word} {'first run' if counts[k] is None else counts[k]}"
                            for k, word in words.items()))
    bare = summary['files_without_canaries']
    if bare:
        lines += ['', f'Files with functions and no canary ({len(bare)}): ' + ', '.join(bare[:10])]
    if summary['not_recorded']:
        lines += ['', 'Not recorded, the product has its own _flow.py: '
                  + ', '.join(summary['not_recorded'])]
    shared = summary['shared_keys']
    if shared:
        lines += ['', f'Keys found in more than one file ({len(shared)}): their counts are merged.']
    if summary['truncated']:
        lines += ['', 'A firing log reached its limit and was cut.']
    if summary['old_table'] != 'ok':
        lines += ['', 'Old canary table: ' + summary['old_table']]
    totals = summary['study']
    if totals['faults']:
        lines += ['', f"Study: traversal credited {totals['traversal']['credited']} of "
                      f"{totals['faults']} faults, named {totals['traversal']['named']} functions; "
                      f"old table credited {totals['old']['credited']} of {totals['faults']}, "
                      f"named {totals['old']['named']} functions"]
    green = [r for r in rows if r['status'] == 'green' and r.get('flow', {}).get('path')]
    if green:
        lines += ['', 'Paths of green tests' + (f' (40 of {len(green)})' if len(green) > 40 else '')
                  + ':', '']
        lines += [f"- {r['feature']}/{r['test']}: {r['flow']['path']}" for r in green[:40]]
    for row in rows:
        if row['status'] != 'red' or 'flow' not in row:
            continue
        found = row['flow']
        lines += ['', f"### {row['feature']}/{row['test']} (red)"]
        if not found['last']:
            lines.append('- silent: no canary fired in this test')
            continue
        last = found['last']
        lines += [f"- Path: {found['path']}",
                  f"- Last canary: {last['key']} {last['function']} {last['kind']}, "
                  f"{last['file']}:{last['line']}",
                  f"- Spec: {found['spec'] or 'no spec row found'}; duties: "
                  + (', '.join(found['duties']) or 'none')]
    return lines


def counts(box):
    """Every canary of the last run and how often it fired."""
    run = last_run(box)
    times = {}
    for path in run['paths'].values():
        for key in path:
            times[key] = times.get(key, 0) + 1
    return [dict(mark, key=key, fired=times.get(key, 0))
            for key, mark in sorted(run['canaries'].items(),
                                    key=lambda i: (i[1]['column'], i[1]['file'], i[1]['line']))]


def near(box, feature):
    """Canaries by distance to a feature: 0 is its own column, 1 a column wired to it."""
    run = last_run(box)
    distance, frontier = {feature: 0}, [feature]
    while frontier:
        here = frontier.pop(0)
        for a, b in run['edges']:
            for other in ([b] if a == here else []) + ([a] if b == here else []):
                if other not in distance:
                    distance[other] = distance[here] + 1
                    frontier.append(other)
    return sorted((dict(c, distance=distance[c['column']]) for c in counts(box)
                   if c['column'] in distance), key=lambda c: c['distance'])


def main(argv):
    command, args = (argv[:1] or [''])[0], argv[1:]
    only = None
    if '--key' in args:
        at = args.index('--key')
        only, args = {args[at + 1]}, args[:at] + args[at + 2:]
    if command == 'lay' and args:
        laid, gaps = 0, []
        used = [m['key'] for m in scan(args) if m['key']]
        for path, _ in files_under(args):
            placements, found = relay(path)
            if any(g['why'] == 'no key for this file' for g in found):
                placements, found = relay(path, f"f{next_under('', 'f', used):03x}")
            used += [p['key'] for p in placements]
            laid += len(placements)
            gaps += [dict(g, file=str(path)) for g in found]
        print(json.dumps(dict(laid=laid, gaps=gaps)))
        return 0
    if command == 'strip' and args:
        status = 0
        for path, _ in files_under(args):
            if path.suffix not in SUFFIXES:
                continue
            try:
                text = load(path)
                out = strip(text, path.suffix, only)
            except (Damaged, UnicodeDecodeError) as error:
                print(f'{path}: not changed: {error}', file=sys.stderr)
                status = 2
                continue
            if out != text:
                save(path, out)
        return status
    if command == 'counts' and len(args) == 1:
        print(json.dumps(counts(args[0]), indent=1))
        return 0
    if command == 'near' and len(args) == 2:
        print(json.dumps(near(*args), indent=1))
        return 0
    if command == 'scan' and args:
        print(json.dumps(scan(args), indent=1))
        return 0
    sys.exit(__doc__)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
