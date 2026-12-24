"""Reference suite runner for the bound runner position: Python unittest and TypeScript node:test.

It runs a suite against the feature's source, then again with the named modules blanked:
the same names, every function body returning nothing. It reports cases; Horus judges them.
A suite holding *.test.ts files is TypeScript: they import the source as ../src/<module>, and
blanking needs TYPESCRIPT, the installed `typescript` package.

usage: python3 -B run_suite.py SUITE_DIR SOURCE_DIR MODULE [MODULE ...]
MODULE paths are relative to SOURCE_DIR. Exit 0 only when Horus would accept the two runs.
The suite is executed as code, so run it where that is safe.
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CHILD = r'''
import json, os, sys, traceback, unittest

class Cases(unittest.TextTestResult):
    rows = {}
    why = {}
    def mark(self, test, result, err=None):
        name = test.id()
        if self.rows.get(name) != 'failed':
            self.rows[name] = result
        if err and name not in self.why:
            frames = traceback.extract_tb(err[2])
            self.why[name] = dict(error=''.join(traceback.format_exception_only(*err[:2]))[-600:],
                                     frames=[[f.filename, f.lineno] for f in frames])
    def startTest(self, test):
        os.environ['RHA_FLOW_TEST'] = test.id()
        super().startTest(test)
    def stopTest(self, test):
        super().stopTest(test)                       # tearDownClass and the next setUpClass are no test's
        os.environ.pop('RHA_FLOW_TEST', None)
    def addSuccess(self, test): self.mark(test, 'passed')
    def addFailure(self, test, err): self.mark(test, 'failed', err)
    def addError(self, test, err): self.mark(test, 'failed', err)
    def addSkip(self, test, reason): self.mark(test, 'skipped')
    def addExpectedFailure(self, test, err): self.mark(test, 'skipped')
    def addUnexpectedSuccess(self, test): self.mark(test, 'failed')
    def addSubTest(self, test, subtest, err):
        if err: self.mark(test, 'failed', err)

suite_dir, source_dir, out = sys.argv[1:4]
sys.path.insert(0, source_dir)
tests = unittest.TestLoader().discover(suite_dir, top_level_dir=suite_dir)
runner = unittest.TextTestRunner(stream=sys.stderr, resultclass=Cases)
runner.run(tests)
with open(out, 'w') as handle:
    json.dump(dict(rows=Cases.rows, why=Cases.why), handle)
'''


RUNTIME = Path(__file__).resolve().parent/'flow_py.py'     # copied in as _flow.py
RUNTIME_TS = Path(__file__).resolve().parent/'flow_ts.mjs'
# Loads the TypeScript runtime so that one which fails to load changes nothing.
LOAD_TS = ('data:text/javascript,try%7Bawait%20import(process.env.RHA_FLOW_RUNTIME)%7D'
           'catch%7B%7D')


class Blank(ast.NodeTransformer):
    def visit_FunctionDef(self, node):
        node.body = [ast.Return(value=ast.Constant(value=None))]
        return node

    visit_AsyncFunctionDef = visit_FunctionDef


def environment(flow):
    """The child's environment. Canaries record only when this run was given a log."""
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    env.pop('RHA_FLOW_FILE', None)
    env.pop('RHA_FLOW_TEST', None)
    if flow:
        env['RHA_FLOW_FILE'] = str(Path(flow).resolve())
    return env


def cases(suite_dir, source_dir, timeout=None, flow=None):
    """One run in its own process. A crash or timeout reports no case."""
    with tempfile.TemporaryDirectory() as scratch:
        out = Path(scratch)/'cases.json'
        try:
            subprocess.run([sys.executable, '-B', '-c', CHILD, str(Path(suite_dir).resolve()),
                            str(source_dir), str(out)], cwd=scratch, timeout=timeout,
                           stdout=sys.stderr, check=False,
                           env=environment(flow))
        except subprocess.TimeoutExpired:
            return []
        if not out.exists():
            return []
        found = json.loads(out.read_text())
        return [dict(found['why'].get(k, {}), id=k, result=v)
                for k, v in sorted(found['rows'].items())]


def blank_typescript(path):
    done = subprocess.run(['node', str(Path(__file__).resolve().parent/'ts_nodes.mjs'), 'blank',
                           str(path)], capture_output=True, text=True)
    if done.returncode:
        raise ValueError('blank failed (set TYPESCRIPT): ' + done.stderr[-300:])
    path.write_text(done.stdout)


def typescript_cases(suite_dir, source, timeout=None, flow=None):
    """node --test over the suite, beside the source as ../src."""
    tests = source.parent/'tests'
    shutil.copytree(suite_dir, tests, dirs_exist_ok=True)
    if not (source.parent/'package.json').exists():
        (source.parent/'package.json').write_text('{"type": "module"}')
    files = [str(p) for p in sorted(tests.rglob('*.test.ts'))]
    try:
        runtime = ['--import', LOAD_TS] if flow else []
        env = dict(environment(flow), RHA_FLOW_RUNTIME=RUNTIME_TS.resolve().as_uri())
        done = subprocess.run(['node', '--experimental-strip-types', '--no-warnings', *runtime,
                               '--test', '--test-reporter=tap'] + files, capture_output=True,
                              text=True, cwd=source.parent, timeout=timeout or 180,
                              env=env)
    except subprocess.TimeoutExpired:
        return []
    found, detail, open_case = {}, {}, None
    for line in done.stdout.splitlines():
        match = re.match(r'\s*(ok|not ok) \d+ - (.*?)(?: # (SKIP|TODO).*)?$', line)
        if not match or match[2].endswith('.test.ts'):
            if open_case is not None:
                if line.strip() == '...':
                    open_case = None
                else:
                    detail[open_case].append(line.strip())
            continue
        name = match[2].strip()
        open_case = name if match[1] == 'not ok' else None
        if open_case:
            detail.setdefault(name, [])
        result = 'skipped' if match[3] else 'passed' if match[1] == 'ok' else 'failed'
        if found.get(name) != 'failed':
            found[name] = result
    rows = []
    for name, result in sorted(found.items()):
        row = dict(id=name, result=result)
        if result == 'failed':
            text = '\n'.join(detail.get(name, []))
            said = re.search(r"^error: (?:\|-\n)?(.*?)(?=^\w+: |\Z)", text, re.M | re.S)
            row['error'] = ' '.join((said[1] if said else text).split())[:600].strip("'")
            # Stack lines are innermost first; the report reads the last frame as innermost.
            row['frames'] = [[m[1], int(m[2])] for m in re.finditer(
                r'(?:file://)?(/[\w./-]+\.tsx?):(\d+)', text)][::-1]
        rows.append(row)
    return rows


def run(suite_dir, source_dir, modules, blank=False, timeout=None, workspace=None, flow=None):
    """The case list for one phase: the feature as written, or with its modules blanked."""
    with tempfile.TemporaryDirectory() as scratch:
        typed = any(Path(suite_dir).rglob('*.test.ts'))
        skip = shutil.ignore_patterns('__pycache__', 'node_modules')
        scratch = Path(scratch).resolve()
        if workspace:
            # Files the tests read from the folder above them, laid beside the source.
            shutil.copytree(workspace, scratch, ignore=skip, dirs_exist_ok=True)
        copy = scratch/('src' if typed else 'source')
        shutil.copytree(source_dir, copy, ignore=skip, dirs_exist_ok=bool(workspace))
        if flow and not typed and not (copy/'_flow.py').exists():   # never replace a product's
            shutil.copy(RUNTIME, copy/'_flow.py')
        if blank:
            if not modules:
                raise ValueError('no module to blank')
            for name in modules:
                path = (copy/name).resolve()
                if copy.resolve() not in path.parents:
                    raise ValueError('module outside the source: ' + name)
                if typed:
                    blank_typescript(path)
                    continue
                tree = Blank().visit(ast.parse(path.read_text()))
                path.write_text(ast.unparse(ast.fix_missing_locations(tree)) + '\n')
        if workspace and not typed:
            shutil.copytree(suite_dir, scratch/'tests', ignore=skip, dirs_exist_ok=True)
            suite_dir = scratch/'tests'
        return (typescript_cases if typed else cases)(suite_dir, copy, timeout, flow)


def verdict(normal, blank):
    """The same conditions Horus applies to a suite run."""
    first = {c['id']: c['result'] for c in normal}
    second = {c['id']: c['result'] for c in blank}
    if not first:
        return 'no test case ran'
    if 'failed' in first.values():
        return 'suite failed'
    if 'passed' not in first.values():
        return 'no test case passed'
    if first.keys() != second.keys():
        return 'blank run ran different cases'
    if 'failed' not in second.values():
        return 'suite still passes with its module blanked'
    return 'PASS'


if __name__ == '__main__':
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    suite, source, names = sys.argv[1], sys.argv[2], sys.argv[3:]
    normal, blank = run(suite, source, names), run(suite, source, names, blank=True)
    result = verdict(normal, blank)
    print(json.dumps(dict(cases=normal, blank_cases=blank, verdict=result)))
    sys.exit(0 if result == 'PASS' else 1)
