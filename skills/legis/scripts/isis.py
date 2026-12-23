"""Isis, the patch operator: the rail that changes an existing artifact by interpolation, addition and removal.

The rail is the literal STEPS table below. Code computes hashes, finds seams, orders moves, ties them,
runs tests and counts tries; a model only writes text or makes a judgment code cannot. Every record is an
AST node written through the host (`host.isis_node`); there is no second log. A run ends in `Delivered`
(branch pushed, draft opened) or `Held` (record written, mailed). Nothing is merged or force-pushed.

usage (library): ctx = isis.Ctx(repo, base, request, host, workers); isis.run(ctx)
`workers` has one method per W-contract: pick, claim, rubric, cases, tests, plan, cut, reaper, judge,
exam. A reply of the wrong shape raises Refused. `host` is Horus's Run (see isis_host.py in Horus).
"""
import ast
import copy
import hashlib
import json
import re
import subprocess
import sys
from collections import deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import isis_canary                                                    # noqa: E402
import isis_find                                                      # noqa: E402
import knot as K                                                      # noqa: E402
import order                                                          # noqa: E402
import tie as T                                                       # noqa: E402
import tombtests                                                      # noqa: E402
from knot import Stop                                                 # noqa: E402

TRIES_PER_CAUSE = 3
HEAL_CYCLES_PER_RUN = 3
UPDOWN_ROUNDS = 4
RINGS = 2
MAX_MOVES = 12
ALTERNATIVES_PER_ZONE = 3
CANDIDATE_BUDGET = 8
WORKERS = 4

HOLD_CAUSES = ['dirty-or-missing-base', 'no-baseline', 'unknown-target', 'ring-limit', 'claim-unsettled',
               'ambiguous', 'bad-test', 'pillar', 'bad-plan', 'tie-failed', 'ariadne-hold', 'heal-exhausted',
               'judge-fail', 'open-seam', 'push-failed', 'commit-fault']
_OPTIONS = ['allow one more try with a new plan', 'edit a claim or test', 'deliver the labeled branch',
            'abandon it']
HOLD_CHOICES = {cause: list(_OPTIONS) for cause in HOLD_CAUSES}
PERMITTED = ['patch', 'fresh-patch', 'check-reader', 'stop']
CHOICE_FIELDS = {'kind', 'operand', 'expected', 'check', 'program_id'}
DECISION_KIND = {'heal': 'patch', 'stall': 'check-reader', 'terminal_hold': 'stop'}
REFUSED_HOLD = {'I1': 'dirty-or-missing-base', 'I2': 'unknown-target', 'I3': 'no-baseline',
                'I4': 'claim-unsettled', 'I5': 'ambiguous', 'I6': 'bad-test', 'I7': 'bad-plan',
                'I8': 'heal-exhausted', 'I9': 'tie-failed', 'I10': 'heal-exhausted', 'I11': 'heal-exhausted',
                'I12': 'heal-exhausted', 'I13': 'judge-fail', 'I14': 'push-failed'}
EXTERNAL = {'repo path', 'base commit', 'request text', 'session dir', 'keys', 'HOLD_CHOICES',
            "state['rulings']", 'Ref'}


def _row(id, name, caller, input, output, recipient, passes, fail):
    return dict(id=id, name=name, caller=caller, input=input, output=output, recipient=recipient,
                passes=passes, fail=fail)


STEPS = [
    _row('I1', 'PIN', 'code', ['repo path', 'base commit', 'request text'], ['Pin'], ['I2', 'I3', 'I4', 'I6', 'I13', 'I14'],
         'clean tree, commit resolves', 'HOLD dirty-or-missing-base'),
    _row('I3', 'BASELINE', 'code: tests at the base commit in scratch', ['Pin'], ['report base'],
         ['I2', 'I5', 'I6', 'I11'], 'all tests ran, none not_run', 'HOLD no-baseline'),
    _row('I2', 'FIND', 'code index and expand; one pick worker; code widen', ['Pin', 'report base', 'request text'],
         ['Knot'], ['I4', 'I7'], 'every pick is in the index; each unknown seam widened once',
         'tick pick -> unknown-target; HOLD ring-limit'),
    _row('I4', 'UPDOWN', 'claim workers, up then down', ['Knot', 'gaps'], ['claims'], ['I5', 'I6', 'I7', 'I8', 'I13'],
         'a full round changes no claim', 'HOLD claim-unsettled'),
    _row('I5', 'RUBRIC', 'rubric worker', ['claims', 'Knot', 'report base', 'request text'], ['Rubric', 'gaps'],
         ['I4', 'I6', 'I7', 'I8', 'I11', 'I13'], 'code: rubric_gaps is empty', 'I4 for the gap; HOLD ambiguous'),
    _row('I6', 'TESTS', 'cases worker once, test worker, code tombstone tests',
         ['Pin', 'report base', 'Rubric', 'claims'], ['frozen tests'], ['I7', 'I9', 'I10', 'I11', 'I13', 'I14'],
         'each new test red at base and hashed', 'tick bad-test -> bad-test'),
    _row('I7', 'PLAN', 'plan worker; code order', ['Rubric', 'Knot', 'claims', 'frozen tests'], ['plan'],
         ['I8', 'I9', 'I10', 'I11'], 'order.check passes', 'tick bad-plan -> bad-plan; HOLD pillar'),
    _row('I8', 'CUT', 'up to WORKERS cut workers', ['plan', 'claims', 'frozen tests', 'failed groups'],
         ['candidate', 'receipts'], ['I9', 'I12'], 'a candidate passes the station tests', 'I12 with the receipts'),
    _row('I9', 'TIE', 'code tie.py', ['candidate', 'Knot', 'plan', 'frozen tests'], ['Knot', 'failed groups'],
         ['I10', 'I8', 'I12'], 'seams tied', 'I8 for the group; tick tie -> tie-failed'),
    _row('I10', 'OBSERVE', 'code isis_canary', ['candidate', 'Knot', 'plan', 'frozen tests'],
         ['matrix', 'tombstone records'], ['I11', 'I12', 'I13', 'I14'], 'matrix clean', 'I12 with the matrix'),
    _row('I11', 'RUN', 'code tests', ['candidate', 'frozen tests', 'matrix', 'report base', 'Rubric', 'isis/choice'],
         ['report run'], ['I12', 'I13', 'I14'], 'red and not_run empty; base greens still green', 'fuse once; else I12'),
    _row('I12', 'HEAL', 'Lovelace through coach; code applies the one move',
         ['matrix', 'report run', 'receipts', 'verdict', 'failed groups', "state['rulings']", 'spent'],
         ['isis/choice', 'candidate', 'spent'], ['I9', 'I11'], 'red cleared; patch stayed in its zone; not spent',
         'tick -> heal-exhausted; HOLD ariadne-hold'),
    _row('I13', 'JUDGE', 'fresh judges per gate, then a fresh examiner',
         ['Pin', 'claims', 'frozen tests', 'report run', 'matrix', 'tombstone records', 'Knot', 'Rubric', 'keys'],
         ['verdict'], ['I12', 'I14'], 'six PASS, examiner PASS, tree hash unchanged', 'I12; void: tick judge-void -> judge-fail'),
    _row('I14', 'CLOSE', 'code, then host', ['Knot', 'report run', 'matrix', 'tombstone records', 'frozen tests',
                                              'verdict', 'Pin', 'request text'], ['owner'], ['owner'],
         'every seam TIED or TOMBSTONED; examiner PASS', 'HOLD open-seam; tick push -> push-failed'),
]
RUN_ORDER = ['I1', 'I3', 'I2', 'I4', 'I5', 'I6', 'I7']


class Refused(Exception):
    """A worker reply failed validation, or a host action was refused. `retry` counts it."""


class Held(Exception):
    def __init__(self, record):
        super().__init__(record['cause'])
        self.record = record


class Delivered(Exception):
    pass


def refused(error):
    return isinstance(error, Refused) or type(error).__name__ == 'Refused'


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


class Ctx:
    def __init__(self, repo, base, request, host, workers, spec=None, coach=None, runner=None,
                 tombstone=None, open_pr=None, born=None):
        self.repo, self.base, self.request, self.spec = str(repo), base, request, spec
        self.host, self.workers = host, workers
        self.coach, self.runner, self.tombstone, self.open_pr = coach, runner, tombstone, open_pr
        self.born = born            # born.py screen of the new tests: born(work, files, tombstone_files) -> {test: verdict}
        host.isis_repo = str(repo)
        self.knot = self.report = self.branch = self.tip = self.pin = None
        self.step, self.station, self.evidence = None, None, []
        self.scratch = None
        self.frozen, self.claims, self.rubric, self.tests = {}, [], {}, {}
        self.patch = None
        self.stations = []
        self.index = []
        self.base_report = None
        self.picked = []


# -- counters and records ---------------------------------------------------------------------------

def counters(ctx):
    value, _ = ctx.host.isis_latest('isis/counters', ctx.patch)
    return value or dict(tries={}, heal_cycles=0, rounds={}, spent={})


def write_counters(ctx, value):
    ctx.host.isis_node('isis/counters', ctx.patch, value)


def record(ctx, kind, name, value, parents=()):
    return ctx.host.isis_node(kind, name, value, parents)


def set_knot(ctx, knot):
    ctx.knot = knot
    record(ctx, 'isis/knot', ctx.patch, {k: v for k, v in knot.items()})
    return knot


def enter(ctx, step_id, input_refs=()):
    ctx.step, ctx.evidence = step_id, list(input_refs)


def tick(ctx, cause, hold_cause):
    value = counters(ctx)
    value['tries'][cause] = value['tries'].get(cause, 0) + 1
    write_counters(ctx, value)
    if value['tries'][cause] > TRIES_PER_CAUSE:
        hold(ctx, hold_cause)


def retry(ctx, cause, hold_cause, fn):
    while True:
        try:
            result = fn()
            ctx.refusal = None
            return result
        except Exception as error:
            if not refused(error):
                raise
            ctx.refusal = str(error)
            tick(ctx, cause, hold_cause)


def zero_counts():
    return dict(red=0, not_run=0, changed_tests=0, canary_missing=0, canary_unexpected=0)


def hold(ctx, cause):
    if cause not in HOLD_CAUSES:
        raise ValueError(f'unknown hold cause {cause}')
    if ctx.knot is not None and ctx.patch:
        try:
            set_knot(ctx, K.refute(ctx.knot, cause))
        except Exception:
            pass
    counts = (ctx.report or {}).get('counts') or zero_counts()
    held = dict(patch=ctx.patch, step=ctx.step, cause=cause, tries=counters(ctx)['tries'].get(cause, 0)
                if ctx.patch else 0, evidence=list(ctx.evidence), branch=ctx.branch,
                station=ctx.station['id'] if isinstance(ctx.station, dict) else ctx.station,
                choices=HOLD_CHOICES[cause], counts=counts)
    name = ctx.patch or 'none'
    ref = record(ctx, 'isis.refuted', name, held)
    if ctx.tip:
        record(ctx, 'isis/label', name, dict(branch=ctx.branch, tip=ctx.tip, label='isis/unjudged', cause=cause))
    ctx.host.mail_put(ref['ref'], counts, held['choices'], name)
    raise Held(held)


# -- running tests ----------------------------------------------------------------------------------

LINE = re.compile(r'^(\S+) \(([\w.]+)\) \.\.\. (ok|FAIL|ERROR|skipped.*|expected failure)$')


def run_tests(root, tests_dir='tests'):
    """{test id: green|red|not_run}. A skipped or not-loaded test is never green."""
    done = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', tests_dir, '-v'],
                          cwd=root, capture_output=True, text=True, timeout=600)
    rows = {}
    for line in done.stderr.splitlines():
        found = LINE.match(line.strip())
        if found:
            ident, status = found.group(2), found.group(3)
            rows[ident] = 'green' if status in ('ok', 'expected failure') else \
                'not_run' if status.startswith('skipped') or '_FailedTest' in ident else 'red'
    for line in done.stderr.splitlines():
        if line.startswith('ERROR: ') and '_FailedTest' in line:
            rows[re.sub(r'^ERROR: \S+ \(([\w.]+)\)', r'\1', line)] = 'not_run'
    return rows


def make_report(ctx, rows, rubric=None, canary=None, base=None):
    named = {t for row in (rubric or {}).get('change', []) for t in row.get('changed_tests', [])}
    red = sorted(i for i, s in rows.items() if s == 'red' and i not in named)
    not_run = sorted(i for i, s in rows.items() if s == 'not_run' and i not in named)
    missing_named = sorted(n for n in named if n not in rows or rows[n] != 'green')
    changed = sorted(set(missing_named))
    canary = canary or dict(missing=0, unexpected=0, unknown=0)
    report = dict(green=sum(s == 'green' for s in rows.values()), red=red, not_run=not_run, changed_tests=changed,
                  canary=canary, rows=dict(rows),
                  counts=dict(red=len(red), not_run=len(not_run), changed_tests=len(changed),
                              canary_missing=canary['missing'], canary_unexpected=canary['unexpected']))
    if base is not None:
        regress = sorted(i for i, s in base['rows'].items()
                         if s == 'green' and rows.get(i) != 'green' and i not in named)
        report['regressed'] = regress
    return report


def report_ok(report, scope, rubric, base):
    return (not report['red'] and not report['not_run'] and not report.get('regressed')
            and not report.get('frozen_bad'))


def measure(ctx, scope, matrix=None):
    rows = (ctx.runner or run_tests)(ctx.scratch)
    pending = set(ctx.tests.get('ids', [])) - due_tests(ctx, scope)
    rows = {i: st for i, st in rows.items() if i not in pending}
    canary = dict(missing=len((matrix or {}).get('missing', [])), unexpected=len((matrix or {}).get('unexpected', [])),
                  unknown=len((matrix or {}).get('unknown', [])))
    report = make_report(ctx, rows, ctx.rubric, canary, ctx.base_report)
    bad = [p for p, digest in ctx.frozen.items() if not (ctx.scratch / p).is_file()
           or sha((ctx.scratch / p).read_text()) != digest]
    if bad:
        report['frozen_bad'] = bad
        report['red'] = sorted(set(report['red']) | {f'frozen:{p}' for p in bad})
        report['counts']['red'] = len(report['red'])
    return report


# -- the steps --------------------------------------------------------------------------------------

def git(path, *args, check=True):
    run = subprocess.run(['git', '-C', str(path), *args], capture_output=True, text=True)
    if check and run.returncode:
        raise Refused(run.stderr.strip()[-200:])
    return run.stdout


def I1(ctx):
    enter(ctx, 'I1', [])
    if not ctx.request or not str(ctx.request).strip():
        raise Stop('dirty-or-missing-base', 'empty request')
    try:
        parent = git(ctx.repo, 'rev-parse', '--verify', ctx.base + '^{commit}').strip()
    except Refused:
        raise Stop('dirty-or-missing-base', 'base does not resolve') from None
    if git(ctx.repo, 'status', '--porcelain').strip():
        raise Stop('dirty-or-missing-base', 'tree is not clean')
    files = {}
    for line in git(ctx.repo, 'ls-tree', '-r', parent).splitlines():
        meta, path = line.split('\t', 1)
        blob = subprocess.run(['git', '-C', ctx.repo, 'cat-file', 'blob', meta.split()[2]], capture_output=True).stdout
        files[path] = hashlib.sha256(blob).hexdigest()
    key = sha(ctx.request + parent)[:12]
    ctx.patch = key
    request_ref = ctx.host.put('request', ctx.request)
    pin = dict(parent=parent, files=files, request=request_ref, branch=f'isis/{key}', patch=key, spec=ctx.spec)
    ref = record(ctx, 'isis/pin', key, pin)
    ctx.pin = pin
    ctx.pin_ref = ref
    return pin


def I3(ctx, pin):
    enter(ctx, 'I3', [ctx.pin_ref['ref']])
    work = ctx.host.scratch(pin['parent'])
    try:
        rows = (ctx.runner or run_tests)(work)
        report = make_report(ctx, rows)
        report['fixture_api'] = sorted({n for n in _fixture_api(work)})
        report['touched'] = {}
    finally:
        ctx.host.release(work)
    if not rows or report['not_run'] or report['red']:
        raise Stop('no-baseline', f"{len(report['red'])} red, {len(report['not_run'])} not run at the base")
    record(ctx, 'report/base', ctx.patch, report)
    ctx.base_report = report
    return report


def _fixture_api(work):
    import ast
    names = set()
    sources = {p.stem for p in Path(work).glob('*.py')}
    for path in sorted((Path(work) / 'tests').rglob('*.py')):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.ImportFrom) and (node.module or '') in sources:
                names |= {f'{node.module}.{a.name}' for a in node.names}
    return names


def valid(shape, reply, name):
    if not isinstance(reply, dict) or not set(shape) <= set(reply):
        raise Refused(f'{name}: reply lacks {sorted(set(shape) - set(reply or {}))}')
    return reply


def I2(ctx, pin, base):
    enter(ctx, 'I2', [ctx.pin_ref['ref']])
    work = ctx.host.scratch(pin['parent'])
    try:
        index = isis_find.index(work)
        known = {s['symbol'] for s in index}
        reply = valid(['moves'], ctx.workers.pick(dict(request=ctx.request, index=index)), 'pick')
        picks = []
        for move in reply['moves']:
            for target in move.get('targets', []):
                if target not in known:
                    raise Refused(f'unknown-target {target}; valid: {sorted(known)[:40]}')
                picks.append(target)
        if not picks:
            raise Refused('pick named nothing')
        ctx.picked, ctx.index = picks, index
        knot = K.open(dict(patch=ctx.patch), isis_find.expand(work, picks, base, 1))
        ctx.knot = knot
        if any(s.get('unknown') for s in knot['seams']):
            more = isis_find.widen(knot, work)
            if more:
                knot = K.extend(knot, more, 2)
    finally:
        ctx.host.release(work)
    return set_knot(ctx, knot)


def groups(knot):
    out = {}
    for seam in knot['seams']:
        out.setdefault(seam.get('symbol') or seam['file'], []).append(seam)
    return out


def norm(text):
    return ' '.join(text.lower().split())


def I4(ctx, knot, only=None):
    enter(ctx, 'I4', [])
    wanted = None
    if only is not None:
        wanted = {g.get('seam') for g in only} | {s['id'] for s in knot['seams'] if s.get('claim') in
                                                {g.get('claim') for g in only if g.get('claim')}}
    claims = {c['id']: c for c in ctx.claims} if only is not None else {}
    value = counters(ctx)
    for number, (name, seams) in enumerate(sorted(groups(knot).items()), 1):
        if wanted is not None and not ({s['id'] for s in seams} & wanted):
            continue
        before, made = None, []
        for round_no in range(1, UPDOWN_ROUNDS + 1):
            now = []
            for direction in ('up', 'down'):
                reply = valid(['claims'], retry(ctx, 'refused:I4', 'claim-unsettled', lambda d=direction: ctx.workers.claim(
                    dict(request=ctx.request, seam_group=seams, neighbors=[s for s in knot['seams'] if s not in seams][:8],
                         spec=ctx.spec, round=round_no, direction=d, prior=made))), 'claim')
                now = reply['claims']
            texts = sorted(norm(c['text']) for c in now)
            made = now
            if texts == before:
                break
            before = texts
        else:
            raise Stop('claim-unsettled', name)
        for n, c in enumerate(made):
            cid = f'G{number}' if n == 0 else f'G{number}.{n}'
            claims[cid] = dict(id=cid, text=c['text'], counterexample=c.get('counterexample'), kind=c.get('kind', 'recovered'))
        for seam in seams:
            seam['claim'] = f'G{number}'
    ctx.claims = [claims[k] for k in sorted(claims)]
    for c in ctx.claims:
        record(ctx, f"claim/{c['id']}", ctx.patch, c)
    write_counters(ctx, value)
    return ctx.claims


def janus_pick(ctx, options, hold_cause):
    pick = getattr(ctx.workers, 'janus', None)
    if pick is None:
        raise Stop(hold_cause, 'no Janus bound')
    choice = pick(options)
    if not isinstance(choice, dict) or choice.get('choice') is None:
        raise Stop(hold_cause, 'Janus held')
    return choice['choice']


def rubric_gaps(rubric, knot, base, request):
    gaps = []
    covered = {s for row in rubric.get('change', []) for s in row.get('seams', [])}
    covered |= {s for row in rubric.get('keep', []) for s in row.get('seams', [])}
    covered |= {s for row in rubric.get('forbid', []) for s in row.get('except', [])}
    for seam in knot['seams']:
        if seam['id'] not in covered:
            gaps.append(dict(seam=seam['id'], claim=seam.get('claim'), reason='seam in no row'))
    text = ' '.join(r['text'] for r in rubric.get('change', []) if 'text' in r).lower() + ' ' + ' '.join(
        r.get('name', '') for r in rubric.get('forbid', [])).lower()
    for clause in [c for c in re.split(r'[.;\n]', request) if c.strip()]:
        words = {w for w in re.findall(r'[a-z_]{4,}', clause.lower())}
        if words and not any(w in text for w in words):
            gaps.append(dict(seam=None, claim=None, reason=f'clause uncovered: {clause.strip()[:60]}'))
    for row in rubric.get('keep', []):
        for test in row.get('tests', []):
            if base['rows'].get(test) != 'green':
                gaps.append(dict(seam=None, claim=None, reason='keep-red'))
    symbols = ' '.join(s.get('symbol') or '' for s in knot['seams'])
    for row in rubric.get('forbid', []):
        if row['name'] not in symbols and not any(row['name'] in (s.get('symbol') or '') for s in knot['seams']):
            gaps.append(dict(seam=None, claim=None, reason=f"forbid name {row['name']} missing"))
    return gaps


def I5(ctx, claims, knot, base):
    enter(ctx, 'I5', [])
    def ask_rubric(**more):
        got = valid(['rubric'], ctx.workers.rubric(dict(request=ctx.request, claims=claims, seams=knot['seams'], **more)), 'rubric')
        for row in got['rubric'].get('forbid', []):
            if not isinstance(row, dict) or not isinstance(row.get('name'), str) or not row['name']:
                raise Refused('rubric: every forbid row needs a string field "name" (one name per row)')
        loose = [g['reason'] for g in rubric_gaps(got['rubric'], knot, base, ctx.request)
                 if not g['seam'] and not g['claim'] and g['reason'] != 'keep-red']
        if loose:
            raise Refused('rubric: ' + '; '.join(loose[:4]) + '. A forbid name must be a code symbol that exists in the seams '
                          '(a function, command or field); a test that must go is a removal seam in a change row, not a forbid name.')
        return got
    reply = retry(ctx, 'refused:I5', 'ambiguous', lambda: ask_rubric(
        base_green=sorted(i for i, s in base['rows'].items() if s == 'green')))
    if reply.get('readings'):
        reading = janus_pick(ctx, reply['readings'], 'ambiguous')
        reply = ask_rubric(reading=reading, base_green=[])
    ctx.rubric = reply['rubric']
    changed = {x for row in ctx.rubric.get('change', []) for x in row.get('seams', [])}
    kept = {x for row in ctx.rubric.get('keep', []) for x in row.get('seams', [])}
    flagged = copy.deepcopy(ctx.knot)
    for seam in flagged['seams']:
        seam['keep'] = seam['id'] in kept and seam['id'] not in changed
    set_knot(ctx, flagged)
    record(ctx, 'isis/rubric', ctx.patch, ctx.rubric)
    return ctx.rubric


def born_adapter(ctx, work, files, tomb, witness):
    """Screen the model-written tests with born.py in patch mode: each must fail the base for the right reason,
    pass the right answer and fail every decoy. Tombstone tests are written by code and are not screened here.
    -> {test id: verdict}. A missing witness entry is a rejection."""
    import tempfile
    import born
    temp = Path(tempfile.mkdtemp(prefix='isis-born-'))
    try:
        tests = temp / 'tests'
        tests.mkdir()
        for path, text in files.items():
            (tests / Path(path).name).write_text(text)
        modules = sorted(p.name for p in Path(work).glob('*.py'))
        feature = dict(name='isis-' + str(ctx.patch), mode='patch', tests=str(tests), source=[str(work)], modules=modules)
        report = born.run(feature, dict(tests=witness or {}), 4)
        ctx.born_why = {m['test']: str(m.get('why') or '') for m in report['marks']}
        meaning = {'BORN_RED': 'fails the old tree by assertion, passes the right answer, fails every wrong answer',
                   'BORN_GREEN': 'a guard (kind keep): passes the old tree and the right answer, fails every wrong answer'}
        ctx.born_marks = {m['test']: dict(verdict=m['verdict'], meaning=meaning.get(m['verdict'], m.get('reason')),
                                          wrong_answers_tried=len((witness or {}).get(m['test'], {}).get('wrong') or []))
                          for m in report['marks']}
        return {m['test']: ('BORN_RED' if m['verdict'] == 'BORN_RED' else m['verdict'] if m['verdict'] != 'REJECT'
                            else m.get('reason', 'REJECT')) for m in report['marks']}
    finally:
        import shutil
        shutil.rmtree(temp, ignore_errors=True)


def I6(ctx, pin, base, rubric, claims):
    enter(ctx, 'I6', [])
    work = ctx.host.scratch(pin['parent'])
    try:
        cases_node, _ = ctx.host.isis_latest('isis/cases', ctx.patch)
        rows = [r for r in rubric.get('change', []) if not r.get('removal')]
        if cases_node is None and rows:
            reply = valid(['cases'], retry(ctx, 'refused:I6', 'bad-test', lambda: ctx.workers.cases(
                dict(change_rows=rows))), 'cases')
            cases_node = dict(cases=reply['cases'][:12 * len(rows)])
            record(ctx, 'isis/cases', ctx.patch, cases_node)
        files, witness = {}, {}
        if rows:
            reply = valid(['files', 'witness'], ctx.workers.tests(dict(
                cases=(cases_node or {}).get('cases', []), claims=claims, fixture_api=base.get('fixture_api', []))),
                'tests')
            files.update(reply['files'])
            witness = reply['witness']
        tomb = tombtests.write(rubric, work, ctx.knot['seams'])
        for path, text in {**files, **tomb}.items():
            target = work / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
        rows_now = (ctx.runner or run_tests)(work)
        new = {i: st for i, st in rows_now.items() if i not in base['rows']}
        for row in rubric.get('forbid', []):         # code-written tombstone tests: the name is in the base tree,
            if all(new.get(i) == 'green' for i in tomb_ids(row['id'])):    # so some facet must be red
                raise Refused(f"bad-test: no tombstone test of {row['name']} is red at base")
        if files:
            screen = ctx.born or (lambda w, f, t: born_adapter(ctx, w, f, t, witness))
            for ident, verdict in screen(work, files, tomb).items():
                if verdict not in ('BORN_RED', 'BORN_GREEN'):
                    hint = (' FIX: an error raised inside the repository code on the old tree never counts, even with base_raises. Wrap the call '
                            'in the test: try: result = call(...) except Exception as error: self.fail(str(error)), then assert on result. '
                            'base_raises only covers an error the test itself raises, such as AttributeError for a name that does not exist yet.') \
                        if verdict == 'crash' else ''
                    raise Refused(f'bad-test: {ident} is {verdict}: ' + getattr(ctx, 'born_why', {}).get(ident, '')[:400] + hint)
        ctx.frozen = {p: sha(t) for p, t in {**files, **tomb}.items()}
        ctx.tests = dict(files=files, tombstone=tomb, ids=sorted(new))
    finally:
        ctx.host.release(work)
    record(ctx, 'isis/tests', ctx.patch, dict(frozen=ctx.frozen, ids=ctx.tests['ids']))
    return ctx.tests


def tomb_ids(row_id):
    names = ['test_1_no_definition', 'test_2_no_import', 'test_3_no_string_or_config_mention', 'test_4_no_use']
    return [f'test_tombstone_{row_id}.Gone{row_id}.{n}' for n in names]


def I7(ctx, rubric, knot, claims, tests):
    enter(ctx, 'I7', [])
    reply = valid(['moves'], ctx.workers.plan(dict(rubric=rubric, knot=knot, claims=claims, tests=tests)), 'plan')
    options = [reply['moves']] + list(reply.get('alternatives') or [])
    moves = options[0] if len(options) == 1 else options[janus_pick(ctx, options, 'bad-plan')]
    known = {s['symbol'] for s in ctx.index}
    moves = copy.deepcopy(moves)
    for move in moves:
        move.setdefault('seams', [])
        move['made'] = not all(t in known for t in move['targets']) and move['kind'] == 'add'
    # A move that only writes into a test file is not a move: the tests were written and frozen at I6.
    def in_tests(m):
        zs = m.get('zones') or ([m['zone']] if m.get('zone') else [])
        return bool(zs) and all(z['file'] in ctx.frozen for z in zs)
    dropped = [m for m in moves if in_tests(m)]
    if dropped and len(dropped) < len(moves):
        gone = {x for m in dropped for x in m['seams']}
        moves = [m for m in moves if m not in dropped]
        knot = copy.deepcopy(knot)
        for seam in knot['seams']:
            if seam['id'] in gone:
                seam['keep'] = True
    if len(moves) > MAX_MOVES:
        raise Stop('pillar', f'{len(moves)} moves')
    # Test files are written, frozen and hashed at I6, so a seam inside one needs no move.
    seen = copy.deepcopy(knot)
    for seam in seen['seams']:
        if seam['file'] in ctx.frozen:
            seam['keep'] = True
    problems = order.check(moves, seen)
    if any(p.startswith('pillar') for p in problems):
        raise Stop('pillar', problems[0])
    if problems:
        raise Refused('bad-plan: ' + '; '.join(problems))
    pairs = reply.get('pairs') or []                 # seams that must agree: one atomic station (checked here)
    known_seams = {x['id'] for x in knot['seams']}
    for number, group in enumerate(pairs, 1):
        if not set(group) <= known_seams:
            raise Refused(f'bad-plan: pair {group} names an unknown seam')
    knot = copy.deepcopy(knot)
    for number, group in enumerate(pairs, 1):
        for seam in knot['seams']:
            if seam['id'] in group:
                seam['pair'] = f'P{number}'
    stations = order.stations(moves, knot)
    if not stations:
        raise Stop('bad-plan', 'no stations')
    new_ids = [i for i in tests.get('ids', []) if not i.startswith('test_tombstone_')]
    change = rubric.get('change', [])
    rows = []
    for r in change:
        mine = r.get('tests') or [i for i in new_ids if r['id'].lower() in i.lower()] or (
            new_ids if len(change) == 1 or r is change[-1] else [])
        rows.append(dict(id=r['id'], moves=r.get('moves') or [m['id'] for m in moves], tests=mine))
    for row in rubric.get('forbid', []):
        owners = [m['id'] for m in moves if m['kind'] == 'remove' and any(
            row['name'].split('.')[-1] == t.split('.')[-1] for t in m['targets'])]
        if owners:
            rows.append(dict(id=row['id'], moves=owners, tests=tomb_ids(row['id'])))
    order.attach_tests(stations, rows)
    knot = K.extend_moves(knot, moves, stations)
    set_knot(ctx, knot)
    ctx.stations = stations
    plan = dict(moves=moves, stations=stations)
    record(ctx, 'isis/plan', ctx.patch, plan)
    return plan


def reset(ctx):
    git(ctx.scratch, 'reset', '-q', '--hard', ctx.tip or ctx.pin['parent'])
    git(ctx.scratch, 'clean', '-fdq', '-e', '__pycache__')
    for path, text in {**ctx.tests.get('files', {}), **ctx.tests.get('tombstone', {})}.items():
        (ctx.scratch / path).parent.mkdir(parents=True, exist_ok=True)
        (ctx.scratch / path).write_text(text)


def apply_zone(root, zone, text):
    path = Path(root) / zone['file']
    lines = path.read_text().splitlines(keepends=True) if path.is_file() else []
    start, end = zone['start'], zone['end']
    new = text if text.endswith('\n') or not text else text + '\n'
    if zone.get('delete'):
        new = ''
    lines[start - 1:end] = [new] if new else []
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(''.join(lines))
    return len(new.splitlines()) - (end - start + 1)


def I8(ctx, scope, claims, only=None):
    enter(ctx, 'I8', [])
    ids = set(scope['moves'])
    moves = [m for m in ctx.knot['moves'] if m['id'] in ids]
    if only:
        owned = {m['id'] for m in moves if any(s in (only if isinstance(only, list) else []) for s in m['seams'])}
        moves = [m for m in moves if m['id'] in owned] or moves
    receipts = []
    options = []
    asked = None
    for move in moves:
        for n, zone in enumerate(move_zones(move)):
            key = move['id'] if len(move_zones(move)) == 1 else f"{move['id']}:{n}"
            if zone.get('delete'):
                options.append(((move, zone), ['']))
                continue
            if asked is None:
                asked = valid(['parts'], retry(ctx, 'refused:I8', 'heal-exhausted', lambda: ctx.workers.cut(dict(
                    station=scope, zone_text={f"{m['id']}:{i}" if len(move_zones(m)) > 1 else m['id']:
                                              zone_text(ctx, z) for m in moves for i, z in enumerate(move_zones(m))},
                    rubric_rows=ctx.rubric.get('change', []), claims=claims,
                    tie_failure=getattr(ctx, 'tie_failure', None)))), 'cut')
            parts = asked['parts'].get(key) or next(iter(asked['parts'].values()), [])
            options.append(((move, zone), parts[:ALTERNATIVES_PER_ZONE]))
    combos = [[]]
    for target, parts in options:
        combos = [c + [(target, p)] for c in combos for p in parts or ['']]
    for number, combo in enumerate(combos[:CANDIDATE_BUDGET], 1):
        reset(ctx)
        applied = []
        for (move, zone), text in sorted(combo, key=lambda c: (c[0][1]['file'], -c[0][1]['start'])):
            applied.append((dict(move, zone=zone), apply_zone(ctx.scratch, zone, text)))
        rows = (ctx.runner or run_tests)(ctx.scratch)
        bad = sorted(i for i, s in rows.items() if s != 'green' and i in station_tests(ctx, scope))
        receipts.append(dict(candidate=number, red=bad))
        if not bad:
            ctx.applied = applied
            return ctx.scratch, receipts
    reset(ctx)
    return None, receipts


def due_tests(ctx, scope):
    """Frozen tests that this scope must already pass: those attached to it and to every earlier station."""
    if scope is None:
        return set(ctx.tests.get('ids', []))
    position = next((i for i, st in enumerate(ctx.stations) if st['id'] == scope['id']), len(ctx.stations))
    due = set(scope.get('tests', []))
    for st in ctx.stations[:position + 1]:
        due |= set(st.get('tests', []))
    return due


def station_tests(ctx, scope):
    named = {t for row in ctx.rubric.get('change', []) for t in row.get('changed_tests', [])}
    base_green = {i for i, s in ctx.base_report['rows'].items() if s == 'green'}
    return (base_green - named) | due_tests(ctx, scope)


def move_zones(move):
    return move.get('zones') or ([move['zone']] if move.get('zone') else [])


def zone_text(ctx, zone):
    path = ctx.scratch / zone['file']
    lines = path.read_text().splitlines() if path.is_file() else []
    return '\n'.join(lines[zone['start'] - 1:zone['end']])


def I9(ctx, scope, cand):
    enter(ctx, 'I9', [])
    later = [m for m in ctx.knot['moves'] if scope is not None and m['id'] not in scope['moves']]
    knot, failed = T.tie(ctx.scratch, ctx.knot, scope, later_moves=later, allowed=())
    set_knot(ctx, knot)
    return knot, [f for f in failed]


def I10(ctx, scope, cand):
    enter(ctx, 'I10', [])
    placements = isis_canary.roster(ctx.knot, scope, ctx.rubric)
    matrix = isis_canary.observe(placements, ctx.scratch)
    knot = ctx.knot
    if matrix['clean']:
        for seam in knot['seams']:
            move = next((m for m in knot['moves'] if m['id'] == seam.get('move')), None)
            if move and move['kind'] == 'remove' and seam['status'] == K.TIED and (
                    scope is None or move['id'] in scope['moves']):
                knot = (ctx.tombstone or tombstone_stub)(ctx, knot, matrix, seam)
                set_knot(ctx, knot)
        set_knot(ctx, knot)
    record(ctx, f"isis/matrix/{(scope or {'id': 'all'})['id']}", ctx.patch, matrix)
    return matrix, ctx.knot


def tombstone_stub(ctx, knot, matrix, seam):
    """The removal record of one seam: its old bytes by hash, the FORBID row's test, and the readers it had.
    The matrix is clean, so the old name is absent where the seam was; the tombstone tests prove it for the
    whole tree when they run (I11). Code only. Needs a FORBID row for the name, else the seam stays TIED and
    `knot.close` holds with open-seam."""
    move = next((m for m in knot['moves'] if m['id'] == seam.get('move')), {'targets': []})
    names = [t.split('.')[-1] for t in move['targets']] + [(seam.get('symbol') or '').split('.')[-1]]
    row = next((r for r in ctx.rubric.get('forbid', []) if r['name'].split('.')[-1] in names), None)
    name = row['name'] if row else names[0]
    if not matrix['clean']:
        raise Stop('open-seam', f'canary matrix not clean for {name}')
    if row is None and seam['file'].startswith('tests/'):
        # A removed test has no tombstone test (a test cannot check its own absence); the clean matrix says the
        # definition is gone from its file, and the run lists every test id: the id must be missing from it.
        old = ctx.host.put('tombstone', dict(file=seam['file'], span=seam['span'], before=seam.get('before')))
        return K.tombstone(knot, seam['id'], seam.get('before') or sha(seam['file']), old['sha256'],
                           f'test {name} removed', [], 'canary matrix clean', f'absent:{seam["file"]}::{name}')
    if row is None:
        raise Stop('open-seam', f'no FORBID row for {name}')
    old = ctx.host.put('tombstone', dict(file=seam['file'], span=seam['span'], before=seam.get('before')))
    readers = [s['id'] for s in knot['seams'] if s.get('symbol') == seam.get('symbol') and s['id'] != seam['id']]
    return K.tombstone(knot, seam['id'], seam.get('before') or sha(seam['file']), old['sha256'],
                       f'{name} removed', readers, 'canary matrix clean', tomb_ids(row['id'])[0])


def I11(ctx, scope, cand, matrix, base, rubric):
    enter(ctx, 'I11', [])
    report = measure(ctx, scope, matrix)
    ctx.report = report
    record(ctx, 'report/run', ctx.patch, {k: v for k, v in report.items() if k != 'rows'} | dict(rows=report['rows']))
    return report


def tie_detail(ctx, failed):
    """What a worker needs to see about a failed tie: the parse error message with the text around it."""
    detail = []
    for item in failed:
        if item.startswith('parse:'):
            _, file, line = item.split(':')
            path = Path(ctx.scratch) / file
            text = path.read_text()
            try:
                ast.parse(text)
                message = 'parses now'
            except SyntaxError as error:
                message = f'{error.msg} (line {error.lineno})'
            rows = text.splitlines()
            at = int(line)
            detail.append(dict(failed=item, error=message, lines={n: rows[n - 1] for n in range(max(1, at - 4), min(len(rows), at + 3) + 1)}))
        else:
            detail.append(dict(failed=item))
    return detail


def settle(ctx, scope, cand, queue, rubric, base, claims):
    while True:
        knot, failed = I9(ctx, scope, cand)
        hard = [f for f in failed if not f.startswith('parse:')] + [f for f in failed if f.startswith('parse:')]
        if failed:
            ctx.tie_failure = tie_detail(ctx, failed)
            for g in failed:
                tick(ctx, 'tie:' + g, 'tie-failed')
            if scope is None:
                cand = heal(ctx, None, 'tie', failed=failed)
                continue
            cand, receipts = I8(ctx, scope, claims, only=None)
            if cand is None:
                cand = heal(ctx, scope, 'cut', receipts=receipts)
            continue
        matrix, knot = I10(ctx, scope, cand)
        if not matrix['clean']:
            cand = heal(ctx, scope, 'canary', matrix=matrix)
            continue
        report = I11(ctx, scope, cand, matrix, base, rubric)
        record_effect(ctx, report)
        if report_ok(report, scope, rubric, base):
            return report, matrix, ctx.knot, scope
        if scope and scope.get('predicted_green') and not scope.get('fused') and queue:
            scope = order.fuse(scope, queue.popleft())
            cand, receipts = I8(ctx, scope, claims)
            if cand is None:
                cand = heal(ctx, scope, 'cut', receipts=receipts)
            continue
        cand = heal(ctx, scope, 'red', matrix=matrix, report=report)


def commit_station(ctx, scope):
    if not ctx.host.has_changes(ctx):          # a station whose text was already in place commits nothing
        return
    retry(ctx, 'commit', 'commit-fault', lambda: ctx.host.commit_station(ctx, scope))
    ctx.branch = ctx.pin['branch']
    shifted = copy.deepcopy(ctx.knot['moves'])
    for move, delta in getattr(ctx, 'applied', []):
        for other in shifted:
            for zone in move_zones(other):
                if zone['file'] == move['zone']['file'] and zone['start'] > move['zone']['end']:
                    zone['start'] += delta
                    zone['end'] += delta
    if getattr(ctx, 'applied', None):
        set_knot(ctx, K.extend_moves(ctx.knot, shifted, ctx.knot['stations']))
    ctx.applied = []


def judged(ctx, pin, claims, tests, report, matrix, tombstones, knot, rubric):
    work = ctx.host.scratch(ctx.tip or pin['parent'], repo=ctx.scratch, readonly=True)
    try:
        before = ctx.host.tree_hash(work)
        verdict = I13(ctx, work, pin, claims, tests, report, matrix, tombstones, knot, rubric)
        verdict['void'] = ctx.host.tree_hash(work) != before
    finally:
        ctx.host.release(work)
    return verdict


def I13(ctx, work, pin, claims, tests, report, matrix, tombstones, knot, rubric):
    enter(ctx, 'I13', [])
    gates = {}
    for gate in ('G1', 'G2', 'G3', 'G4', 'G5', 'G6'):
        reply = valid([gate], retry(ctx, 'refused:I13', 'judge-fail', lambda g=gate: ctx.workers.judge(dict(
            gate=g, claim='this patch does every CHANGE row and breaks no KEEP row', pin=pin, claims=claims,
            tests=tests, report=report, matrix=matrix, tombstone_records=tombstones, knot=knot, rubric=rubric,
            born_at_base=getattr(ctx, 'born_marks', {}), diff=git(ctx.scratch, 'diff', pin['parent'], 'HEAD')[:30000],
            workspace=str(work)))), 'judge')
        gates[gate] = reply[gate]
    exam = valid(['verdict'], retry(ctx, 'refused:I13', 'judge-fail', lambda: ctx.workers.exam(
        dict(report=report, rubric=rubric, branch=ctx.branch))), 'exam')
    failed = [g for g, v in gates.items() if v != 'PASS'] + ([] if exam['verdict'] == 'PASS' else ['examiner'])
    verdict = dict(gates, examiner=exam['verdict'], examiner_report=dict(verdict=exam['verdict'],
                   findings=exam.get('findings', [])), failed=failed, all_pass=not failed, void=False)
    record(ctx, 'isis/verdict', ctx.patch, verdict)
    return verdict


# -- heal and Lovelace ------------------------------------------------------------------------------

def choice_hash(kind, operand):
    return sha(f'{kind}{operand or ""}')


def spend(ctx, cause, choice):
    value = counters(ctx)
    spent = value['spent'].setdefault(cause, [])
    ch = choice_hash(choice['kind'], choice.get('operand'))
    if any(s['ch'] == ch for s in spent):
        raise Refused(f'spent move {choice["kind"]} {choice.get("operand")}')
    spent.append(dict(ch=ch, kind=choice['kind'], operand=choice.get('operand'), effect=None))
    write_counters(ctx, value)


def zone_nodes(ctx, evidence):
    """Names of nodes (file::name) inside the zone of the failing seams."""
    return {f"{s['file']}::{(s.get('symbol') or '').split('.')[-1]}" for s in (ctx.knot or {}).get('seams', [])
            if s.get('symbol')} | {f"{m['zone']['file']}::{t.split('.')[-1]}" for m in (ctx.knot or {}).get('moves', [])
                                  if m.get('zone') for t in m['targets']}


def lovelace(ctx, cause, ruling, **evidence):
    value = counters(ctx)
    n = value['tries'].get(cause, 0)
    frame = dict(caller='isis', occurrence=f'{ctx.patch}:{cause}:{n}', commission=ctx.pin['request'], cause=cause,
                 tries=n, limit=TRIES_PER_CAUSE, evidence=list(ctx.evidence), ruling=ruling,
                 spent=[{k: s[k] for k in ('kind', 'operand', 'effect')} for s in value['spent'].get(cause, [])],
                 permitted=list(PERMITTED))
    asked = ctx.coach or (lambda f: ctx.host.coach(ctx, f))
    decision = asked(frame)
    choice = decision if isinstance(decision, dict) and 'kind' in decision else map_decision(decision)
    extra = set(choice) - CHOICE_FIELDS
    if extra:
        raise Refused(f'choice has extra fields {sorted(extra)}')
    if choice['kind'] not in PERMITTED:
        raise Refused(f'kind {choice["kind"]} is not permitted')
    if choice['kind'] in ('patch', 'fresh-patch'):
        operand = choice.get('operand')
        if not operand or operand not in zone_nodes(ctx, evidence):
            raise Refused(f'operand {operand} is outside the failing zone')
        if operand.split('::')[0] in ctx.frozen:
            raise Refused(f'operand {operand} is in a frozen test file')
    elif choice.get('operand'):
        raise Refused('check-reader and stop take no operand')
    if choice['kind'] != 'stop':
        spend(ctx, cause, choice)
    record(ctx, 'isis/choice', ctx.patch, dict(choice, cause=cause, attempt_effect=None))
    return choice


def map_decision(decision):
    if isinstance(decision, dict) and decision.get('decision') in DECISION_KIND:
        kind = DECISION_KIND[decision['decision']]
        return {k: v for k, v in dict(decision.get('choice') or {}, kind=kind).items() if k in CHOICE_FIELDS}
    raise Refused('no usable decision')


def record_effect(ctx, report):
    value = counters(ctx)
    latest, _ = ctx.host.isis_latest('isis/choice', ctx.patch)
    if not latest or latest.get('attempt_effect') is not None:
        return
    effect = 'cleared' if report_ok(report, None, ctx.rubric, ctx.base_report) else 'red:' + ','.join(report['red'][:3])
    for entries in value['spent'].values():
        for entry in entries:
            if entry['ch'] == choice_hash(latest['kind'], latest.get('operand')) and entry['effect'] is None:
                entry['effect'] = effect
    write_counters(ctx, value)
    record(ctx, 'isis/choice', ctx.patch, dict(latest, attempt_effect=effect))


def reader_check(ctx, evidence):
    """check-reader: re-run the tie scan and the canary observation on the same candidate."""
    knot, failed = I9(ctx, ctx.station, ctx.scratch)
    return ctx.scratch


def locate(root, node):
    import ast
    file, _, name = node.partition('::')
    tree = ast.parse((Path(root) / file).read_text())
    for item in ast.walk(tree):
        if isinstance(item, (ast.FunctionDef, ast.ClassDef)) and item.name == name:
            return file, item.lineno, item.end_lineno
    raise Refused(f'node {node} not found')


def apply_choice(ctx, choice, evidence):
    if choice['kind'] == 'check-reader':
        return reader_check(ctx, evidence)
    reply = valid(['node', 'patch'], ctx.workers.reaper(dict(evidence, choice=choice)), 'reaper')
    if reply['node'] != choice['operand']:
        raise Refused(f"reaper patched {reply['node']}, not {choice['operand']}")
    file, start, end = locate(ctx.scratch, reply['node'])
    apply_zone(ctx.scratch, dict(file=file, start=start, end=end), reply['patch'])
    zone = [s['id'] for s in ctx.knot['seams'] if s['file'] == file]
    set_knot(ctx, K.reopen(ctx.knot, zone, 'healed', allow_tombstoned=True))
    return ctx.scratch


def heal(ctx, scope, cause, **evidence):
    ruling = ctx.host.latest_audit_ruling(ctx)
    from_judge = 'verdict' in evidence
    if ruling and (ruling.get('hold') or ruling.get('repair_allowed') is not True):
        hold(ctx, 'ariadne-hold')
    enter(ctx, 'I12', [])
    value = counters(ctx)
    value['heal_cycles'] += 1
    write_counters(ctx, value)
    exhausted = 'judge-fail' if from_judge else 'heal-exhausted'
    if value['heal_cycles'] > HEAL_CYCLES_PER_RUN:
        hold(ctx, exhausted)
    tick(ctx, cause, exhausted)
    choice = retry(ctx, 'refused:I12', 'heal-exhausted', lambda: lovelace(ctx, cause, ruling, **evidence))
    if choice['kind'] == 'stop':
        hold(ctx, exhausted)
    return retry(ctx, 'refused:I12', 'heal-exhausted', lambda: apply_choice(ctx, choice, evidence))


# -- close and run ----------------------------------------------------------------------------------

def I14(ctx, knot, report, matrix, verdict, pin):
    enter(ctx, 'I14', [])
    if verdict['examiner'] != 'PASS':
        raise Stop('open-seam', 'the examiner did not pass')
    closed = K.close(knot)
    set_knot(ctx, closed)
    counts = report['counts']
    body = ('Draft patch run. Counts: red %d, not_run %d, changed tests %d, canary missing %d, canary unexpected %d.'
            % (counts['red'], counts['not_run'], counts['changed_tests'], counts['canary_missing'],
               counts['canary_unexpected']))
    ctx.open_pr_callback = ctx.open_pr
    retry(ctx, 'push', 'push-failed', lambda: ctx.host.push_branch(ctx, ctx.branch))
    pr = retry(ctx, 'push', 'push-failed', lambda: ctx.host.draft_pr(ctx, body))
    record(ctx, 'isis/close', ctx.patch, dict(branch=ctx.branch, pr=pr, counts=counts))
    record(ctx, 'isis/label', ctx.patch, dict(branch=ctx.branch, tip=ctx.tip, label=None))
    return dict(branch=ctx.branch, pr=pr, counts=counts)


def run(ctx):
    queue = deque()
    try:
        pin = I1(ctx)
        ctx.scratch = ctx.host.scratch(pin['parent'])
        ctx.tip = None
        base = I3(ctx, pin)
        knot = retry(ctx, 'pick', 'unknown-target', lambda: I2(ctx, pin, base))
        claims = I4(ctx, knot)
        while True:
            rubric = I5(ctx, claims, knot, base)
            gaps = rubric_gaps(rubric, knot, base, ctx.request)
            if not gaps:
                break
            value = counters(ctx)
            for g in gaps:
                if not g['claim'] and not g['seam']:
                    raise Stop('no-baseline' if g['reason'] == 'keep-red' else 'ambiguous')
                k = g['claim'] or g['seam']
                value['rounds'][k] = value['rounds'].get(k, 0) + 1
                if value['rounds'][k] > UPDOWN_ROUNDS:
                    raise Stop('claim-unsettled')
            write_counters(ctx, value)
            claims = I4(ctx, knot, only=gaps)
        tests = retry(ctx, 'bad-test', 'bad-test', lambda: I6(ctx, pin, base, rubric, claims))
        for path, text in {**tests['files'], **tests['tombstone']}.items():    # frozen tests join the tree
            (ctx.scratch / path).parent.mkdir(parents=True, exist_ok=True)
            (ctx.scratch / path).write_text(text)
        plan = retry(ctx, 'bad-plan', 'bad-plan', lambda: I7(ctx, rubric, ctx.knot, claims, tests))
        queue = deque(plan['stations'])
        report = matrix = None
        ctx.tip = None
        while queue:
            st = queue.popleft()
            ctx.station = st
            cand, receipts = I8(ctx, st, claims)
            if cand is None:
                cand = heal(ctx, st, 'cut', receipts=receipts)
            report, matrix, knot, st = settle(ctx, st, cand, queue, rubric, base, claims)
            commit_station(ctx, st)
        while True:
            verdict = judged(ctx, pin, claims, tests, report, matrix, K.tombstone_records(ctx.knot), ctx.knot, rubric)
            if verdict['void']:
                tick(ctx, 'judge-void', 'judge-fail')
                continue
            if verdict['all_pass']:
                break
            cand = heal(ctx, None, 'judge', verdict=verdict)
            report, matrix, knot, _ = settle(ctx, None, cand, deque(), rubric, base, claims)
            commit_station(ctx, None)
        result = I14(ctx, ctx.knot, report, matrix, verdict, pin)
        return result
    except Stop as stop:
        hold(ctx, stop.cause)
    except Held:
        raise
    except Exception as error:
        if refused(error):
            hold(ctx, REFUSED_HOLD.get(ctx.step, 'heal-exhausted'))
        raise
