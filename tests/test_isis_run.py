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
        text = {'M1': VALIDATE.rstrip('\n') + '\n\n', 'M2': '    tasks.append(store.Task(validate_text(text)))'}
        return dict(parts={m: [self.cut_texts.get(m, text[m])] for m in req['station']['moves']})

    def reaper(self, req):
        raise AssertionError('reaper is not expected')

    def judge(self, req):
        self.calls.append('judge')
        return {req['gate']: 'PASS', 'residual': ''}

    def exam(self, req):
        self.calls.append('exam')
        return dict(verdict='PASS', findings=[])


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo, self.base = S.make_repo(self.temp.name)
        self.host = S.Host()
        self.workers = Workers()
        self.opened = []

    def ctx(self, **extra):
        return isis.Ctx(self.repo, self.base, getattr(self, 'request', REQUEST), self.host, self.workers,
                        coach=extra.pop('coach', lambda f: (_ for _ in ()).throw(AssertionError('Lovelace called'))),
                        **extra)

    def deliver(self, ctx):
        ctx.open_pr = lambda branch, body: self.opened.append((branch, body)) or 'pr-1'
        return isis.run(ctx)


class Rail(Base):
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
        self.assertEqual(len(self.host.state['mail']), 1)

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


BAD_ADD = '    return tasks'


class Broken(Workers):
    """Example D, cut down: ST1 lands, ST2 never goes green, so Lovelace is asked."""
    def __init__(self):
        super().__init__()
        self.cut_texts = {'M2': BAD_ADD}
        self.patched = 0

    def reaper(self, req):
        self.patched += 1
        return dict(node='cli.py::add', cause='red', patch='def add(tasks, text):\n    return tasks')


def choice(kind, operand=None, **extra):
    return dict(kind=kind, operand=operand, expected='green', check='station tests', program_id='p', **extra)


class Heal(Base):
    def setUp(self):
        super().setUp()
        self.workers = Broken()
        self.script = [choice('patch', 'cli.py::add'), choice('fresh-patch', 'cli.py::add'), choice('check-reader')]
        self.asked = []

    def coach(self, frame):
        self.asked.append(frame)
        return self.script[len(self.asked) - 1]

    def held(self, **extra):
        ctx = self.ctx(coach=self.coach, **extra)
        with self.assertRaises(isis.Held) as caught:
            self.deliver(ctx)
        return ctx, caught.exception.record

    def test_t12_d_holds_with_the_branch_at_the_last_good_station(self):
        ctx, record = self.held()
        self.assertEqual(record['cause'], 'heal-exhausted')
        self.assertEqual(len(self.asked), 3)                        # the fourth entry holds before she is asked
        self.assertEqual(record['counts']['red'], len(ctx.report['red']))
        self.assertEqual(S.git(ctx.scratch, 'log', '--format=%s', ctx.branch).split('\n'), ['Station ST1', 'base'])
        self.assertEqual(self.host.isis_latest('isis/label', ctx.patch)[0]['label'], 'isis/unjudged')
        self.assertEqual(S.git(self.repo, 'rev-parse', 'main'), self.base)
        self.assertEqual(S.git(self.repo, 'branch', '--list', 'isis/*'), '')
        mail = self.host.state['mail']
        self.assertEqual(len(mail), 1)
        self.assertEqual(mail[0]['kind'], 'isis')
        self.assertTrue(self.host.isis_history('isis.refuted', ctx.patch))
        self.assertEqual(self.opened, [])

    def test_t14_the_only_records_are_nodes_and_mail_holds_pointers(self):
        ctx, _ = self.held()
        kinds = {step.split('@')[0] for step in self.host.state['ast']}
        allowed = {'isis/pin', 'isis/knot', 'isis/counters', 'isis/rubric', 'isis/cases', 'isis/tests', 'isis/plan',
                   'isis/choice', 'isis/label', 'isis.refuted', 'isis/mail', 'report/base', 'report/run', 'isis/verdict'}
        self.assertTrue(all(k in allowed or k.startswith(('claim/', 'isis/matrix/')) for k in kinds), kinds)
        for entry in self.host.state['mail']:
            self.assertEqual(set(entry) - {'read'}, {'to', 'subject', 'ref', 'kind', 'name', 'also', 'action',
                                                      'missing', 'quoted', 'refused', 'reopen'})

    def test_t16_a_red_in_an_unnamed_base_test_is_listed_and_blocks_the_station(self):
        ctx, _ = self.held()
        self.assertTrue(any(i.startswith('test_tasks.') for i in ctx.report['red']))
        self.assertFalse(isis.report_ok(ctx.report, None, ctx.rubric, ctx.base_report))

    def test_t19_a_spent_move_is_refused_and_the_next_one_taken(self):
        self.script = [choice('patch', 'cli.py::add'), choice('patch', 'cli.py::add'), choice('patch', 'cli.py::add'),
                       choice('fresh-patch', 'cli.py::add')]
        ctx, record = self.held()
        self.assertEqual(counters_of(ctx)['tries'].get('refused:I12'), 1)
        history = self.host.isis_history('isis/choice', ctx.patch)
        self.assertGreaterEqual(len(history), 3)
        first = self.host.isis_latest('isis/choice', ctx.patch)
        self.assertTrue(any(e['effect'] for rows in counters_of(ctx)['spent'].values() for e in rows))

    def test_t21_bounds_extra_field_kind_operand_and_stop(self):
        for bad in (choice('patch', 'cli.py::add', limit=9), choice('merge', None),
                    choice('patch', 'render.py::line'), choice('patch', 'tests/test_c1_text.py::AddRejects')):
            self.script = [bad, choice('stop')]
            self.asked = []
            self.host, self.workers, self.opened = S.Host(), Broken(), []
            ctx, record = self.held()
            self.assertEqual(record['cause'], 'heal-exhausted')
            self.assertEqual(counters_of(ctx)['tries'].get('refused:I12'), 1, bad)
        self.assertEqual((isis.TRIES_PER_CAUSE, isis.HEAL_CYCLES_PER_RUN, isis.UPDOWN_ROUNDS), (3, 3, 4))

    def test_t9_an_ariadne_hold_makes_the_run_hold(self):
        self.host.state['rulings'] = {'L': dict(hold=dict(reason='x', lifts='owner'), repair_allowed=False,
                                                next_action='owner decides', recipient='owner')}
        ctx, record = self.held()
        self.assertEqual(record['cause'], 'ariadne-hold')
        self.assertEqual(self.asked, [])


def counters_of(ctx):
    return ctx.host.isis_latest('isis/counters', ctx.patch)[0]


class Limits(Base):
    def test_born_verdicts_gate_the_new_tests(self):
        ctx = self.ctx(born=lambda work, files, tomb: {'test_c1_text.AddRejects.test_c1_empty_text_is_rejected': 'passes_wrong'})
        with self.assertRaises(isis.Held) as caught:
            self.deliver(ctx)
        self.assertEqual(caught.exception.record['cause'], 'bad-test')
        ok = self.ctx(born=lambda work, files, tomb: {t: 'BORN_RED' for t in ['x']})
        self.assertEqual(self.deliver(ok)['counts']['red'], 0)

    def test_t8_a_worker_that_fails_four_times_holds_on_the_fourth(self):
        calls = []

        def pick(req):
            calls.append(1)
            raise isis.Refused('bad shape')
        self.workers.pick = pick
        ctx = self.ctx()
        with self.assertRaises(isis.Held) as caught:
            isis.run(ctx)
        self.assertEqual(caught.exception.record['cause'], 'unknown-target')
        self.assertEqual(len(calls), 4)
        self.assertEqual(counters_of(ctx)['tries']['pick'], 4)

    def test_t10_a_judge_that_edits_the_workspace_is_void(self):
        import os
        edits = []
        real = self.workers.judge

        def judge(req):
            target = Path(req['workspace']) / 'README.md'
            os.chmod(target, 0o644)
            target.write_text('edited %d\n' % len(edits))
            edits.append(1)
            return real(req)
        self.workers.judge = judge
        ctx = self.ctx()
        with self.assertRaises(isis.Held) as caught:
            self.deliver(ctx)
        self.assertEqual(caught.exception.record['cause'], 'judge-fail')
        self.assertEqual(counters_of(ctx)['tries']['judge-void'], 4)
        self.assertEqual(self.opened, [])

    def test_t17_rubric_gaps(self):
        ctx = self.ctx()
        isis.I1(ctx)
        base = dict(rows={'t1': 'green', 't2': 'red'})
        knot = {'seams': [dict(id='S1', symbol='cli.add', claim='G1'), dict(id='S2', symbol='cli.x', claim='G2')]}
        rubric = dict(change=[dict(id='C1', text='reject empty text', seams=['S1'])],
                      keep=[dict(id='K1', tests=['t2'], seams=[])], forbid=[dict(id='F1', name='gone')])
        reasons = [g['reason'] for g in isis.rubric_gaps(rubric, knot, base, 'Reject empty text. Log every rejection')]
        self.assertIn('seam in no row', reasons)
        self.assertTrue(any(r.startswith('clause uncovered') for r in reasons))
        self.assertIn('keep-red', reasons)
        self.assertTrue(any(r.startswith('forbid name') for r in reasons))
        self.assertEqual(isis.rubric_gaps(dict(change=[dict(id='C1', text='reject empty text', seams=['S1', 'S2'])],
                                                keep=[], forbid=[]), knot, base, 'Reject empty text'), [])


EXPORT_PY = (
    'def to_csv(tasks):\n'
    '    return "\\n".join(["text,done"] + [f"{t.text},{t.done}" for t in tasks])\n')
TEST_B = '''import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import cli
import store


class Export(unittest.TestCase):
    def test_c1_export_is_registered(self):
        self.assertIn("export", cli.COMMANDS)

    def test_c1_export_makes_csv(self):
        out = cli.COMMANDS["export"]([store.Task("a", True), store.Task("b")])
        self.assertEqual(out, "text,done\\na,True\\nb,False")

    def test_c1_help_names_export(self):
        self.assertIn("export", cli.HELP)
'''


class ExportWorkers(Workers):
    """Example B: a new file and two one-line interpolations."""
    def pick(self, req):
        return dict(moves=[dict(kind='interpolate', targets=['cli.COMMANDS', 'cli.HELP'])])

    def rubric(self, req):
        seams = req['seams']
        mine = [s['id'] for s in seams if s['kind'] == 'def' and s['symbol'] in ('cli.COMMANDS', 'cli.HELP')]
        rest = [s['id'] for s in seams if s['id'] not in mine]
        return dict(rubric=dict(change=[dict(id='C1', text='add an export command that writes csv and name it in help',
                                             seams=mine)],
                                keep=[dict(id='K1', text='other behavior is unchanged', tests=req['base_green'], seams=rest)],
                                forbid=[]), readings=[])

    def tests(self, req):
        return dict(files={'tests/test_c1_export.py': TEST_B})

    def plan(self, req):
        seams = {s['id']: s for s in req['knot']['seams'] if s['kind'] == 'def'}
        table = next(i for i, s in seams.items() if s['symbol'] == 'cli.COMMANDS')
        helps = next(i for i, s in seams.items() if s['symbol'] == 'cli.HELP')
        return dict(moves=[
            dict(id='M1', kind='add', targets=['export.to_csv'], seams=[], zone=dict(file='export.py', start=1, end=0)),
            dict(id='M2', kind='interpolate', targets=['cli.COMMANDS'], seams=[table],
                 zone=dict(file='cli.py', start=seams[table]['span'][0], end=seams[table]['span'][0])),
            dict(id='M3', kind='interpolate', targets=['cli.HELP'], seams=[helps],
                 zone=dict(file='cli.py', start=seams[helps]['span'][0], end=seams[helps]['span'][0]))])

    def cut(self, req):
        text = {'M1': EXPORT_PY,
                'M2': 'import export\nCOMMANDS = {"add": add, "list": list_tasks, "done": done, "archive": archive, '
                      '"export": export.to_csv}',
                'M3': 'HELP = "commands: add, list, done, archive, export"'}
        return dict(parts={m: [text[m]] for m in req['station']['moves']})


class Example(Base):
    def test_t12_b_delivers_three_stations_with_a_new_file(self):
        self.workers = ExportWorkers()
        self.request = 'Add an export command that writes csv and name it in help'
        ctx = self.ctx()
        result = self.deliver(ctx)
        self.assertEqual(result['counts']['red'], 0)
        remote = Path(self.temp.name) / 'remote.git'
        self.assertEqual(S.git(remote, 'log', '--format=%s', ctx.branch).split('\n'),
                         ['Station ST3', 'Station ST2', 'Station ST1', 'base'])
        self.assertIn('def to_csv', S.git(remote, 'show', ctx.branch + ':export.py'))
        self.assertEqual(self.host.isis_history('isis/choice', ctx.patch), [])

    def planted(self, times):
        state = dict(left=times)

        def runner_for(ctx):
            def runner(root):
                rows = isis.run_tests(root)
                if ctx.step == 'I11' and state['left'] > 0:
                    state['left'] -= 1
                    rows = dict(rows, **{'test_tasks.Tasks.test_add_appends': 'red'})
                return rows
            return runner
        return runner_for

    def test_t4_a_red_in_a_green_predicted_station_fuses_once(self):
        runner_for = self.planted(1)
        ctx = self.ctx()
        ctx.runner = runner_for(ctx)
        result = self.deliver(ctx)
        self.assertEqual(result['counts']['red'], 0)
        remote = Path(self.temp.name) / 'remote.git'
        self.assertEqual(S.git(remote, 'log', '--format=%s', ctx.branch).split('\n'), ['Station ST1', 'base'])

    def test_t4_a_second_red_goes_to_the_heal_path(self):
        runner_for = self.planted(2)
        asked = []
        ctx = self.ctx(coach=lambda f: asked.append(f) or choice('stop'))
        ctx.runner = runner_for(ctx)
        with self.assertRaises(isis.Held) as caught:
            self.deliver(ctx)
        self.assertEqual(len(asked), 1)
        self.assertEqual(caught.exception.record['cause'], 'heal-exhausted')


class RailTable(unittest.TestCase):
    def test_t7_the_rail_table_is_closed(self):
        ids = [s['id'] for s in isis.STEPS]
        self.assertEqual(sorted(ids, key=lambda i: int(i[1:])), [f'I{n}' for n in range(1, 15) if n != 0])
        produced = {o for s in isis.STEPS for o in s['output']}
        consumed = {i for s in isis.STEPS for i in s['input']}
        for s in isis.STEPS:
            self.assertEqual(set(s), {'id', 'name', 'caller', 'input', 'output', 'recipient', 'passes', 'fail'})
            for item in s['input']:
                self.assertTrue(item in produced or item in isis.EXTERNAL, (s['id'], item))
            for item in s['output']:
                self.assertTrue(item in consumed or item == 'Andy', (s['id'], item))
            for r in s['recipient']:
                self.assertTrue(r in ids or r == 'Andy', (s['id'], r))
            import re
            causes = re.findall(r'(?:HOLD|->) ([a-z-]+)', s['fail'])
            steps = re.findall(r'\bI\d+\b', s['fail'])
            self.assertTrue(steps or causes, s['id'])
            for c in causes:
                self.assertIn(c, isis.HOLD_CAUSES)
        self.assertEqual(set(isis.REFUSED_HOLD), set(ids))
        self.assertEqual(set(isis.HOLD_CHOICES), set(isis.HOLD_CAUSES))


if __name__ == '__main__':
    unittest.main()
