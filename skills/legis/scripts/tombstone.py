"""Tombstone canaries: a permanent sentinel for a defect that was demonstrated and then fixed.

Canary's records, kept by plain code. No model. A case freezes the faulty source, the check that
showed the defect, the wrong effect and a lawful neighbor before any repair. It is armed only when
the frozen check fails on the frozen faulty source exactly as recorded and passes on the fix. Every
later run answers three questions separately: did the check reach the repaired code, is the wrong
effect absent, was the right effect received. Only three times yes is clear.

usage: tombstone.py born PLAN.json FEATURE TEST --home DIR   open a case before a repair
       tombstone.py check PLAN.json --home DIR               challenge every case
       tombstone.py list --home DIR
       tombstone.py rebind PLAN.json CASE --home DIR --move OLD=NEW [--test ID]
       tombstone.py retire PLAN.json CASE --home DIR --owner NAME --reason TEXT [--returns-with W]
OLD and NEW are nodes such as src/pkg/x.py::name. Exit 0 when the command did what it says and,
for check, when every armed case is clear; else 2.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import keys                                                           # noqa: E402
import flow                                                           # noqa: E402
import run_suite                                                      # noqa: E402
import spot_heal                                                      # noqa: E402

SKIP = shutil.ignore_patterns('__pycache__', 'node_modules')
TIMEOUT = 120
LIVE = ('pending', 'armed', 'reopened', 'rebind_pending')      # challenged on every run
ARMED = ('armed', 'reopened', 'rebind_pending')                # must be clear for a green run
LOAD = ('ImportError', 'ModuleNotFoundError', 'SyntaxError', 'IndentationError',
        'cannot import name', 'Cannot find module')


class Broken(RuntimeError):
    """The store itself cannot be trusted."""


def home(plan, out, explicit=None):
    """--tombstones, else $CANARY_TOMBSTONES, else PLAN "tombstones", else OUT/tombstones."""
    named = explicit or os.environ.get('CANARY_TOMBSTONES') or plan.get('tombstones')
    path = Path(named) if named else Path(out)/'tombstones'
    return path if path.is_absolute() else Path(out)/path


def signature(error):
    """The wrong effect, without what differs between two runs of the same failure."""
    text = re.sub(r'(?:[A-Za-z]:)?(?:[\\/][\w.@~+-]+){2,}', '<path>', error or '')
    text = re.sub(r'0x[0-9a-fA-F]+', '0x?', text)
    text = re.sub(r'\bline \d+', 'line ?', text)
    return ' '.join(text.split())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def unmarked(path):
    """A file's bytes without canaries, so laying them is not a new source revision."""
    data = path.read_bytes()
    if path.suffix not in flow.SUFFIXES or b'~f:' not in data:
        return data
    return flow.clean(data.decode('utf-8', 'surrogateescape'), path.suffix).encode(
        'utf-8', 'surrogateescape')


def tree_revision(folder):
    folder = Path(folder)
    return digest([[p.relative_to(folder).as_posix(), hashlib.sha256(unmarked(p)).hexdigest()]
                   for p in sorted(folder.rglob('*'))
                   if p.is_file() and '__pycache__' not in p.parts])


def overlay(sources, target):
    target.mkdir(parents=True, exist_ok=True)
    for source in sources:
        if Path(source).is_dir():
            shutil.copytree(source, target, dirs_exist_ok=True, ignore=SKIP)


@contextmanager
def current(feature):
    """The feature's source as it is now, overlaid the way the report does it."""
    with tempfile.TemporaryDirectory() as temp:
        work = (Path(temp)/'src').resolve()
        overlay(feature['source'], work)
        yield work


# ---------------------------------------------------------------- observing

def observe(source, tests, test, modules, workspace=None):
    """(result, wrong effect or None, error). result: passed, failed, blocked, skipped, silent."""
    found = run_suite.run(tests, source, modules, timeout=TIMEOUT, workspace=workspace)
    for case in found:
        if case['id'] == test:
            if case['result'] != 'failed':
                return case['result'], None, None
            error = case.get('error') or ''
            if any(word in error for word in LOAD):
                return 'blocked', signature(error), error
            return 'failed', signature(error), error
    for case in found:
        name = case['id'].split('.', 3)[-1]
        if case['id'].startswith('unittest.loader.') and test.startswith(name):
            return 'blocked', signature(case.get('error')), case.get('error')
    return 'silent', None, 'the check did not report'


def nodes(source, tests='tests'):
    """'src/file::name' -> fingerprint for every function under a source folder."""
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        overlay([source], work/'src')
        read = spot_heal.Source(work, [tests])
        return {key: read.node(key)[1]['fingerprint'] for key in read.all()}


def reached(source, tests, test, workspace=None):
    """The source functions the one check entered."""
    with tempfile.TemporaryDirectory() as temp:
        work = (Path(temp)/'work').resolve()
        if workspace:
            shutil.copytree(workspace, work, ignore=SKIP)
        overlay([source], work/'src')
        shutil.copytree(tests, work/'tests', ignore=SKIP, dirs_exist_ok=True)
        read = spot_heal.Source(work, ['tests'])
        if any((work/'tests').rglob('*.test.ts')):
            (work/'package.json').write_text('{"type": "module"}')
            pattern = '^' + re.escape(test).replace('\\ ', ' ') + '$'
            files = ' '.join(f'"{p.relative_to(work).as_posix()}"'
                             for p in sorted((work/'tests').rglob('*.test.ts')))
            command = ('node --experimental-strip-types --no-warnings --test '
                       f'"--test-name-pattern={pattern}" {files}')
            return set(spot_heal.touched(read, command, work))
        shim, out = Path(temp)/'shim', Path(temp)/'touched.json'
        shim.mkdir()
        (shim/'sitecustomize.py').write_text(spot_heal.TRACER)
        path = os.pathsep.join([str(shim), str(work/'src'), str(work/'tests'),
                                os.environ.get('PYTHONPATH', '')])
        spot_heal.command(f'"{sys.executable}" -B -m unittest {test}', work, timeout=TIMEOUT,
                          env=dict(SPOT_ROOT=str(work), SPOT_TOUCHED=str(out), PYTHONPATH=path,
                                   PYTHONDONTWRITEBYTECODE='1'))
        found = json.loads(out.read_text()) if out.exists() else []
        return {key for key in (read.at(rel.replace('\\', '/'), line) for rel, line in found) if key}


def transplant(faulty, target, moves):
    """Put the faulty body of each OLD node at NEW in a copy of the current source. The copy
    holds the old defect at the new place, so the check there has something to catch."""
    with tempfile.TemporaryDirectory() as temp:
        was = Path(temp)/'was'
        overlay([faulty], was/'src')
        before = spot_heal.Source(was, ['tests'])
        root = Path(target).parent                        # target is <root>/src
        for old, new in moves.items():
            now = spot_heal.Source(root, ['tests'])
            short, name = old.split('::')[1].split('.')[-1], new.split('::')[1].split('.')[-1]
            patch = before.text(old)
            if short != name:
                patch = re.sub(rf'\bdef {re.escape(short)}\b', f'def {name}', patch, count=1)
            applied, reason = spot_heal.apply(now, new, patch)
            if reason:
                return reason
            (root/new.split('::')[0]).write_bytes(applied[0].encode())
    return None


# ---------------------------------------------------------------- the book

class Book:
    """Append-only. log.jsonl names the newest revision of each case and chains its lines;
    every revision and its AST node sit in ast/ under Supergit keys, so walk.py reads them."""

    def __init__(self, directory, hashing=None):
        self.root = Path(directory).resolve()
        self.hashing = hashing or keys.supergit()
        self.store = keys.Store(self.root/'ast', self.hashing)
        self.log = self.root/'log.jsonl'
        (self.root/'trees').mkdir(exist_ok=True)
        ignore = self.root/'.gitignore'
        if not ignore.exists():
            ignore.write_text('*\n')          # run state, never a product's committed files

    # ---- reading

    def lines(self):
        if not self.log.exists():
            return []
        found, before = [], ''
        for text in self.log.read_text(encoding='utf-8').splitlines():
            try:
                line = json.loads(text)
            except ValueError:
                raise Broken('a line of log.jsonl does not parse') from None
            if line['prev'] != before:
                raise Broken(f"log.jsonl is broken at line {len(found) + 1}")
            found.append(line)
            before = hashlib.sha256(text.encode()).hexdigest()
        return found

    def heads(self):
        return {line['case']: line for line in self.lines()}

    def cases(self):
        found = {}
        for name, line in self.heads().items():
            try:
                found[name] = json.loads(self.store.get(line['record']))
            except LookupError as error:
                raise Broken(f'the record of {name} is missing or changed: {error}') from None
        return found

    def anchor(self):
        """What a later run must still find here."""
        lines = self.lines()
        return dict(count=len(lines), head=lines[-1]['node'] if lines else None, home=str(self.root))

    def holds(self, anchor):
        lines = self.lines()
        count = (anchor or {}).get('count', 0)
        return not count or (len(lines) >= count and lines[count - 1]['node'] == anchor['head'])

    def obsolete(self, rows):
        """Rows of an earlier view whose case has moved on since, whatever they claimed."""
        heads = self.heads()
        return [r for r in rows if heads.get(r['case'], {}).get('record') != r['record']]

    # ---- writing

    @contextmanager
    def locked(self):
        lock = self.root/'lock'
        for _ in range(600):
            try:
                handle = os.open(lock, os.O_CREAT | os.O_EXCL)
                break
            except FileExistsError:
                time.sleep(0.05)
        else:
            raise Broken(f'{lock} is held; delete it only if no run is writing')
        try:
            yield
        finally:
            os.close(handle)
            os.unlink(lock)

    def put(self, key, body):
        return self.store.put(key, json.dumps(body, sort_keys=True))

    def write(self, case, transition):
        """One transition: the case revision, its AST node, one log line."""
        with self.locked():
            lines = self.lines()
            prior = next((x for x in reversed(lines) if x['case'] == case['id']), None)
            top, place = self.store.top('canary'), self.store.place
            key = place(place(top, 'epoch', case['owner']), 'case', case['id'])
            record = self.put(key, case)
            if prior:
                parent = dict(step=prior['step'], node=prior['node'])
                before = [prior['record']]
            else:
                spec = self.put(top, dict(
                    sg='node', op='spec', step='spec', to=None, scope=None, status='settled',
                    **{'in': [], 'from': []},
                    out=[self.put(place(key, 'value', 'obligation'), case['obligation'])]))
                parent, before = dict(step='spec', node=spec), []
            count = 1 + sum(x['case'] == case['id'] for x in lines)
            step = f"tombstone/{case['id']}/{count}"
            node = self.put(place(key, 'attempt', str(count)), dict(
                sg='node', op='canary.' + transition, step=step, to='canary', status='settled',
                scope='card:' + case['owner'], **{'in': before, 'from': [parent]}, out=[record]))
            prev = ''
            if self.log.exists():
                prev = hashlib.sha256(
                    self.log.read_text(encoding='utf-8').splitlines()[-1].encode()).hexdigest()
            with self.log.open('a', encoding='utf-8', newline='\n') as handle:
                handle.write(json.dumps(dict(case=case['id'], transition=transition, step=step,
                                             record=record, node=node, prev=prev,
                                             at=int(time.time())),
                                        sort_keys=True) + '\n')
        return record

    def freeze(self, folders):
        """Copy the overlay of the folders into trees/<revision>. The same bytes are kept once."""
        with tempfile.TemporaryDirectory(dir=self.root) as temp:
            work = Path(temp)/'tree'
            overlay(folders, work)
            revision = tree_revision(work)
            if not (self.root/'trees'/revision).exists():
                work.rename(self.root/'trees'/revision)
        return revision

    def tree(self, revision):
        path = self.root/'trees'/revision
        if not path.is_dir() or tree_revision(path) != revision:
            raise LookupError(f'frozen evidence missing or changed: {revision[:12]}')
        return path

    # ---- birth

    def born(self, feature, test, rows, source=None, linked=None):
        """Open a pending case for a failing check. Returns (case id, why none was opened)."""
        name = feature['name']
        space = feature.get('workspace')
        with current(feature) as work:
            faulty = self.freeze([source or work])
        checks = self.freeze([feature['tests']])
        frozen_space = self.freeze([space]) if space else None
        result, wrong, error = observe(self.tree(faulty), self.tree(checks), test,
                                       feature['modules'], frozen_space and self.tree(frozen_space))
        if result != 'failed':
            return None, f'the failure did not reproduce on the frozen copy ({result})'
        ident = keys.slug(f'{name}.{test.split(".")[-1]}')[:60] + '-' + digest([name, test, wrong])[:10]
        old = self.cases().get(ident)
        if old and old['state'] != 'withdrawn':
            return ident, None                  # the same defect: the challenge reopens it
        neighbour = next((r['test'] for r in sorted(rows, key=lambda r: r['test'])
                          if r['feature'] == name and r['status'] == 'green'
                          and r['test'] != test), None)
        script = keys.script_index(self.hashing)['tombstone.py']
        case = dict(
            id=ident, state='pending', owner=name,
            defect=dict(feature=name, test=test, wrong=wrong),
            check=digest([checks, test]), check_test=test,
            obligation=dict(feature=name, test=test,
                            keys=[k for k in feature.get('keys', [])]),
            recipient=dict(test=test, nodes=[]), modules=list(feature['modules']),
            faulty=faulty, fixed=None, tests=checks, workspace=frozen_space,
            wrong_effect=error, expected_effect=f'{test} passes', neighbour=neighbour,
            correction=None, links=[linked] if linked else [], rivals=[], observer=script,
            exposure=None, controls={}, full_run=None, rebinding=None, retirement=None,
            missing=[] if neighbour else ['no lawful neighbor was green at birth'],
            recurrences=0, last=None)
        self.write(case, 'born')
        return ident, None

    def note(self, ident, **change):
        case = self.cases()[ident]
        case.update(change)
        self.write(case, 'noted')

    def withdraw(self, ident, why):
        """Only a pending case: its check was shown to contradict the specification."""
        case = self.cases()[ident]
        if case['state'] != 'pending':
            return
        case.update(state='withdrawn', retirement=dict(owner='central report', reason=why))
        self.write(case, 'withdrawn')

    # ---- challenge

    def evaluate(self, case, feature):
        """The three answers for one case on the source as it is now."""
        answer = dict(exposed='unknown', forbidden_absent='unknown', effect_received='unknown',
                      verdict='unverified', why='', moved=False)
        try:
            faulty, checks = self.tree(case['faulty']), self.tree(case['tests'])
            space = self.tree(case['workspace']) if case['workspace'] else None
        except LookupError as error:
            return dict(answer, why=str(error))
        test = case['check_test']
        control = observe(faulty, checks, test, case['modules'], space)
        if control[:2] != ('failed', case['defect']['wrong']):
            return dict(answer, why='the check no longer fails on the faulty revision as recorded, '
                                    'so it cannot tell good from broken')
        with current(feature) as work:
            here = nodes(work)
            gone = [n for n in case['recipient']['nodes'] if n not in here]
            absent = [m for m in case['modules'] if not (work/m).is_file()]
            if absent:
                return dict(answer, verdict='blocked', moved=bool(gone),
                            why='module not written: ' + ', '.join(absent))
            result, wrong, error = observe(work, checks, test, case['modules'], space)
            if result == 'failed' and wrong == case['defect']['wrong']:
                return dict(answer, forbidden_absent='no', effect_received='no',
                            verdict='recurred', why=error)
            if result == 'blocked':
                return dict(answer, verdict='blocked', moved=bool(gone),
                            why='the check could not load: ' + wrong[-200:])
            if result == 'failed':
                return dict(answer, forbidden_absent='yes', effect_received='no',
                            verdict='collision', why=error)
            if result != 'passed':
                return dict(answer, why=f'the check was {result}')
            answer.update(forbidden_absent='yes', effect_received='yes')
            bound = case['recipient']['nodes']
            entered = reached(work, checks, test, space)
            if not bound:
                bound = self.binding(faulty, work, entered)
                if not bound:
                    return dict(answer, exposed='no', verdict='blocked',
                                why='the check reaches no function that the correction changed')
                answer['bound'] = bound
            if gone:
                return dict(answer, verdict='blocked', moved=True,
                            why='the repaired node moved: ' + ', '.join(gone))
            missed = [n for n in bound if n not in entered]
            if missed:
                return dict(answer, exposed='no', verdict='blocked',
                            why='the check never reached ' + ', '.join(missed))
            return dict(answer, exposed='yes', verdict='clear', why='')

    def binding(self, faulty, work, entered):
        """Functions the correction changed and the check entered."""
        before, after = nodes(faulty), nodes(work)
        return sorted(k for k in entered if after.get(k) != before.get(k))

    def arm_blockers(self, case, feature, rows, answer):
        """Why a case whose check now passes is still not armed."""
        missing = []
        if not case['neighbour']:
            missing.append('no lawful neighbor was green at birth')
        else:
            with current(feature) as work:
                space = self.tree(case['workspace']) if case['workspace'] else None
                if observe(work, self.tree(case['tests']), case['neighbour'], case['modules'],
                           space)[0] != 'passed':
                    missing.append('the lawful neighbor does not pass')
        red = [f"{r['feature']}/{r['test']}" for r in rows if r['status'] != 'green']
        if red or not rows:
            missing.append('the full run is not green: ' + ', '.join(red[:5]))
        return missing

    def arm(self, case, feature, rows, answer):
        missing = self.arm_blockers(case, feature, rows, answer)
        if missing:
            case['missing'] = missing
            return None
        bound = answer.get('bound') or case['recipient']['nodes']
        with current(feature) as work:
            fixed = self.freeze([work])
        before, after = nodes(self.tree(case['faulty'])), nodes(self.tree(fixed))
        case.update(
            state='armed', fixed=fixed, missing=[],
            recipient=dict(case['recipient'], nodes=bound),
            correction=dict(nodes={n: [before.get(n), after.get(n)] for n in bound},
                            before=case['faulty'], after=fixed),
            exposure=dict(nodes=bound), controls=dict(valid='pass', invalid='fail'),
            full_run=digest(sorted([r['feature'], r['test'], r['status'], r.get('key')]
                                   for r in rows)))
        return 'armed'

    def move(self, case, feature, rows, moves, test=None, tests=None):
        """Prove the check at a new binding: it passes on the source, reaches the new node, and
        fails as recorded once the old faulty body is put there. Returns why not, or None."""
        checks = self.freeze([feature['tests']]) if tests else case['tests']
        test = test or case['check_test']
        space = self.tree(case['workspace']) if case['workspace'] else None
        with current(feature) as work:
            if observe(work, self.tree(checks), test, feature['modules'], space)[0] != 'passed':
                return 'the check does not pass at the new binding'
            entered = reached(work, self.tree(checks), test, space)
            if set(moves.values()) - entered:
                return 'the check does not reach the new node'
            fixed = self.freeze([work])
            reason = transplant(self.tree(case['faulty']), work, moves)
            if reason:
                return 'the old defect could not be planted there: ' + reason
            planted = observe(work, self.tree(checks), test, feature['modules'], space)
            if planted[0] != 'failed':
                return 'the check passes with the old defect planted, so it cannot tell them apart'
            faulty = self.freeze([work])
        case.update(rebinding=dict(moves=moves, from_check=case['check'], was=case['faulty']),
                    faulty=faulty, fixed=fixed, tests=checks, check_test=test,
                    check=digest([checks, test]), modules=list(feature['modules']),
                    defect=dict(case['defect'], wrong=planted[1]), state='armed', missing=[],
                    recipient=dict(test=test, nodes=sorted(moves.values())))
        return None

    def rematch(self, case, feature, rows):
        """Code finds a moved node only when exactly one function has the repaired shape."""
        with current(feature) as work:
            here = nodes(work)
        moves = {}
        for old in case['recipient']['nodes']:
            shape = case['correction']['nodes'][old][1]
            found = [k for k, v in here.items() if v == shape]
            if old in here:
                moves[old] = old
            elif len(found) == 1:
                moves[old] = found[0]
            else:
                return 'no single function has the repaired shape'
        return self.move(case, feature, rows, moves)

    def challenge(self, plan, rows):
        """One result per case. A record is written only when something changed."""
        features = {f['name']: f for f in plan['features']}
        results = []
        for ident, case in sorted(self.cases().items()):
            name = case['owner']
            feature = features.get(name)
            changed = None
            if case['state'] == 'retired':
                back = sorted(set(case['retirement']['returns_with']) & markers(plan))
                if back:
                    case.update(state='reopened', missing=['the obligation returned: ' + back[0]])
                    self.write(case, 'returned')
            if case['state'] not in LIVE:
                continue
            if not feature:
                answer = dict(exposed='unknown', forbidden_absent='unknown', moved=False,
                              effect_received='unknown', verdict='unverified',
                              why='the feature is not in this plan and the case is not retired')
            else:
                answer = self.evaluate(case, feature)
            if answer['moved'] and case['state'] in ARMED and case['correction']:
                why = self.rematch(case, feature, rows)
                if not why:
                    changed = 'rebound'
                    answer = self.evaluate(case, feature)
                elif case['state'] != 'rebind_pending':
                    case['state'] = 'rebind_pending'
                    case['rebinding'] = dict(pending=why)
                    changed = 'rebind_pending'
            verdict = answer['verdict']
            if verdict == 'recurred' and case['state'] in ARMED:
                if case['state'] != 'reopened' or case['last'] != 'recurred':
                    case['recurrences'] += 1
                    changed = 'reopened'
                case['state'] = 'reopened'
            elif verdict == 'recurred':
                verdict = 'open'                        # never yet fixed and armed
            elif verdict == 'collision':
                other, _ = self.born(feature, case['check_test'], rows, linked=ident)
                if other and other != ident and other not in case['links']:
                    case['links'].append(other)
                    changed = 'collision'
            elif verdict == 'clear' and case['state'] in ('pending', 'reopened'):
                changed = self.arm(case, feature, rows, answer) or changed
            elif verdict == 'clear' and case['state'] == 'rebind_pending':
                case['state'], changed = 'armed', 'rebound'        # the node is back where it was
            if verdict != case['last']:
                case['last'] = verdict
                changed = changed or verdict
            record = self.write(case, changed) if changed else self.heads()[ident]['record']
            results.append(dict(
                case=ident, record=record, feature=name, test=case['check_test'],
                state=case['state'], verdict=verdict, why=(answer['why'] or '')[-400:],
                exposed=answer['exposed'], forbidden_absent=answer['forbidden_absent'],
                effect_received=answer['effect_received'], missing=case['missing'],
                recurrences=case['recurrences'], links=case['links'],
                readers=readers(plan, name) if case['state'] == 'reopened' else []))
        return results

    # ---- retirement

    def retire(self, ident, plan, owner, reason, returns_with=()):
        case = self.cases()[ident]
        if case['state'] == 'retired':
            return 'already retired'
        if not (owner.strip() and reason.strip()):
            return 'retirement needs an owner and a reason'
        words = set(returns_with) | {case['obligation']['test']} \
            | {k.split('@')[0] for k in case['obligation']['keys']}
        still = sorted(words & markers(plan))
        if still:
            return 'the obligation is not removed, the plan still has ' + ', '.join(still)
        case.update(state='retired', retirement=dict(owner=owner, reason=reason,
                                                     returns_with=sorted(words)))
        self.write(case, 'retired')
        return None


def markers(plan):
    """Every specification key and declared test id the plan has now."""
    import report
    found = set()
    for feature in plan['features']:
        found |= {k.split('@')[0] for k in feature.get('keys', [])}
        found |= set(report.declared(feature['tests']))
    return found


def readers(plan, name):
    """Who consumed the reopened correction: features built after it and its crossings."""
    later = {f['name'] for f in plan['features'] if name in f.get('after', [])}
    return sorted(later | {'-'.join(e) for e in plan.get('edges', []) if name in e})


def not_clear(results):
    return [r for r in results if r['state'] in ARMED and r['verdict'] != 'clear']


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=('born', 'check', 'list', 'rebind', 'retire'))
    parser.add_argument('args', nargs='*')
    parser.add_argument('--home', required=True)
    parser.add_argument('--move', action='append', default=[])
    parser.add_argument('--test')
    parser.add_argument('--owner', default='')
    parser.add_argument('--reason', default='')
    parser.add_argument('--returns-with', action='append', default=[])
    o = parser.parse_args(argv)
    book = Book(o.home)
    if o.command == 'list':
        print(json.dumps([{k: c[k] for k in ('id', 'state', 'owner', 'check_test', 'last', 'missing')}
                          for c in book.cases().values()], indent=1))
        return 0
    plan = json.loads(Path(o.args[0]).read_text())
    features = {f['name']: f for f in plan['features']}
    import report
    if o.command == 'born':
        feature = features[o.args[1]]
        ident, why = book.born(feature, o.args[2], report.check(feature))
        print(json.dumps(dict(case=ident, why=why)))
        return 0 if ident else 2
    if o.command == 'check':
        results = book.challenge(plan, report.run_all(plan, 4))
        print(json.dumps(results, indent=1))
        return 2 if not_clear(results) else 0
    if o.command == 'retire':
        why = book.retire(o.args[1], plan, o.owner, o.reason, o.returns_with)
    else:
        case = book.cases()[o.args[1]]
        feature = features[case['owner']]
        moves = dict(m.split('=', 1) for m in o.move)
        why = 'name each moved node with --move OLD=NEW' if not moves else book.move(
            case, feature, [], moves, test=o.test, tests=True)
        if not why:
            book.write(case, 'rebound')
    print(json.dumps(dict(done=not why, why=why)))
    return 2 if why else 0


if __name__ == '__main__':
    sys.exit(main())
