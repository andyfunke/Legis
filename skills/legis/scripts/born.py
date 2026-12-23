#!/usr/bin/env python3
"""Born red, born green: run each new test on a stand-in, a right answer and a wrong answer.

No model. A test is accepted only if it can fail for the right reason and can pass a right answer.

usage: born.py FEATURE.json --out DIR [--jobs 4]
       born.py verify FEATURE.json MARKS.json          (no test is run; hashes only)

FEATURE.json: {"name": NAME, "mode": "new" | "patch", "tests": DIR, "source": [DIR, ...],
               "modules": ["pkg/x.py", ...], "workspace": DIR (optional),
               "witness": FILE (optional: otherwise every *.witness.json under tests),
               "expected": [TEST_ID, ...] (optional),
               "cases": [LEAF_TITLE, ...] (optional: the enumerated cases; each must be named by the
               "case" field of some witness entry, or it is `unwritten`)}
`source` is laid in order. In mode new, every module in `modules` is first replaced by the stand-in.
In mode patch, the modules are the existing code and nothing is replaced.

WITNESS files: one beside each test file, test_x.py -> test_x.witness.json, x.test.ts ->
x.test.witness.json (the test writer's own, so two writers never overwrite each other).
Each is JSON: {"tests": {TEST_ID: {"kind": "new" | "change" | "keep",
      "base_raises": EXCEPTION_NAME (a change test in mode patch whose red on the old code is one
                     named exception, such as TypeError for a new signature; nothing else),
      "right": {MODULE: OVERLAY}, "wrong": [{"why": TEXT, "files": {MODULE: OVERLAY}}]}}}
A file named tests/NAME is support code beside the tests (a kind "support" test checks a checker or
a double, not the product: it must pass the base and fail a decoy of that support code).
Python overlay: the definitions it holds replace same-named top-level definitions of the module
(or are added). TypeScript overlay: the whole module text. A decoy is a believable wrong answer.

Rules, in the order they are applied to one test (a new test may die on the stand-in, which is
nothing, in any way but a load error; a wrong answer must make it fail by an assertion, or by the
one exception the test names in base_raises):
  unwritten   a name in `expected` that no test file declares, or an enumerated case that no
              witness entry names. It counts as red and goes to the test writer.
  no_witness  no entry, no decoy, or a decoy equal to the right answer or to the base.
  skips       the test skips, expects failure or is todo on any run: neither colour.
  base        new/change: it must FAIL on the base (stand-in, or the code before the patch). A pass
              is born_green (rejected). A load error (import, name, syntax) or a timeout is a crash,
              rejected. In mode new any other failure counts as red, marked base_red "crash",
              because a helper may die on nothing; the wrong answers then carry the proof. In mode
              patch the failure must be an assertion or the named exception. keep/support: it
              must PASS on the base.
  right       it must PASS with the right answer laid over the base.
  wrong       it must FAIL by an assertion with every wrong answer. A pass is passes_wrong.
Accepted new/change tests are BORN_RED. Accepted keep tests are BORN_GREEN.

Mark: per test, test_sha (its own source), file_sha (its whole file), base_sha, right_sha,
wrong_shas, kind, verdict and the key of this script. Horus refuses a test whose mark is missing
or whose hashes no longer match.
"""
import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SKIP = shutil.ignore_patterns('__pycache__', 'node_modules')
TIMEOUT = 60
HERE = Path(__file__).resolve()

LOAD_ERRORS = ('ImportError', 'ModuleNotFoundError', 'NameError', 'SyntaxError', 'IndentationError')
PY_STANDIN = '''\
class _Meta(type):
    def __call__(cls, *a, **k): return _Void()
    def __getattr__(cls, name):
        if name.startswith('__'): raise AttributeError(name)
        return _Void()
class _Void:
    """Nothing: every call, attribute and item is nothing, and it is never equal to anything."""
    def __getattr__(self, name):
        if name.startswith('__'): raise AttributeError(name)
        return _Void()
    def __call__(self, *a, **k): return _Void()
    def __bool__(self): return False
    def __eq__(self, other): return False
    def __ne__(self, other): return True
    __hash__ = object.__hash__
    def __len__(self): return 0
    def __iter__(self): return iter(())
    def __contains__(self, item): return False
    def __getitem__(self, item): return _Void()
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def __lt__(self, o): return False
    def __gt__(self, o): return False
    def __le__(self, o): return False
    def __ge__(self, o): return False
    def __str__(self): return ''
    def __int__(self): return 0
    def __index__(self): return 0
    def __float__(self): return 0.0
    def __format__(self, spec): return ''
    def __neg__(self): return _Void()
    def __abs__(self): return _Void()
    def __add__(self, o): return _Void()
    __radd__ = __sub__ = __rsub__ = __mul__ = __rmul__ = __truediv__ = __rtruediv__ = __add__
    __floordiv__ = __mod__ = __pow__ = __and__ = __or__ = __add__
    def __repr__(self): return '<nothing>'
    def __await__(self): return iter(())
def __getattr__(name):
    if name.startswith('__'): raise AttributeError(name)
    return _Meta(name, (), {})
'''

TS_VOID = '''\
const V: any = new Proxy(function () {}, {
  get: (_t, k) => (k === Symbol.toPrimitive ? () => '' : k === 'then' ? undefined : V),
  apply: () => V,
  construct: () => V,
});
'''


def sha(text):
    return hashlib.sha256(text.encode() if isinstance(text, str) else text).hexdigest()


def merged_witness(paths):
    """The witness entries of several files as one. A test named twice is an error."""
    tests = {}
    for path in sorted(str(p) for p in paths):
        for name, entry in json.loads(Path(path).read_text()).get('tests', {}).items():
            if name in tests:
                raise ValueError(f'{name} has two witness entries')
            tests[name] = entry
    return dict(tests=tests)


def witness_files(tests):
    return sorted(Path(tests).rglob('*.witness.json'))


def typed(tests):
    return any(Path(tests).rglob('*.test.ts'))


# ---- what the tests declare ------------------------------------------------------------------

def declared(tests):
    """test id -> (file, source of the test, file text). Same ids as report.py."""
    found, root = {}, Path(tests)
    for path in sorted(root.rglob('*')) if root.is_dir() else []:
        rel = path.relative_to(root)
        if path.name.startswith('test') and path.suffix == '.py':
            module = '.'.join(rel.with_suffix('').parts)
            text = path.read_text(encoding='utf-8')
            try:
                tree = ast.parse(text)
            except (SyntaxError, ValueError):
                continue
            for node in tree.body:
                if isinstance(node, ast.ClassDef):
                    for m in node.body:
                        if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                                and m.name.startswith('test'):
                            found[f'{module}.{node.name}.{m.name}'] = (
                                path, ast.get_source_segment(text, m) or '', text)
        elif path.name.endswith('.test.ts'):
            text = path.read_text(encoding='utf-8')
            for m in re.finditer(r'\b(?:test|it)\(\s*[\'"`](.+?)[\'"`]', text):
                found[m[1]] = (path, text[m.start():m.start() + 4000], text)
    return found


# ---- building the base and the overlays --------------------------------------------------------

def merge_python(base, overlay):
    """Replace or add the overlay's top-level definitions in the base module text."""
    tree, new = ast.parse(base), ast.parse(overlay)
    names = {}
    for node in new.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names[node.name] = node
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names[target.id] = node
    out, used = [], set()
    for node in tree.body:
        key = getattr(node, 'name', None) or next(
            (t.id for t in getattr(node, 'targets', []) if isinstance(t, ast.Name)), None)
        if key in names and key not in used:
            out.append(names[key])
            used.add(key)
        else:
            out.append(node)
    extra = [n for n in new.body if n not in out and not (
        getattr(n, 'name', None) in used)
        and not any(isinstance(t, ast.Name) and t.id in used for t in getattr(n, 'targets', []))]
    imports = [n for n in extra if isinstance(n, (ast.Import, ast.ImportFrom))]
    rest = [n for n in extra if n not in imports]
    tree.body = imports + [n for n in out] + rest
    # keep the module-level __getattr__ last so it only answers what is missing
    tree.body.sort(key=lambda n: isinstance(n, ast.FunctionDef) and n.name == '__getattr__')
    return ast.unparse(ast.fix_missing_locations(tree)) + '\n'


def ts_imports(tests):
    """module -> names the tests import from ../src/<module>."""
    found = {}
    for path in Path(tests).rglob('*.test.ts'):
        text = path.read_text(encoding='utf-8')
        for m in re.finditer(r'import\s+(type\s+)?([^\'";]*?)\s+from\s+[\'"]((?:\.\./)+src/[^\'"]+)[\'"]',
                             text):
            module = re.sub(r'^(?:\.\./)+src/', '', m[3])
            names = found.setdefault(module, set())
            for part in re.findall(r'[\w$]+(?:\s+as\s+[\w$]+)?', m[2].replace('{', ' ').replace('}', ' ')):
                name = part.split(' as ')[0].strip()
                if name and name != 'type':
                    names.add(name)
    return found


def standin(feature):
    """module path -> stand-in text, for the modules the feature names."""
    out = {}
    if typed(feature['tests']):
        imports = ts_imports(feature['tests'])
        for module in feature['modules']:
            if feature.get('ports', {}).get(module) is not None:
                names = feature['ports'][module]
                out[module] = TS_VOID + ''.join(f'export const {n}: any = V;\n' for n in names) \
                    + 'export default V;\n'
                continue
            stem = re.sub(r'\.tsx?$', '', module).removeprefix('src/')
            names = sorted(imports.get(stem, set()) | imports.get(stem + '.ts', set())
                           | imports.get(module.removeprefix('src/'), set()))
            out[module] = TS_VOID + ''.join(f'export const {n}: any = V;\n' for n in names) \
                + 'export default V;\n'
    else:
        for module in feature['modules']:
            if module.endswith('.py'):
                out[module] = PY_STANDIN
    return out


def base_files(feature):
    """module path -> text of the base (stand-in, or the code as it stands)."""
    if feature.get('mode', 'new') == 'new':
        return standin(feature)
    out = {}
    for module in feature['modules']:
        for root in reversed(feature['source']):
            if (Path(root)/module).is_file():
                out[module] = (Path(root)/module).read_text(encoding='utf-8')
                break
    return out


def apply(base, overlay, ts):
    files = dict(base)
    for module, text in (overlay or {}).items():
        files[module] = text if ts or module not in files else merge_python(files[module], text)
    return files


def lay(feature, files, scratch):
    """The runner's tree: workspace, source, tests. Returns (source dir, tests dir)."""
    scratch = Path(scratch).resolve()
    ts = typed(feature['tests'])
    if feature.get('workspace'):
        shutil.copytree(feature['workspace'], scratch, ignore=SKIP, dirs_exist_ok=True)
    source = scratch/('src' if ts else 'source')
    for root in feature['source']:
        if Path(root).is_dir():
            shutil.copytree(root, source, ignore=SKIP, dirs_exist_ok=True)
    for module, text in files.items():
        if module.startswith('tests/'):          # support code beside the tests: laid below
            continue
        path = source/module
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        if not ts:                                   # packages the stand-in needs to import
            for parent in list(path.relative_to(source).parents)[:-1]:
                init = source/parent/'__init__.py'
                if not init.exists():
                    init.write_text(PY_STANDIN)
    shutil.copytree(feature['tests'], scratch/'tests', ignore=SKIP, dirs_exist_ok=True)
    for module, text in files.items():
        if module.startswith('tests/'):
            path = scratch/module
            before = (Path(feature['tests'])/module[6:])
            path.write_text(text if typed(feature['tests']) or not before.is_file()
                            else merge_python(before.read_text(encoding='utf-8'), text),
                            encoding='utf-8')
    return source, scratch/'tests'


# ---- running one test --------------------------------------------------------------------------

CHILD = r'''
import json, sys, traceback, unittest
class R(unittest.TextTestResult):
    rows, why = {}, {}
    def mark(self, test, result, err=None):
        self.rows[test.id()] = result
        if err:
            frames = traceback.extract_tb(err[2])
            self.why[test.id()] = dict(kind=err[0].__name__,
                error=''.join(traceback.format_exception_only(*err[:2]))[-400:],
                frames=[[f.filename, f.lineno] for f in frames])
    def addSuccess(self, t): self.mark(t, 'passed')
    def addFailure(self, t, e): self.mark(t, 'failed', e)
    def addError(self, t, e): self.mark(t, 'failed', e)
    def addSkip(self, t, r): self.mark(t, 'skipped')
    def addExpectedFailure(self, t, e): self.mark(t, 'skipped')
    def addUnexpectedSuccess(self, t): self.mark(t, 'failed')
    def addSubTest(self, t, s, e):
        if e: self.mark(t, 'failed', e)
suite_dir, source_dir, out, name = sys.argv[1:5]
sys.path.insert(0, source_dir); sys.path.insert(0, suite_dir)
tests = unittest.TestLoader().loadTestsFromName(name)
unittest.TextTestRunner(stream=sys.stderr, resultclass=R).run(tests)
json.dump(dict(rows=R.rows, why=R.why), open(out, 'w'))
'''


def outcome(feature, files, test):
    """One run of one test: {result: passed|failed|skipped|none, assertion: bool, error}."""
    with tempfile.TemporaryDirectory() as scratch:
        source, tests = lay(feature, files, scratch)
        ts = typed(feature['tests'])
        if ts:
            (source.parent/'package.json').write_text('{"type": "module"}')
            pattern = '--test-name-pattern=^' + re.escape(test).replace('\\ ', ' ') + '$'
            names = [str(p) for p in sorted(tests.rglob('*.test.ts'))]
            try:
                done = subprocess.run(
                    ['node', '--experimental-strip-types', '--no-warnings', '--test',
                     '--test-reporter=tap', pattern] + names, capture_output=True, text=True,
                    cwd=source.parent, timeout=TIMEOUT)
            except subprocess.TimeoutExpired:
                return dict(result='none', assertion=False, error='timeout')
            result, error = 'none', ''
            for line in done.stdout.splitlines():
                m = re.match(r'\s*(ok|not ok) \d+ - (.*?)(?: # (SKIP|TODO).*)?$', line)
                if m and m[2].strip() == test:
                    result = 'skipped' if m[3] else 'passed' if m[1] == 'ok' else 'failed'
            blob = done.stdout
            if result == 'failed':
                m = re.search(r"code: '?(ERR_\w+|[\w_]+)'?", blob)
                error = (re.search(r'error: (.*)', blob) or [0, ''])[1][:300]
                assertion = 'ERR_ASSERTION' in blob or 'AssertionError' in blob
                inner = re.findall(r'(?:file://)?(/[\w./-]+\.tsx?):\d+', blob)
                in_code = bool(inner) and '/src/' in inner[0] and '/tests/' not in inner[0]
                return dict(result='failed', assertion=assertion and not in_code, in_code=in_code,
                            exc='Error' if not ('Cannot find module' in blob or 'SyntaxError' in blob) else 'ImportError',
                            error=error)
            return dict(result=result, assertion=False, error=error)
        out = Path(scratch)/'out.json'
        try:
            subprocess.run([sys.executable, '-B', '-c', CHILD, str(tests), str(source), str(out), test],
                           cwd=scratch, timeout=TIMEOUT, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
        except subprocess.TimeoutExpired:
            return dict(result='none', assertion=False, error='timeout')
        if not out.exists():
            return dict(result='none', assertion=False, error='did not run')
        found = json.loads(out.read_text())
        if not found['rows']:
            return dict(result='none', assertion=False, error='did not run')
        result = found['rows'].get(test)
        if result is None:      # a loader failure is reported under another id
            bad = next(iter(found['rows'].values()))
            why = next(iter(found['why'].values()), {})
            return dict(result='failed' if bad == 'failed' else 'none', assertion=False,
                        error=why.get('error', 'did not load'))
        why = found['why'].get(test, {})
        inner = (why.get('frames') or [[None, 0]])[-1][0] or ''
        in_code = Path(inner).is_relative_to(source) if inner else False
        return dict(result=result, assertion=why.get('kind') == 'AssertionError' and not in_code,
                    exc=why.get('kind'), in_code=in_code, error=why.get('error', '').strip()[-300:])


def suite_outcomes(feature, files, tests_only=None):
    """The whole suite in one process: test id -> outcome. Used for the base run, which has no
    overlay, so every test shares it. A test that does not appear did not run."""
    with tempfile.TemporaryDirectory() as scratch:
        source, tests = lay(feature, files, scratch)
        if typed(feature['tests']):
            (source.parent/'package.json').write_text('{"type": "module"}')
            names = [str(p) for p in sorted(tests.rglob('*.test.ts'))]
            try:
                done = subprocess.run(
                    ['node', '--experimental-strip-types', '--no-warnings', '--test',
                     '--test-reporter=tap'] + names, capture_output=True, text=True,
                    cwd=source.parent, timeout=TIMEOUT * 4)
            except subprocess.TimeoutExpired:
                return {}
            found, current = {}, None
            for line in done.stdout.splitlines():
                m = re.match(r'\s*(ok|not ok) \d+ - (.*?)(?: # (SKIP|TODO).*)?$', line)
                if m and not m[2].endswith('.test.ts'):
                    current = m[2].strip()
                    result = 'skipped' if m[3] else 'passed' if m[1] == 'ok' else 'failed'
                    if found.get(current, {}).get('result') != 'failed':
                        found[current] = dict(result=result, assertion=False, error='', blob='')
                elif current and found.get(current, {}).get('result') == 'failed':
                    found[current]['blob'] += line + '\n'
            for name, row in found.items():
                blob = row.pop('blob')
                if row['result'] == 'failed':
                    inner = re.findall(r'(?:file://)?(/[\w./-]+\.tsx?):\d+', blob)
                    in_code = bool(inner) and '/src/' in inner[0] and '/tests/' not in inner[0]
                    row['assertion'] = ('ERR_ASSERTION' in blob or 'AssertionError' in blob) and not in_code
                    row['in_code'] = in_code
                    row['exc'] = 'Error' if not ('Cannot find module' in blob or 'SyntaxError' in blob) else 'ImportError'
                    row['error'] = (re.search(r'error: (.*)', blob) or [0, ''])[1][:300]
            return found
        out = Path(scratch)/'out.json'
        try:
            subprocess.run([sys.executable, '-B', '-c', CHILD_ALL, str(tests), str(source), str(out)],
                           cwd=scratch, timeout=TIMEOUT * 4, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
        except subprocess.TimeoutExpired:
            return {}
        if not out.exists():
            return {}
        found = json.loads(out.read_text())
        rows = {}
        for test, result in found['rows'].items():
            why = found['why'].get(test, {})
            inner = (why.get('frames') or [[None, 0]])[-1][0] or ''
            in_code = Path(inner).is_relative_to(source) if inner else False
            rows[test] = dict(result=result, exc=why.get('kind'), in_code=in_code,
                              assertion=why.get('kind') == 'AssertionError' and not in_code,
                              error=why.get('error', '').strip()[-300:])
        return rows


CHILD_ALL = CHILD.replace(
    "suite_dir, source_dir, out, name = sys.argv[1:5]", "suite_dir, source_dir, out = sys.argv[1:4]"
).replace("tests = unittest.TestLoader().loadTestsFromName(name)",
          "tests = unittest.TestLoader().discover(suite_dir, top_level_dir=suite_dir)")


def classify(base):
    """The base run alone, for a new test: the code for its fate."""
    if base is None or base['result'] == 'none':
        return 'no_run'
    if base['result'] == 'skipped':
        return 'skips'
    if base['result'] == 'passed':
        return 'born_green'
    if base['assertion']:
        return 'red'
    return 'load_error' if base.get('exc') in LOAD_ERRORS or not base.get('exc') else 'red_crash'


def ts_exports(files):
    names = set()
    for text in files:
        names |= set(re.findall(r'export\s+(?:declare\s+)?(?:async\s+)?(?:const|let|var|function\*?|class|enum)\s+([\w$]+)', text))
        for block in re.findall(r'export\s*\{([^}]*)\}', text):
            for part in block.split(','):
                n = part.strip().split(' as ')[-1].strip()
                if n:
                    names.add(n)
    return names


def screen(plan, jobs=4):
    """Audit saved suites with no witness: the stand-in for every module of the plan, then the
    real code. -> {feature: {counts, rows}}. Nothing here is a mark."""
    every = [m for f in plan['features'] for m in f['modules']]
    out = {}
    for f in plan['features']:
        feature = dict(name=f['name'], mode='new', tests=f['tests'], source=f['source'],
                       modules=every, workspace=f.get('workspace'))
        if typed(f['tests']):
            # ports: what each module of the plan really exports
            feature['ports'] = {}
            for m in every:
                for root in reversed(f['source']):
                    if (Path(root)/m).is_file() and m.endswith(('.ts', '.tsx')):
                        feature['ports'][m] = sorted(ts_exports([(Path(root)/m).read_text()]))
                        break
            feature['modules'] = list(feature['ports'])
        known = declared(f['tests'])
        base = suite_outcomes(feature, standin(feature))
        real = suite_outcomes(feature, {})
        rows = []
        for test in sorted(known):
            b, r = base.get(test), real.get(test)
            rows.append(dict(test=test, base=classify(b), base_error=(b or {}).get('error', '')[:160],
                             real=(r or {}).get('result', 'none'),
                             real_error=(r or {}).get('error', '')[:160]))
        counts = {}
        for row in rows:
            counts[row['base']] = counts.get(row['base'], 0) + 1
        out[f['name']] = dict(counts=counts, rows=rows)
    return out


# ---- one test's verdict ------------------------------------------------------------------------

def red_by(outcome_, allowed, crash=False):
    """How a failed run failed: 'assertion', 'declared' (the one named exception), 'crash' (only
    where crash is True: the base is nothing, so a helper may die on it) or None."""
    if outcome_.get('result') != 'failed' or outcome_.get('in_code'):
        return None
    if outcome_.get('assertion'):
        return 'assertion'
    exc = outcome_.get('exc')
    if exc in LOAD_ERRORS or not exc:
        return None
    if allowed and exc == allowed:
        return 'declared'
    return 'crash' if crash else None


def judge(feature, base, test, entry, info, base_run=None):
    """-> record. `info` is (file, source, text) from the test files."""
    ts = typed(feature['tests'])
    kind = entry.get('kind', 'new') if entry else None
    patch = feature.get('mode', 'new') == 'patch'
    record = dict(test=test, kind=kind, evidence={})
    path, source, text = info

    def reject(code, why):
        record.update(verdict='REJECT', reason=code, why=why)
        return record

    right = (entry or {}).get('right') or {}
    wrong = (entry or {}).get('wrong') or []
    record.update(test_sha=sha(source), file_sha=sha(text), base_sha=sha(json.dumps(base, sort_keys=True)),
                  right_sha=sha(json.dumps(right, sort_keys=True)),
                  base_raises=(entry or {}).get('base_raises'),
                  wrong_shas=[sha(json.dumps(w.get('files', {}), sort_keys=True)) for w in wrong])
    if not entry:
        return reject('no_witness', 'no right answer and no wrong answer were handed over')
    if kind not in ('new', 'change', 'keep', 'support') or (kind == 'keep' and not patch) \
            or (kind in ('new',) and patch):
        return reject('no_witness', f'kind {kind!r} does not fit mode {feature.get("mode", "new")}')
    if kind not in ('keep', 'support') and not right:
        return reject('no_witness', 'no right answer')
    if not wrong:
        return reject('no_witness', 'no wrong answer (decoy)')
    shas = set(record['wrong_shas'])
    if len(shas) < len(wrong) or record['right_sha'] in shas or any(
            not w.get('files') for w in wrong):
        return reject('no_witness', 'a decoy is empty or equal to the right answer or another decoy')
    if kind not in ('keep', 'support') and apply(base, right, ts) == base:
        return reject('no_witness', 'the right answer is the base')
    if any(apply(base, w['files'], ts) == base for w in wrong) and kind not in ('keep', 'support'):
        return reject('no_witness', 'a decoy is the base')
    for source_file in ('right',):
        pass
    # 1 base
    b = (base_run or {}).get(test) or outcome(feature, base, test)
    record['evidence']['base'] = b
    if b['result'] == 'skipped':
        return reject('skips', 'the test skips on the base')
    if b['result'] == 'none':
        return reject('no_run', 'the test did not run on the base: ' + b['error'])
    if kind in ('keep', 'support'):
        if b['result'] != 'passed':
            return reject('keep_not_green', 'a keep test must pass the code as it stands: ' + b['error'])
    else:
        if b['result'] == 'passed':
            return reject('born_green', 'passes on the base, so it cannot tell nothing from the right answer')
        named = entry.get('base_raises')
        record['base_red'] = red_by(b, named, crash=feature.get('mode', 'new') == 'new')
        if not record['base_red']:
            return reject('crash', 'fails on the base without an assertion in the test: ' + b['error'])
    # 2 right
    if kind not in ('keep', 'support'):
        r = outcome(feature, apply(base, right, ts), test)
        record['evidence']['right'] = r
        if r['result'] == 'skipped':
            return reject('skips', 'the test skips with the right answer')
        if r['result'] != 'passed':
            return reject('rejects_right', 'fails with the right answer: ' + r['error'])
    # 3 wrong
    for i, w in enumerate(wrong):
        d = outcome(feature, apply(base, w['files'], ts), test)
        record['evidence'][f'wrong{i}'] = d
        if d['result'] == 'skipped':
            return reject('skips', f'the test skips with wrong answer {i}')
        if d['result'] == 'passed':
            return reject('passes_wrong', f'passes with wrong answer {i}: {w.get("why", "")}')
        if d['result'] == 'none' or not red_by(d, (entry or {}).get('base_raises')):
            return reject('wrong_crash', f'wrong answer {i} fails by crash, not by an assertion: ' + d['error'])
    record['verdict'] = 'BORN_GREEN' if kind in ('keep', 'support') else 'BORN_RED'
    return record


def run(feature, witness, jobs=4):
    known = declared(feature['tests'])
    base = base_files(feature)
    entries = witness.get('tests', {})
    ids = sorted(known)
    base_run = suite_outcomes(feature, base)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        records = list(pool.map(
            lambda t: judge(feature, base, t, entries.get(t), known[t], base_run), ids))
    for name in feature.get('expected', []):
        if name not in known:
            records.append(dict(test=name, verdict='REJECT', reason='unwritten',
                                why='the case list names a test that no file declares'))
    covered = {e.get('case') for t, e in entries.items() if t in known and e.get('case')}
    for title in feature.get('cases', []):
        if title not in covered:
            records.append(dict(test='case:' + title, verdict='REJECT', reason='unwritten',
                                why='no test names this enumerated case in its witness entry'))
    me = hashlib.sha256(HERE.read_bytes()).hexdigest()
    stale = sorted(set(entries) - set(known))
    summary = {}
    for r in records:
        key = r['verdict'] if r['verdict'] != 'REJECT' else 'REJECT:' + r['reason']
        summary[key] = summary.get(key, 0) + 1
    return dict(feature=feature['name'], mode=feature.get('mode', 'new'), script=me,
                cases=sorted(feature.get('cases', [])),
                witness_sha=sha(json.dumps(witness, sort_keys=True)), summary=summary,
                witness_without_test=stale, marks=records)


def verify(feature, report):
    """Hashes only. -> list of problems; empty means every test has a current, accepted mark."""
    known = declared(feature['tests'])
    base = base_files(feature)
    witness = json.loads(Path(feature['witness']).read_text()) if feature.get('witness') \
        else merged_witness(witness_files(feature['tests']))
    entries = witness.get('tests', {})
    ts = typed(feature['tests'])
    marks = {m['test']: m for m in report.get('marks', [])}
    problems = []
    if report.get('script') != hashlib.sha256(HERE.read_bytes()).hexdigest():
        problems.append('born.py changed since the marks were made')
    for test, (path, source, text) in sorted(known.items()):
        m = marks.get(test)
        if not m:
            problems.append(f'{test}: no mark')
            continue
        if m.get('verdict') not in ('BORN_RED', 'BORN_GREEN'):
            problems.append(f'{test}: rejected ({m.get("reason")})')
            continue
        e = entries.get(test) or {}
        now = dict(test_sha=sha(source), file_sha=sha(text),
                   base_sha=sha(json.dumps(base, sort_keys=True)),
                   right_sha=sha(json.dumps(e.get('right') or {}, sort_keys=True)),
                   wrong_shas=[sha(json.dumps(w.get('files', {}), sort_keys=True))
                               for w in e.get('wrong') or []])
        for k, v in now.items():
            if m.get(k) != v:
                problems.append(f'{test}: {k} changed after the mark')
    return problems


def check(test_paths, witness_paths, report, cases=None):
    """What Horus asks, with no run and no feature file: do the marks fit the files as they are
    now? -> {invalid: [...], rejected: [{test, reason, why}]}. `invalid` means the report cannot be
    trusted (a missing mark, a changed hash, another script); `rejected` is an honest refusal
    that goes back to the test writer."""
    invalid, rejected = [], []
    paths = [str(p) for p in test_paths]
    if not paths:
        return dict(invalid=['no test file'], rejected=[])
    witness_paths = [p for p in witness_paths or [] if Path(p).is_file()]
    if not witness_paths:
        return dict(invalid=['no witness file'], rejected=[])
    root = os.path.commonpath([str(Path(p).parent) for p in paths])
    known = declared(root)
    known = {t: v for t, v in known.items() if str(v[0]) in paths}
    try:
        witness = merged_witness(witness_paths)
    except ValueError as error:
        return dict(invalid=[str(error)], rejected=[])
    entries = witness.get('tests', {})
    marks = {m['test']: m for m in report.get('marks', [])}
    if report.get('script') != hashlib.sha256(HERE.read_bytes()).hexdigest():
        invalid.append('the marks were made by another born.py')
    if cases is not None and report.get('cases') != sorted(cases):
        invalid.append('the report did not use the enumerated case list')
    if report.get('witness_sha') != sha(json.dumps(witness, sort_keys=True)):
        invalid.append('the witness file changed after the marks')
    for test, (path, source, text) in sorted(known.items()):
        m = marks.get(test)
        if not m:
            invalid.append(f'{test}: no mark')
            continue
        e = entries.get(test) or {}
        now = dict(test_sha=sha(source), file_sha=sha(text),
                   right_sha=sha(json.dumps(e.get('right') or {}, sort_keys=True)),
                   wrong_shas=[sha(json.dumps(w.get('files', {}), sort_keys=True))
                               for w in e.get('wrong') or []])
        changed = [k for k, v in now.items() if m.get(k) != v]
        if changed:
            invalid.append(f'{test}: {", ".join(changed)} changed after the mark')
        elif m.get('verdict') not in ('BORN_RED', 'BORN_GREEN'):
            rejected.append(dict(test=test, reason=m.get('reason'), why=(m.get('why') or '')[:300]))
    for m in report.get('marks', []):
        if m.get('reason') == 'unwritten':
            rejected.append(dict(test=m['test'], reason='unwritten', why=m.get('why')))
    return dict(invalid=invalid, rejected=rejected)


def resolve(feature, folder):
    """Paths in a feature file are relative to the file."""
    def one(value):
        return str((Path(folder)/value).resolve()) if value and not os.path.isabs(value) else value
    out = dict(feature)
    for key in ('tests', 'workspace', 'witness'):
        if out.get(key):
            out[key] = one(out[key])
    out['source'] = [one(x) for x in out.get('source', [])]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('args', nargs='+')
    ap.add_argument('--out')
    ap.add_argument('--jobs', type=int, default=4)
    a = ap.parse_args()
    if a.args[0] == 'screen':
        plan = json.loads(Path(a.args[1]).read_text())
        found = screen(plan, a.jobs)
        out = Path(a.out or '.')
        out.mkdir(parents=True, exist_ok=True)
        (out/'screen.json').write_text(json.dumps(found, indent=1, sort_keys=True))
        total = {}
        for v in found.values():
            for k, n in v['counts'].items():
                total[k] = total.get(k, 0) + n
        print(json.dumps(total, sort_keys=True))
        return
    if a.args[0] == 'verify':
        feature = resolve(json.loads(Path(a.args[1]).read_text()), Path(a.args[1]).resolve().parent)
        problems = verify(feature, json.loads(Path(a.args[2]).read_text()))
        print(json.dumps(problems, indent=1))
        sys.exit(1 if problems else 0)
    feature = resolve(json.loads(Path(a.args[0]).read_text()), Path(a.args[0]).resolve().parent)
    witness = json.loads(Path(feature['witness']).read_text()) if feature.get('witness') \
        else merged_witness(witness_files(feature['tests']))
    report = run(feature, witness, a.jobs)
    out = Path(a.out or '.')
    out.mkdir(parents=True, exist_ok=True)
    (out/f"born-{feature['name']}.json").write_text(json.dumps(report, indent=1, sort_keys=True))
    print(json.dumps(report['summary'], sort_keys=True))
    sys.exit(0 if all(m['verdict'] in ('BORN_RED', 'BORN_GREEN') for m in report['marks']) else 2)


if __name__ == '__main__':
    main()
