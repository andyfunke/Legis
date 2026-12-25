"""Run every feature's tests, the wiring checks and the root suite; write one report.

Plain code, no model. Every row that is not green is placed: the function and the feature or the
handoff that owns it, so the right healer gets it.

usage: report.py PLAN.json --out DIR [--only NAME,NAME] [--jobs N] [--freeze] [--tombstones DIR]

--only runs those features and their handoffs and prints where the rows are; the full report and
its history stay as they are. It is how one repair is tried.
--freeze only records the hash of every test file in DIR/frozen.json; run it once the tests are
written and before any code. Without that file the first report takes it and says so.

A fault is listed for every red, every test missing from the run and every test file that no
longer matches its frozen hash, with the hash key, who changed it and the step. "Who" comes from
PLAN "edits": [{"file": PATH, "by": NAME, "step": STEP}] and from PLAN "changes", the tests another
author rewrote after a ruling; otherwise it reads "unrecorded".

PLAN.json: {"features": [{"name": NAME, "tests": DIR, "source": [DIR, ...],
            "modules": ["pkg/x.py"], "after": [NAME], "spec": SLICE_FILE, "keys": [KEY], "workspace": DIR, "born": BORN_REPORT_JSON}],
            "edges": [[FROM, TO]], "advisories": [...],
            "changes": [{"feature", "test", "file", "author", "reason"}]}
"born" is optional: the gate record Horus kept for the feature (testgen.py). A test that is not
ADMITTED there is 'unmarked', is listed as a fault and keeps the report from being green. A sentence of
the English suite with no admitted test is listed as open, by its number and words, and is not green.
The root suite is a feature too (name it ROOT). `source` is overlaid in order, the feature's own
folder last. Each edge is checked by importing both ends' modules together.
"workspace" is optional: its contents are laid in the temporary root beside source/ (src/ for
TypeScript) and tests/, for files the tests read from the folder above them. It is never healed.

A row's "offender" is {"key": "file::function" or null, "epoch": NAME or null, "edge": [FROM, TO] or
null}. A red whose error names no product line is run once more under a trace: "trail" lists the
functions the test entered, the last one last, and that one is its place. With no owner by code,
epoch and edge stay null and Ariadne rules.

Tombstones (tombstone.py): every case is challenged by every full report, and a case is opened for
every red, so before any repair. The run is green only if every armed case is clear. They are kept
in --tombstones, else $TOMBSTONES, else PLAN "tombstones", else DIR/tombstones. Give a later run of
the same product the same folder; git ignores its contents.

A test is green, red, hollow (passes with its module blanked) or not_run (missing, skipped or not
loaded). Exit 0 only when every row is green, else 2.
"""
import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_suite                                                      # noqa: E402
import locate                                                         # noqa: E402
import tombstone                                                      # noqa: E402

SKIP = shutil.ignore_patterns('__pycache__', 'node_modules')
TIMEOUT = 120


def overlay(sources, target):
    target.mkdir(parents=True, exist_ok=True)
    for source in sources:
        if Path(source).is_dir():
            shutil.copytree(source, target, dirs_exist_ok=True, ignore=SKIP)


def declared(tests):
    """test id -> file, read from the test sources, so a test that never ran is still listed."""
    found, root = {}, Path(tests)
    for path in sorted(root.rglob('*')) if root.is_dir() else []:
        rel = path.relative_to(root)
        if path.name.startswith('test') and path.suffix == '.py':
            module = '.'.join(rel.with_suffix('').parts)
            try:
                tree = ast.parse(path.read_text(encoding='utf-8'))
            except (SyntaxError, ValueError):
                found[module] = path
                continue
            for node in tree.body:
                if isinstance(node, ast.ClassDef):
                    for method in node.body:
                        if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                                and method.name.startswith('test'):
                            found[f'{module}.{node.name}.{method.name}'] = path
        elif path.name.endswith('.test.ts'):
            for name in re.findall(r'\b(?:test|it)\(\s*[\'"`](.+?)[\'"`]',
                                   path.read_text(encoding='utf-8')):
                found[name] = path
    return found


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def product_files(plan):
    """Every source and test file the report ran."""
    found = set()
    for feature in plan['features']:
        for root in list(feature['source']) + [feature['tests']]:
            found |= {str(p.resolve()) for p in Path(root).rglob('*')
                      if p.is_file() and '__pycache__' not in p.parts and 'node_modules' not in p.parts}
    return sorted(found)


def key(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16] if path else None


def place(case, work, feature):
    """The innermost frame in the product, else in the tests."""
    for name, line in reversed(case.get('frames') or []):
        parts = Path(name).parts                      # the runner's own copy of the source
        for i, part in reversed(list(enumerate(parts))):
            if part in ('source', 'src') and (work/Path(*parts[i + 1:])).is_file():
                return Path(*parts[i + 1:]).as_posix(), line
    for name, line in reversed(case.get('frames') or []):
        if Path(name).name.startswith('test') or '.test.' in name:
            return Path(name).name, line
    return None, None


def trace(row, work, tests, space):
    """A red whose error names no product line: the functions the test entered, last one last."""
    trail = tombstone.reached(work, tests, row['test'], space)
    if not trail:
        return
    row['trail'] = [key.removeprefix('src/') for key in trail]
    if not trail[-1].split('::')[0].endswith('.py'):
        return                                        # coverage keeps no order, so no last one
    file, name = row['trail'][-1].split('::')
    line = next((n['line'] for n in locate.python_nodes((work/file).read_text(encoding='utf-8'))
                 if n['name'] == name), None)
    row.update(file=file, line=line)


def check(feature):
    """One row per test of one feature. No model."""
    name, tests = feature['name'], feature['tests']
    known = declared(tests)

    def row(test, status, path=None, error=None, file=None, line=None):
        return dict(feature=name, test=test, status=status, error=error, file=file, line=line,
                    key=f'{name}/{test}@{key(path)}', spec_keys=feature.get('keys', []))

    if not known:
        return [row('(no test)', 'not_run', error='no test found in ' + str(tests))]
    with tempfile.TemporaryDirectory() as temp:
        work = (Path(temp)/'src').resolve()
        overlay(feature['source'], work)
        missing = [m for m in feature['modules'] if not (work/m).is_file()]
        if missing or not feature['modules']:
            why = 'no module written: ' + ', '.join(missing) if missing else 'no module named'
            return [row(t, 'not_run', p, why) for t, p in known.items()]
        space = feature.get('workspace')
        normal = run_suite.run(tests, work, feature['modules'], timeout=TIMEOUT, workspace=space)
        try:
            blank = run_suite.run(tests, work, feature['modules'], blank=True, timeout=TIMEOUT,
                                  workspace=space)
        except (SyntaxError, ValueError) as error:
            blank = []
            if not any(c['result'] == 'failed' for c in normal):
                return [row(t, 'not_run', p, f'blank check failed: {error}')
                        for t, p in known.items()]
        hollow = not any(c['result'] == 'failed' for c in blank)
        rows, seen, broken = [], set(), {}
        for case in normal:
            if case['id'].startswith('unittest.loader.'):
                broken[case['id'].split('.', 3)[-1]] = case.get('error')
                continue
            seen.add(case['id'])
            status = dict(passed='hollow' if hollow else 'green', failed='red',
                          skipped='not_run')[case['result']]
            file, line = place(case, work, feature)
            error = case.get('error') or dict(
                hollow='passes with its module blanked', not_run='skipped').get(status)
            rows.append(row(case['id'], status, known.get(case['id']), error, file, line))
            if status == 'red' and not (file and (work/file).is_file()):
                trace(rows[-1], work, tests, space)
    for test, path in known.items():
        if test not in seen:
            why = next((e for m, e in broken.items() if test == m or test.startswith(m + '.')),
                       None)
            rows.append(row(test, 'not_run', path, why or 'did not run'))
    return rows


def place_all(plan, rows):
    """Give every row that is not green its owner: the function, and the feature or the handoff."""
    own = {f['name']: Path(f['source'][-1]) for f in plan['features']
           if f['name'] != 'ROOT' and f['source']}

    def owner(file):
        return next((name for name, folder in own.items() if (folder/file).is_file()), None)
    for row in rows:
        if row['status'] == 'green':
            continue
        found = row['offender'] = dict(key=None, epoch=None, edge=None)
        if row['test'] == 'wiring':
            found['edge'] = row['ends']
        elif row['status'] == 'red':
            file = row['file'] if row['file'] and owner(row['file']) else None
            if file:
                path = own[owner(file)]/file
                read = locate.python_nodes(path.read_text(encoding='utf-8')) if path.suffix == '.py' \
                    else locate.node_tool('outline', str(path))['nodes']
                inside = [n for n in read if n['line'] <= (row['line'] or 0) <= n['endLine']]
                found.update(epoch=owner(file), key=file + ('::' + min(
                    inside, key=lambda n: n['endLine'] - n['line'])['name'] if inside else ''))
            else:                       # no order was kept: one epoch entered, or the suite's own
                entered = {owner(k.split('::')[0]) for k in row.get('trail') or []} - {None}
                own_suite = row['feature'] if row['feature'] in own else None
                found['epoch'] = entered.pop() if len(entered) == 1 else own_suite
        elif row['status'] == 'not_run' and row['feature'] in own and row.get('born') != 'open' \
                and 'no module written' in (row['error'] or ''):
            found['epoch'] = row['feature']
    return rows


def dotted(module):
    return module[:-3].replace('/', '.').removesuffix('.__init__')


def wiring(edge, features):
    """Both ends of a crossing import together."""
    ends = [features[n] for n in edge]
    name = '-'.join(edge)
    row = dict(feature=name, test='wiring', status='green', error=None, file=None, line=None,
               key=None, spec_keys=[], ends=list(edge))
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)/'src'
        for feature in ends:
            overlay(feature['source'], work)
        modules = [m for f in ends for m in f['modules'] if m.endswith('.py')]
        missing = [m for m in modules if not (work/m).is_file()]
        if missing:
            return dict(row, status='not_run', error='no module written: ' + ', '.join(missing))
        typed = [m for f in ends for m in f['modules'] if m.endswith(('.ts', '.tsx'))]
        missing = [m for m in typed if not (work/m).is_file()]
        if missing or not modules + typed:
            why = 'no module written: ' + ', '.join(missing) if missing else 'no module named'
            return dict(row, status='not_run', error=why)
        commands = [f'"{sys.executable}" -B -c "import ' + ', '.join(map(dotted, modules)) + '"'] \
            if modules else []
        if typed:
            (work/'package.json').write_text('{"type": "module"}')
            commands.append('node --experimental-strip-types --no-warnings --input-type=module -e "'
                            + ''.join(f"await import('./{m}');" for m in typed) + '"')
        for command in commands:
            code, out, err = locate.command(command, work, timeout=TIMEOUT)
            if code:
                return dict(row, status='red', error=(out + err).strip()[-600:])
    return row


def attach_born(plan, rows, only=None):
    """Each row of a feature whose plan names a gate record says what its mark is. A test that was
    not admitted is 'unmarked': the report cannot be green with one. A sentence no admitted test
    lowers gets a row of its own. Features without a "born" key are untouched. No test is run here."""
    marks = {}
    for feature in plan['features']:
        if feature.get('born') and (only is None or feature['name'] in only):
            found = json.loads(Path(feature['born']).read_text())
            marks[feature['name']] = {m['test']: m for m in found['marks']}
            rows += [dict(feature=feature['name'], test=f"{s['number']} {s['title']}", status='not_run',
                          error='open sentence: no admitted test. ' + '; '.join(s['why']), file=None,
                          line=None, key=f"{feature['name']}/{s['number']}@{s['case'][:16]}",
                          spec_keys=feature.get('keys', []), born='open') for s in found['open']]
    for row in rows:
        if row['feature'] in marks and row['test'] != 'wiring' and row.get('born') != 'open':
            mark = marks[row['feature']].get(row['test'])
            row['born'] = 'ADMITTED' if mark and mark['verdict'] == 'ADMITTED' else 'unmarked'
    return rows


def run_all(plan, jobs, only=None):
    features = {f['name']: f for f in plan['features']}
    chosen = [f for f in plan['features'] if only is None or f['name'] in only]
    edges = [e for e in plan.get('edges', []) if only is None or set(e) & set(only)]
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows = [r for found in pool.map(check, chosen) for r in found]
        rows += list(pool.map(lambda e: wiring(e, features), edges))
    return rows


def test_files(plan):
    """'feature/relative path' -> (path, hash) of every file under a tests folder."""
    found = {}
    for feature in plan['features']:
        root = Path(feature['tests'])
        for path in sorted(root.rglob('*')) if root.is_dir() else []:
            if path.is_file() and '__pycache__' not in path.parts:
                found[f"{feature['name']}/{path.relative_to(root).as_posix()}"] = (path, key(path))
    return found


def freeze(plan, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    frozen = {name: digest for name, (_, digest) in test_files(plan).items()}
    (out/'frozen.json').write_text(json.dumps(frozen, indent=1, sort_keys=True))
    return frozen


def faults(plan, rows, changes, author):
    """The faults: reds, tests missing from the run, and changed frozen test files."""
    found = {}
    for row in rows:
        if row.get('born') == 'unmarked':
            found[('unmarked', row['feature'], row['test'])] = dict(
                kind='unmarked', feature=row['feature'], test=row['test'], key=row['key'],
                by=author, step='central report', error='turned back by the born filters, or not known to them', cleared=False)
    for row in rows:
        if row['status'] in ('red', 'not_run'):
            kind = 'red' if row['status'] == 'red' else 'missing'
            found.setdefault((kind, row['feature'], row['test']), dict(
                kind=kind, feature=row['feature'], test=row['test'], key=row['key'],
                by=author, step='central report', error=row['error'],
                cleared=False))
    files, frozen = test_files(plan), plan['frozen']
    edits = {str(Path(e['file']).resolve()): e for e in plan.get('edits', [])}
    taken = {f"{c['feature']}/{c['file']}": c for c in changes}
    for name in sorted(set(files) | set(frozen)):
        path, digest = files.get(name, (None, None))
        if digest == frozen.get(name):
            continue
        feature, file = name.split('/', 1)
        edit = edits.get(str(path.resolve())) if path else None
        fix = taken.get(name)
        found['changed', feature, file] = dict(
            kind='changed', feature=feature, test=file, key=f'{name}@{digest}',
            was=frozen.get(name), now=digest, cleared=False,
            by=fix['author'] if fix else edit['by'] if edit else 'unrecorded',
            step='report correction' if fix else edit['step'] if edit else 'unrecorded')
    return list(found.values())


def graves(plan, out, options, record):
    """The tombstone book, or None with the reason it cannot be used."""
    where = tombstone.home(plan, out, getattr(options, 'tombstones', None))
    try:
        book = tombstone.Book(where)
        book.cases()
    except (LookupError, OSError, tombstone.Broken) as error:
        record['graves'] = dict(home=str(where), error=str(error),
                                kept=(where/'log.jsonl').exists())
        return None
    record['graves'] = dict(home=str(where), error=None, kept=True)
    return book


def lost_from(book, anchor):
    """Whether cases an earlier run recorded are gone. Asked before this run writes anything."""
    return bool(anchor and anchor['count']) and not (book and book.holds(anchor))


def bury(book, plan, rows, record):
    """Open a case for every red before the first patch touches anything."""
    features = {f['name']: f for f in plan['features']}
    for row in rows:
        if row['status'] == 'red' and row['feature'] in features:
            ident, why = book.born(features[row['feature']], row['test'], rows)
            record['born'].append(dict(feature=row['feature'], test=row['test'], case=ident,
                                       why=why))


def settle_cases(book, record):
    """Drop a case whose test was itself wrong and was rewritten by another author."""
    for ident, case in book.cases().items():
        for c in record['changes']:
            if (c['feature'], c['test']) == (case['defect']['feature'], case['defect']['test']) \
                    and case['state'] == 'pending':
                book.withdraw(ident, 'test corrected: ' + c['reason'])


def unguarded(previous, rows, results):
    """Red last time, green now, and no case: fixed where no one could freeze the fault."""
    now = {(r['feature'], r['test']): r['status'] for r in rows}
    known = {(r['feature'], r['test']) for r in results}
    return [dict(feature=r['feature'], test=r['test']) for r in (previous or {}).get('rows', [])
            if r['status'] == 'red' and r['test'] != 'wiring'
            and now.get((r['feature'], r['test'])) == 'green'
            and (r['feature'], r['test']) not in known]


def grave_faults(seen, last):
    """A tombstone that recurred, collided or could not be shown clear is a fault."""
    now = {r['case']: r for r in last}
    found = {}
    for r in seen + last:
        if r['state'] not in tombstone.ARMED or r['verdict'] == 'clear':
            continue
        found[r['case'], r['verdict']] = dict(
            kind=r['verdict'], feature=r['feature'], test=r['test'], key=r['record'], by='tombstone',
            step='tombstone challenge', error=r['why'], was=None,
            now=None if r['verdict'] in ('blocked', 'unverified') else 'red',
            cleared=now.get(r['case'], {}).get('verdict') == 'clear')
    return list(found.values())


def page(report):
    lines = ['# Test report', '', ' · '.join(f'{k} {v}' for k, v in report['summary'].items()), '',
             '| Feature | Test | Status | Where | Error |', '|---|---|---|---|---|']
    order = dict(red=0, hollow=1, not_run=2, green=3)
    for r in sorted(report['rows'], key=lambda r: (order[r['status']], r['feature'], r['test'])):
        where = f"{r['file']}:{r['line']}" if r['file'] else ''
        error = (r['error'] or '').strip().splitlines()[-1:] or ['']
        lines.append(f"| {r['feature']} | {r['test']} | {r['status']} | {where} | "
                     f"{error[0][:160].replace('|', '/')} |")
    if report['faults']:
        lines += ['', f"## Faults ({len(report['faults'])})", '',
                  '| Kind | Feature | Test or file | Key | By | Step | Cleared |',
                  '|---|---|---|---|---|---|---|']
        lines += [f"| {c['kind']} | {c['feature']} | {c['test']} | {c['key']} | {c['by']} | "
                  f"{c['step']} | {'yes' if c['cleared'] else 'no'} |" for c in report['faults']]
    if report.get('graves'):
        lines += ['', '## Tombstones', '', 'Kept in ' + report['graves']['home']]
        if report['graves']['error']:
            lines += ['', 'NOT CHECKED: ' + report['graves']['error']]
    if report.get('tombstones'):
        lines += ['', '| Case | State | Exposed | Wrong effect absent | Right effect received | '
                      'Verdict | Why |', '|---|---|---|---|---|---|---|']
        lines += [f"| {t['case']} | {t['state']} | {t['exposed']} | {t['forbidden_absent']} | "
                  f"{t['effect_received']} | {t['verdict']} | "
                  + ' '.join((t['why'] or '; '.join(t['missing'])).split())[:160].replace('|', '/')
                  + ' |' for t in report['tombstones']]
    for title, items in (('Test corrections', report['changes']),
                         ('Advisories', report['advisories']),
                         ('Fixed with no tombstone', report.get('unguarded'))):
        if items:
            lines += ['', '## ' + title, '']
            lines += ['- ' + json.dumps(i)[:600] for i in items]
    text = '\n'.join(lines) + '\n'
    if report.get('audits'):
        import audit                                  # Ariadne's records stay in the one report
        text += audit.block(report['audits'])
    return text


def report(plan, out, options):
    record = dict(changes=plan.get('changes') or [], born=[])
    out = Path(out)
    previous = None
    if (out/'report.json').is_file():                    # an earlier pass stays on record
        previous = json.loads((out/'report.json').read_text())
        history = out/'history'
        history.mkdir(exist_ok=True)
        (history/f"report-{len(list(history.glob('*.json'))) + 1:03d}.json").write_bytes(
            (out/'report.json').read_bytes())
    baseline = out/'frozen.json'
    taken_now = not baseline.is_file()
    frozen = freeze(plan, out) if taken_now else json.loads(baseline.read_text())
    plan = dict(plan, frozen=frozen)
    rows = run_all(plan, options.jobs)
    out.mkdir(parents=True, exist_ok=True)
    book = graves(plan, out, options, record)
    anchor = (previous or {}).get('tombstone_log')
    lost = lost_from(book, anchor)
    before = []
    if book:
        settle_cases(book, record)
        before = book.challenge(plan, rows)              # a recurrence is seen first
        bury(book, plan, rows, record)
    place_all(plan, attach_born(plan, rows))
    summary = {s: sum(r['status'] == s for r in rows)
               for s in ('green', 'red', 'hollow', 'not_run')}
    if any('born' in r for r in rows):
        summary['unmarked'] = sum(r.get('born') == 'unmarked' for r in rows)
        summary['open'] = sum(r.get('born') == 'open' for r in rows)
    result = dict(rows=rows, summary=summary, green=bool(rows) and summary['green'] == len(rows)
                  and not summary.get('unmarked'),
                  advisories=plan.get('advisories', []), **record)
    graves_now = result['graves']
    after = []
    if book:
        after = book.challenge(plan, rows)
        result['tombstone_log'] = book.anchor()
    if anchor and (lost or not book):
        result['tombstone_log'] = anchor                 # keep asking for what was there
    result['tombstones'] = after
    result['unguarded'] = unguarded(previous, rows, after)
    result['faults'] = faults(plan, rows, record['changes'], options.author) \
        + grave_faults(before, after)
    if lost:
        result['faults'].append(dict(
            kind='lost', feature='ROOT', test='tombstones', key=str(anchor['head']), by='unrecorded',
            step='central report', error='cases recorded by an earlier run are gone from '
            + graves_now['home'], was=None, now=None, cleared=False))
    if lost or (graves_now['error'] and graves_now['kept']) or tombstone.not_clear(after):
        result['green'] = False
    result['frozen'] = 'taken by this run' if taken_now else 'frozen.json'
    result['audits'] = [json.loads(p.read_text()) for p in sorted((out/'audits').glob('*.json'))]
    result['files'] = product_files(plan)
    (out/'report.json').write_text(json.dumps(result, indent=1, sort_keys=True))
    (out/'report.md').write_text(page(result))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('plan')
    parser.add_argument('--out', required=True)
    parser.add_argument('--tombstones')
    parser.add_argument('--only', help='names of features, comma between them')
    parser.add_argument('--author', default='code author')
    parser.add_argument('--jobs', type=int, default=os.cpu_count() or 4)
    parser.add_argument('--freeze', action='store_true')
    options = parser.parse_args(argv)
    plan = json.loads(Path(options.plan).read_text())
    if options.freeze:
        print(json.dumps(dict(frozen=len(freeze(plan, options.out)))))
        return 0
    if options.only:
        only = options.only.split(',')
        rows = place_all(plan, attach_born(plan, run_all(plan, options.jobs, only), only))
        Path(options.out).mkdir(parents=True, exist_ok=True)
        (Path(options.out)/'part.json').write_text(json.dumps(dict(rows=rows), indent=1))
        return 0 if all(r['status'] == 'green' for r in rows) else 2
    result = report(plan, options.out, options)
    graves_ = result['tombstones']
    print(json.dumps(dict(result['summary'], faults=len(result['faults']),
                          tombstones_clear=sum(t['verdict'] == 'clear' and t['state'] == 'armed'
                                               for t in graves_),
                          tombstones_not_clear=len(tombstone.not_clear(graves_)),
                          tombstones_pending=sum(t['state'] == 'pending' for t in graves_),
                          report=str(Path(options.out)/'report.md'))))
    return 0 if result['green'] else 2


if __name__ == '__main__':
    sys.exit(main())
