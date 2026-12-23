"""Run every feature's tests, the wiring checks and the root suite; write one report.

Plain code. A model is called only for a red, through the commands you give, and its packet holds
that failing test, its error and the code it touches. A green run calls nothing.

usage: report.py PLAN.json --out DIR [--propose CMD] [--pick CMD] [--correct CMD]
                 [--author NAME] [--jobs 4] [--cap 3] [--freeze] [--tombstones DIR]

--freeze only records the hash of every test file in DIR/frozen.json; run it once the tests are
written and before any code. Without that file the first report takes it and says so.

A Canary is raised for every red, every test missing from the run and every test file that no
longer matches its frozen hash, with the hash key, who changed it and the step. "Who" comes from
PLAN "edits": [{"file": PATH, "by": NAME, "step": STEP}] and from this script's own corrections;
otherwise it reads "unrecorded". With the Canary Patron beside Legis, each is also written to
DIR/canary.sqlite as an expected read that did not match or did not happen.

PLAN.json: {"features": [{"name": NAME, "tests": DIR, "source": [DIR, ...],
            "modules": ["pkg/x.py"], "after": [NAME], "spec": SLICE_FILE, "keys": [KEY], "workspace": DIR, "born": BORN_REPORT_JSON}],
            "edges": [[FROM, TO]], "advisories": [...]}
"born" is optional: the report born.py wrote for the feature. A test without an accepted mark is
'unmarked', raises a Canary and keeps the report from being green.
The root suite is a feature too (name it ROOT). `source` is overlaid in order, the feature's own
folder last. Each edge is checked by importing both ends' modules together.
"workspace" is optional: its contents are laid in the temporary root beside source/ (src/ for
TypeScript) and tests/, for files the tests read from the folder above them. It is never healed.

--propose reads a spot_heal packet and prints {"patches": [...]}.
--correct is asked about a red that healing left red. It must be a worker other than the code
author. It reads {test, error, test_file, code, spec, keys} and prints {"contradicts": bool,
"spec_key": KEY, "test_file": NEW_TEXT, "author": NAME, "why": TEXT}. The change is taken only if
it cites one of the feature's keys, keeps every test, drops no assertion, adds no skip, leaves the
other tests as they were and still fails with the module blanked.

Tombstones (tombstone.py): every case is challenged before any healing and again at the end, and a
case is opened for every red before the first patch. The run is green only if every armed case is
clear. They are kept in --tombstones, else $CANARY_TOMBSTONES, else PLAN "tombstones", else
DIR/tombstones. Give a later run of the same product the same folder; git ignores its contents.

A test is green, red, hollow (passes with its module blanked) or not_run (missing, skipped or not
loaded). Exit 0 only when every row is green, else 2.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import re
import shlex
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run_suite                                                      # noqa: E402
import spot_heal                                                      # noqa: E402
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
    for test, path in known.items():
        if test not in seen:
            why = next((e for m, e in broken.items() if test == m or test.startswith(m + '.')),
                       None)
            rows.append(row(test, 'not_run', path, why or 'did not run'))
    return rows


def dotted(module):
    return module[:-3].replace('/', '.').removesuffix('.__init__')


def wiring(edge, features):
    """Both ends of a crossing import together."""
    ends = [features[n] for n in edge]
    name = '-'.join(edge)
    row = dict(feature=name, test='wiring', status='green', error=None, file=None, line=None,
               key=None, spec_keys=[])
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
            code, out, err = spot_heal.command(command, work, timeout=TIMEOUT)
            if code:
                return dict(row, status='red', error=(out + err).strip()[-600:])
    return row


def attach_born(plan, rows):
    """Each row of a feature whose plan names a born report says what its mark is. A test with no
    accepted mark is 'unmarked': the report cannot be green with one. Features without a "born"
    key are untouched. No test is run here."""
    marks = {}
    for feature in plan['features']:
        if feature.get('born'):
            found = json.loads(Path(feature['born']).read_text())
            marks[feature['name']] = {m['test']: m for m in found['marks']}
    for row in rows:
        if row['feature'] in marks and row['test'] != 'wiring':
            mark = marks[row['feature']].get(row['test'])
            row['born'] = mark['verdict'] if mark and mark['verdict'] in (
                'BORN_RED', 'BORN_GREEN') else 'unmarked'
    return rows


def run_all(plan, jobs, only=None):
    features = {f['name']: f for f in plan['features']}
    chosen = [f for f in plan['features'] if only is None or f['name'] in only]
    edges = [e for e in plan.get('edges', []) if only is None or set(e) & set(only)]
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        rows = [r for found in pool.map(check, chosen) for r in found]
        rows += list(pool.map(lambda e: wiring(e, features), edges))
    return rows


def method_source(path, test):
    text = Path(path).read_text(encoding='utf-8')
    parts = test.split('.')
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, ast.ClassDef) and node.name == parts[-2]:
            for method in node.body:
                if getattr(method, 'name', None) == parts[-1]:
                    return ast.get_source_segment(text, method)
    return text


def heal_one(feature, rows, row, options):
    """Spot heal one red on a throwaway copy; a passing patch goes back to the source folder."""
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)/'work'
        if feature.get('workspace'):
            shutil.copytree(feature['workspace'], work, ignore=SKIP)
        overlay(feature['source'], work/'src')
        shutil.copytree(feature['tests'], work/'tests', ignore=SKIP, dirs_exist_ok=True)
        green = [r['test'] for r in rows
                 if r['feature'] == feature['name'] and r['status'] == 'green']
        found = declared(feature['tests']).get(row['test'])
        if found and found.suffix == '.ts':
            (work/'package.json').write_text('{"type": "module"}')
            node = 'node --experimental-strip-types --no-warnings --test '
            files = ' '.join(shlex.quote(p.relative_to(work).as_posix())
                             for p in sorted((work/'tests').rglob('*.test.ts')))
            only = lambda names: ' '.join(
                shlex.quote('--test-name-pattern=^' + re.escape(n).replace('\\ ', ' ') + '$')
                for n in names)
            failing = f"{node}{only([row['test']])} {files}"
            suite = f"{node}{only(green + [row['test']])} {files}"
            source = found.read_text(encoding='utf-8')
        else:
            python = f'PYTHONPATH="src:tests:$PYTHONPATH" "{sys.executable}" -B -m unittest '
            failing = python + row['test']
            suite = python + ' '.join(green + [row['test']])
            source = method_source(found, row['test']) if found else None
        result = spot_heal.heal(work, failing, suite, ['tests'], options.propose,
                                pick=options.pick, cap=options.cap, test=source)
        if result['status'] == 'healed':
            relative = result['node'].split('::')[0].removeprefix('src/')
            owner = next((s for s in reversed(feature['source'])
                          if (Path(s)/relative).is_file()), None)
            if owner:
                target = Path(owner)/relative
                before = sha(target)
                target.write_bytes((work/'src'/relative).read_bytes())
                result['edit'] = dict(op='horus.flash', feature=feature['name'], by='spot heal',
                                      file=str(target.resolve()), before=before, after=sha(target))
            else:
                result.update(status='set_aside', why='the node is not in a source folder')
    return result


def shape(text):
    """test id suffix -> (parsed method, assertions, skips), and the file without its tests."""
    tree, methods = ast.parse(text), {}
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            keep = []
            for m in node.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                        and m.name.startswith('test'):
                    calls = [getattr(c.func, 'attr', '') for c in ast.walk(m)
                             if isinstance(c, ast.Call)]
                    asserts = sum(c.startswith('assert') or c == 'fail' for c in calls) + sum(
                        isinstance(c, ast.Assert) for c in ast.walk(m))
                    skips = 'skip' in ast.dump(m).lower()
                    methods[f'{node.name}.{m.name}'] = (ast.dump(m), asserts, skips)
                else:
                    keep.append(m)
            node.body = keep or [ast.Pass()]
    return methods, ast.dump(tree)


def refusal(before, after, short, reply, feature, author):
    """Why a proposed test correction is not taken, or None."""
    if reply.get('spec_key') not in feature.get('keys', []):
        return 'cites no specification key of this feature'
    if not reply.get('author') or reply['author'] == author:
        return 'not written by someone other than the code author'
    try:
        old, rest = shape(before)
        new, new_rest = shape(after)
    except (SyntaxError, ValueError):
        return 'the new test file does not parse'
    if old.keys() != new.keys() or short not in new:
        return 'adds or removes a test'
    if any(old[k] != new[k] for k in old if k != short) or rest != new_rest:
        return 'changes more than the one test'
    if new[short][1] < old[short][1] or new[short][2]:
        return 'loosens the test'
    return None


def correct(feature, row, options):
    """Ask a second author whether the test contradicts the specification."""
    path = declared(feature['tests']).get(row['test'])
    if not path or path.suffix != '.py':
        return None
    before = path.read_text(encoding='utf-8')
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)/'src'
        overlay(feature['source'], work)
        spec = feature.get('spec')
        request = dict(
            test=row['test'], error=row['error'], test_file=before, keys=feature.get('keys', []),
            code={m: (work/m).read_text(encoding='utf-8') for m in feature['modules']},
            spec=Path(spec).read_text(encoding='utf-8') if spec else '')
        code, out, err = spot_heal.command(options.correct, temp, stdin=json.dumps(request),
                                           timeout=600)
        try:
            reply = json.loads(out)
            assert code == 0 and isinstance(reply, dict)
        except (ValueError, AssertionError):
            return dict(test=row['test'], taken=False, why=(out + err)[-300:])
        if not reply.get('contradicts'):
            return dict(test=row['test'], taken=False, why='test agrees with the specification')
        after = reply.get('test_file') or ''
        short = '.'.join(row['test'].split('.')[-2:])
        why = refusal(before, after, short, reply, feature, options.author)
        if not why:
            trial = Path(temp)/'tests'
            shutil.copytree(feature['tests'], trial, ignore=SKIP)
            (trial/path.relative_to(feature['tests'])).write_text(after, encoding='utf-8')
            blank = run_suite.run(trial, work, feature['modules'], blank=True, timeout=TIMEOUT,
                                  workspace=feature.get('workspace'))
            if {c['id']: c['result'] for c in blank}.get(row['test']) != 'failed':
                why = 'passes with the module blanked'
    change = dict(feature=feature['name'], test=row['test'], taken=not why, why=why,
                  file=path.relative_to(feature['tests']).as_posix(),
                  spec_key=reply.get('spec_key'), author=reply.get('author'),
                  reason=reply.get('why'))
    if not why:
        change['before'] = method_source(path, row['test'])
        was = sha(path)
        path.write_text(after, encoding='utf-8')
        change['edit'] = dict(op='test.correction', feature=feature['name'], by=reply['author'],
                              file=str(path.resolve()), before=was, after=sha(path))
        change['after'] = method_source(path, row['test'])
    return change


def ruled(options):
    """The latest of Ariadne's rulings per lane, from --rulings or the report's own folder."""
    found, folder = {}, getattr(options, 'rulings', None)
    for path in sorted(Path(folder).glob('*.json')) if folder else []:
        r = json.loads(path.read_text())
        for lane in [r.get('subject') or r.get('epoch') or ''] + (r.get('also') or []):
            found[lane] = r
    return found


def barred_now(options, feature):
    rulings = ruled(options)
    if not rulings:
        return None
    import audit
    return audit.barred(rulings, feature)


def mend(plan, rows, options, record):
    """Heal only the reds, then rerun what they touch."""
    features = {f['name']: f for f in plan['features']}
    reds = [r for r in rows if r['status'] == 'red' and r['feature'] in features]
    rulings = ruled(options)
    if rulings:                                          # an open ruling bars the repair
        import audit
        for row in list(reds):
            why = audit.barred(rulings, row['feature'])
            if why:
                reds.remove(row)
                record['heals'].append(dict(feature=row['feature'], test=row['test'],
                                            status='barred', node=None, why=why, rounds=[]))
    touched = set()
    for row in reds:
        feature = features[row['feature']]
        current = {r['test']: r for r in check(feature)}
        if current.get(row['test'], {}).get('status') != 'red':
            continue                                    # an earlier patch fixed it
        for turn in (1, 2):
            found = heal_one(feature, list(current.values()), row, options)
            record['model_calls'] += len(found.get('rounds', []))
            record['heals'].append(dict(feature=row['feature'], test=row['test'],
                                        status=found['status'], node=found.get('node'),
                                        why=found.get('why'), rounds=found.get('rounds', [])))
            if found.get('edit'):
                record['edits'].append(found['edit'])
            if found['status'] == 'healed':
                touched.add(row['feature'])
                break
            if turn == 2 or not options.correct or barred_now(options, row['feature']):
                break
            change = correct(feature, row, options)
            record['model_calls'] += 1
            if change:
                record['changes'].append(change)
                if change.get('edit'):
                    record['edits'].append(change.pop('edit'))
            if not change or not change['taken']:
                break
            touched.add(row['feature'])
            current = {r['test']: r for r in check(feature)}
            if current[row['test']]['status'] != 'red':
                break
    grew = True
    while grew:                                        # everything that depends on a changed one
        more = {n for n, f in features.items() if set(f.get('after', [])) & touched}
        grew = not more <= touched
        touched |= more
    return touched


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


def raised(plan, seen, rows, changes, author):
    """The Canaries: reds, tests missing from the run, and changed frozen test files."""
    now = {(r['feature'], r['test']): r for r in rows}
    found = {}
    for row in rows:
        if row.get('born') == 'unmarked':
            found[('unmarked', row['feature'], row['test'])] = dict(
                kind='unmarked', feature=row['feature'], test=row['test'], key=row['key'],
                by=author, step='central report', error='no accepted born mark', cleared=False)
    for row in seen + rows:
        if row['status'] in ('red', 'not_run'):
            kind = 'red' if row['status'] == 'red' else 'missing'
            last = now.get((row['feature'], row['test']), row)
            found.setdefault((kind, row['feature'], row['test']), dict(
                kind=kind, feature=row['feature'], test=row['test'], key=row['key'],
                by=author, step='central report', error=row['error'],
                cleared=last['status'] == 'green'))
    files, frozen = test_files(plan), plan['frozen']
    edits = {str(Path(e['file']).resolve()): e for e in plan.get('edits', [])}
    taken = {f"{c['feature']}/{c['file']}": c for c in changes if c['taken']}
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
    """Canary's tombstone book, or None with the reason it cannot be used."""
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
    """After healing: keep what was tried, and drop a case whose test was itself wrong."""
    for born in record['born']:
        ident = born['case']
        if not ident:
            continue
        fixed = [c for c in record['changes'] if c['taken']
                 and (c['feature'], c['test']) == (born['feature'], born['test'])]
        if fixed:
            book.withdraw(ident, f"test corrected to {fixed[0]['spec_key']}: {fixed[0]['reason']}")
            continue
        rivals = [dict(patch=a['patch'], why=a.get('why', a['disposition'])[-200:])
                  for h in record['heals']
                  if (h['feature'], h['test']) == (born['feature'], born['test'])
                  for turn in h['rounds'] for a in turn.get('attempts', [])
                  if a['disposition'] != 'accepted']
        if rivals:
            book.note(ident, rivals=rivals)


def unguarded(previous, rows, results):
    """Red last time, green now, and no case: fixed where no one could freeze the fault."""
    now = {(r['feature'], r['test']): r['status'] for r in rows}
    known = {(r['feature'], r['test']) for r in results}
    return [dict(feature=r['feature'], test=r['test']) for r in (previous or {}).get('rows', [])
            if r['status'] == 'red' and r['test'] != 'wiring'
            and now.get((r['feature'], r['test'])) == 'green'
            and (r['feature'], r['test']) not in known]


def grave_canaries(seen, last):
    """A tombstone that recurred, collided or could not be shown clear is a Canary."""
    now = {r['case']: r for r in last}
    found = {}
    for r in seen + last:
        if r['state'] not in tombstone.ARMED or r['verdict'] == 'clear':
            continue
        found[r['case'], r['verdict']] = dict(
            kind=r['verdict'], feature=r['feature'], test=r['test'], key=r['record'], by='canary',
            step='tombstone challenge', error=r['why'], was=None,
            now=None if r['verdict'] in ('blocked', 'unverified') else 'red',
            cleared=now.get(r['case'], {}).get('verdict') == 'clear')
    return list(found.values())


def register(canaries, out):
    """Write each into Canary's registry: what was expected, and what was read, if anything."""
    path = HERE.parents[1]/'canary/scripts/canary.py'
    if not path.is_file():
        return 'no Canary Patron beside Legis: listed in this report only'
    spec = importlib.util.spec_from_file_location('canary', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    registry = module.Canary(out, 'central-report', 'report')
    for c in canaries:
        consumer = f"{c['kind']}/{c['feature']}/{c['test']}"
        expected = (c.get('was') or 'green').encode()
        actual = None if c['kind'] in ('missing', 'unmarked') or c.get('now', '') is None else (
            c.get('now') or 'red').encode()
        registry.declare(consumer, 'frozen-test', site='report')
        with registry.transaction() as db:
            attempt = 1 + db.execute('SELECT COUNT(*) FROM attempts WHERE consumer=?',
                                     (consumer,)).fetchone()[0]
        registry.register_attempt(consumer, attempt, {'frozen-test': module.digest(expected)})
        if actual is not None:
            registry.observe_read(consumer, 'frozen-test', attempt, actual, site='report')
    return 'canary.sqlite'


def page(report):
    lines = ['# Test report', '', ' · '.join(f'{k} {v}' for k, v in report['summary'].items())
             + f" · model calls {report['model_calls']}", '',
             '| Feature | Test | Status | Where | Error |', '|---|---|---|---|---|']
    order = dict(red=0, hollow=1, not_run=2, green=3)
    for r in sorted(report['rows'], key=lambda r: (order[r['status']], r['feature'], r['test'])):
        where = f"{r['file']}:{r['line']}" if r['file'] else ''
        error = (r['error'] or '').strip().splitlines()[-1:] or ['']
        lines.append(f"| {r['feature']} | {r['test']} | {r['status']} | {where} | "
                     f"{error[0][:160].replace('|', '/')} |")
    if report['canaries']:
        lines += ['', f"## Canaries ({len(report['canaries'])})", '',
                  '| Kind | Feature | Test or file | Key | By | Step | Cleared |',
                  '|---|---|---|---|---|---|---|']
        lines += [f"| {c['kind']} | {c['feature']} | {c['test']} | {c['key']} | {c['by']} | "
                  f"{c['step']} | {'yes' if c['cleared'] else 'no'} |" for c in report['canaries']]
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
                         ('Heals', report['heals']), ('Advisories', report['advisories']),
                         ('Fixed with no tombstone', report.get('unguarded'))):
        if items:
            lines += ['', '## ' + title, '']
            lines += ['- ' + json.dumps({k: v for k, v in i.items() if k != 'rounds'}
                                        if isinstance(i, dict) else i)[:600] for i in items]
    text = '\n'.join(lines) + '\n'
    if report.get('audits'):
        import audit                                  # Ariadne's records stay in the one report
        text += audit.block(report['audits'])
    return text


def test_id(row):
    return f"{row['feature']}::{row['test']}"


def touched(plan):
    """{test id: [product function it calls]}: a code scan of each test method for names it takes from
    the product modules. No run, no trace: a name counts when the test file imports or qualifies it."""
    result = {}
    for feature in plan['features']:
        root = Path(feature['tests'])
        sources = {Path(m).stem for m in feature.get('modules', [])}
        for src in feature['source']:
            sources |= {p.stem for p in Path(src).rglob('*.py') if '__pycache__' not in p.parts}
        for path in sorted(root.rglob('*.py')) if root.is_dir() else []:
            tree = ast.parse(path.read_text())
            alias = {}
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and (node.module or '').split('.')[-1] in sources:
                    for a in node.names:
                        alias[a.asname or a.name] = f"{node.module.split('.')[-1]}.{a.name}"
                elif isinstance(node, ast.Import):
                    for a in node.names:
                        if a.name.split('.')[-1] in sources:
                            alias[a.asname or a.name.split('.')[0]] = a.name.split('.')[-1]
            for fn in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith('test')):
                found = set()
                for node in ast.walk(fn):
                    if isinstance(node, ast.Name) and node.id in alias and '.' in alias[node.id]:
                        found.add(alias[node.id])
                    elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) \
                            and alias.get(node.value.id, '').count('.') == 0 and node.value.id in alias:
                        found.add(f"{alias[node.value.id]}.{node.attr}")
                result[f"{feature['name']}::{fn.name}"] = sorted(found)
    return result


def fixture_api(plan):
    """The public names the base tests import from the product (a code scan, sorted)."""
    names = set()
    for feature in plan['features']:
        root = Path(feature['tests'])
        sources = set()
        for src in feature['source']:
            sources |= {p.stem for p in Path(src).rglob('*.py') if '__pycache__' not in p.parts}
        for path in sorted(root.rglob('*.py')) if root.is_dir() else []:
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.ImportFrom) and (node.module or '').split('.')[-1] in sources:
                    names |= {f"{node.module.split('.')[-1]}.{a.name}" for a in node.names}
    return sorted(names)


def isis_fields(result, plan):
    """The patch operator's view of a report: ids and the five counts. `plan['changed_tests']` lists the
    tests a change row names; they leave `red` and `not_run` and count as changed. Nothing is hidden:
    every other red or not_run test stays in its list."""
    rows = result['rows']
    named = set(plan.get('changed_tests', []))
    red = sorted(test_id(r) for r in rows if r['status'] in ('red', 'hollow') and test_id(r) not in named)
    not_run = sorted(test_id(r) for r in rows if r['status'] == 'not_run' and test_id(r) not in named)
    changed = sorted(named & {test_id(r) for r in rows if r['status'] != 'green'}
                     | {n for n in named if n not in {test_id(r) for r in rows}})
    kinds = [c['kind'] for c in result['canaries']
             if not c['cleared'] and f"{c['feature']}::{c['test']}" not in named]
    canary = dict(missing=kinds.count('missing'), unexpected=kinds.count('unexpected'),
                  unknown=kinds.count('unknown'))
    return dict(red=red, not_run=not_run, changed_tests=changed, canary=canary,
                counts=dict(red=len(red), not_run=len(not_run), changed_tests=len(changed),
                            canary_missing=canary['missing'], canary_unexpected=canary['unexpected']),
                touched=touched(plan), fixture_api=fixture_api(plan))


def report(plan, out, options):
    record = dict(model_calls=0, heals=[], changes=[], edits=[], born=[])
    out = Path(out)
    if not getattr(options, 'rulings', None) and (out/'audits').is_dir():
        options.rulings = out/'audits'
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
    seen = list(rows)
    out.mkdir(parents=True, exist_ok=True)
    book = graves(plan, out, options, record)
    anchor = (previous or {}).get('tombstone_log')
    lost = lost_from(book, anchor)
    before = []
    if book:
        before = book.challenge(plan, rows)              # a recurrence is seen before it is healed
        bury(book, plan, rows, record)
    if options.propose and any(r['status'] == 'red' for r in rows):
        touched = mend(plan, rows, options, record)
        if touched:
            again = run_all(plan, options.jobs, touched)
            rerun = {(r['feature'], r['test']) for r in again}
            rows = [r for r in rows if (r['feature'], r['test']) not in rerun] + again
            rows = run_all(plan, options.jobs)          # everything once at the end
    attach_born(plan, rows)
    summary = {s: sum(r['status'] == s for r in rows)
               for s in ('green', 'red', 'hollow', 'not_run')}
    if any('born' in r for r in rows):
        summary['unmarked'] = sum(r.get('born') == 'unmarked' for r in rows)
    result = dict(rows=rows, summary=summary, green=bool(rows) and summary['green'] == len(rows)
                  and not summary.get('unmarked'),
                  advisories=plan.get('advisories', []), **record)
    graves_now = result['graves']
    after = []
    if book:
        settle_cases(book, record)
        after = book.challenge(plan, rows)
        result['tombstone_log'] = book.anchor()
    if anchor and (lost or not book):
        result['tombstone_log'] = anchor                 # keep asking for what was there
    result['tombstones'] = after
    result['unguarded'] = unguarded(previous, rows, after)
    result['canaries'] = raised(plan, seen, rows, record['changes'], options.author) \
        + grave_canaries(before, after)
    if lost:
        result['canaries'].append(dict(
            kind='lost', feature='ROOT', test='tombstones', key=str(anchor['head']), by='unrecorded',
            step='central report', error='cases recorded by an earlier run are gone from '
            + graves_now['home'], was=None, now=None, cleared=False))
    if lost or (graves_now['error'] and graves_now['kept']) or tombstone.not_clear(after):
        result['green'] = False
    result['canary_registry'] = register(result['canaries'], out)
    result['frozen'] = 'taken by this run' if taken_now else 'frozen.json'
    result['audits'] = [json.loads(p.read_text()) for p in sorted((out/'audits').glob('*.json'))]
    result['files'] = product_files(plan)
    result['isis'] = isis_fields(result, plan)
    (out/'report.json').write_text(json.dumps(result, indent=1, sort_keys=True))
    (out/'report.md').write_text(page(result))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('plan')
    parser.add_argument('--out', required=True)
    for name in ('--propose', '--pick', '--correct', '--rulings', '--tombstones'):
        parser.add_argument(name)
    parser.add_argument('--author', default='code author')
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--cap', type=int, default=3)
    parser.add_argument('--freeze', action='store_true')
    options = parser.parse_args(argv)
    plan = json.loads(Path(options.plan).read_text())
    if options.freeze:
        print(json.dumps(dict(frozen=len(freeze(plan, options.out)))))
        return 0
    result = report(plan, options.out, options)
    graves_ = result['tombstones']
    print(json.dumps(dict(result['summary'], canaries=len(result['canaries']),
                          tombstones_clear=sum(t['verdict'] == 'clear' and t['state'] == 'armed'
                                               for t in graves_),
                          tombstones_not_clear=len(tombstone.not_clear(graves_)),
                          tombstones_pending=sum(t['state'] == 'pending' for t in graves_),
                          model_calls=result['model_calls'],
                          report=str(Path(options.out)/'report.md'))))
    return 0 if result['green'] else 2


if __name__ == '__main__':
    sys.exit(main())
