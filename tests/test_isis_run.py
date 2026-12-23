"""The rail end to end on the tasks fixture, with stub workers. No model is called."""
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'skills/legis/scripts'))
import isis_stubs as S                                                # noqa: E402
import isis                                                           # noqa: E402
import knot as K                                                      # noqa: E402

REQUEST = "Reject a task whose text is empty or longer than 80 characters when it is added"
VALIDATE = '''def validate_text(text):
    if not text or len(text) > 80:
        raise ValueError("text must be 1 to 80 characters")
    return text


'''
TEST_A = '''import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import cli


class AddRejects(unittest.TestCase):
    def test_c1_empty_text_is_rejected(self):
        with self.assertRaises(ValueError):
            cli.add([], "")

    def test_c1_long_text_is_rejected(self):
        with self.assertRaises(ValueError):
            cli.add([], "x" * 81)
'''


class Workers:
    """Scripted replies for example A; each can be replaced per test."""
    def __init__(self):
        self.calls = []
        self.cut_texts = {}

    def pick(self, req):
        self.calls.append('pick')
        return dict(moves=[dict(kind='interpolate', targets=['cli.add'])])

    def claim(self, req):
        self.calls.append('claim')
        return dict(claims=[dict(id='x', text=f"{req['seam_group'][0].get('symbol') or 'part'} keeps its text",
                                 counterexample=None)])

    def rubric(self, req):
        self.calls.append('rubric')
        seams = req['seams']
        mine = [s['id'] for s in seams if s['kind'] == 'def' and s['symbol'] == 'cli.add']
        rest = [s['id'] for s in seams if s['id'] not in mine]
        return dict(rubric=dict(change=[dict(id='C1', text='text must be 1 to 80 characters; reject empty or longer text',
                                             seams=mine)],
                                keep=[dict(id='K1', text='other behavior is unchanged', tests=req['base_green'], seams=rest)],
                                forbid=[]), readings=[])

    def cases(self, req):
        self.calls.append('cases')
        return dict(cases=[dict(row='C1', inputs=[''], expected='ValueError')])

    def tests(self, req):
        self.calls.append('tests')
        return dict(files={'tests/test_c1_text.py': TEST_A})

    def plan(self, req):
        self.calls.append('plan')
        seams = {s['id']: s for s in req['knot']['seams']}
        add_def = next(i for i, s in seams.items() if s['kind'] == 'def' and s['symbol'] == 'cli.add')
        line = seams[add_def]['span'][0]
        return dict(moves=[
            dict(id='M1', kind='add', targets=['cli.validate_text'], seams=[],
                 zone=dict(file='cli.py', start=line, end=line - 1)),
            dict(id='M2', kind='interpolate', targets=['cli.add'], seams=[add_def],
                 zone=dict(file='cli.py', start=line + 1, end=line + 1))])

    def cut(self, req):
        self.calls.append('cut')
        move = req['station']['moves'][0]
        text = {'M1': VALIDATE.rstrip('\n') + '\n\n', 'M2': '    tasks.append(store.Task(validate_text(text)))'}
        return dict(parts={move: [self.cut_texts.get(move, text[move])]})

    def reaper(self, req):
        raise AssertionError('reaper is not expected')

    def judge(self, req):
        self.calls.append('judge')
        return {req['gate']: 'PASS', 'residual': ''}

    def exam(self, req):
        self.calls.append('exam')
        return dict(verdict='PASS', findings=[])


class Rail(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo, self.base = S.make_repo(self.temp.name)
        self.host = S.Host()
        self.workers = Workers()
        self.opened = []

    def ctx(self, **extra):
        return isis.Ctx(self.repo, self.base, REQUEST, self.host, self.workers,
                        coach=extra.pop('coach', lambda f: (_ for _ in ()).throw(AssertionError('Lovelace called'))),
                        **extra)

    def deliver(self, ctx):
        ctx.open_pr = lambda branch, body: self.opened.append((branch, body)) or 'pr-1'
        return isis.run(ctx)

    def test_t1_pin_of_a_clean_tree_and_a_dirty_tree_holds(self):
        ctx = self.ctx()
        pin = isis.I1(ctx)
        self.assertEqual(pin['parent'], self.base)
        self.assertEqual(len(pin['patch']), 12)
        self.assertEqual(pin['branch'], 'isis/' + pin['patch'])
        self.assertIn('cli.py', pin['files'])
        (self.repo / 'cli.py').write_text('dirty\n')
        dirty = self.ctx()
        with self.assertRaises(isis.Held) as held:
            isis.run(dirty)
        self.assertEqual(held.exception.record['cause'], 'dirty-or-missing-base')
        self.assertEqual(len(self.host.mail_get()), 1)

    def test_t12_a_delivers_without_calling_lovelace(self):
        ctx = self.ctx()
        result = self.deliver(ctx)
        self.assertEqual(result['pr'], 'pr-1')
        self.assertEqual(result['counts']['red'], 0)
        self.assertEqual(self.host.isis_history('isis/choice', ctx.patch), [])             # T20
        self.assertEqual(S.git(self.repo, 'rev-parse', 'main'), self.base)
        remote = Path(self.temp.name) / 'remote.git'
        self.assertEqual(len(S.git(remote, 'log', '--format=%H', ctx.branch).split()), 3)  # base, ST1, ST2
        self.assertIn('red 0', self.opened[0][1])
        self.assertTrue(all(s['status'] in (K.TIED, K.TOMBSTONED) for s in ctx.knot['seams']))


if __name__ == '__main__':
    unittest.main()
