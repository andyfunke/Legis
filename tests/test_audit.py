"""Ariadne's audit: planted states and classes, what is refused, and when she is not called."""
import json
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]/'skills/legis/scripts'
sys.path.insert(0, str(SCRIPTS))
import audit

LANE = 'Build/card:a'
SLICE = '''### Shared types

| Type | Definition |
|---|---|
| Note | `{text: string}` |

### Typed ports

| Port | Producer | Consumer | Operations |
|---|---|---|---|
| AP | a | b | `ping(): int; send(note: Note): void` |
'''


def session(active=False, held=None, complete=False, failures=(), accepted=None, gaps=None):
    state = dict(identity=dict(execution='e1'), complete=complete, active={}, deferred={},
                 accepted=accepted or {}, gate_failures=list(failures), history=[], ledger=[])
    if active:
        state['active']['t1'] = dict(lane=LANE, address=LANE + '/03', operator='megistus.code',
                                     phase='execute', attempt=1)
    if held:
        state['deferred'][LANE] = dict(address=LANE + '/03', **held)
    if gaps:
        state['spec_gaps'] = gaps
    return state


def row(status, test='T.test_x', feature='a', key='a/T.test_x@111', error=None):
    return dict(feature=feature, test=test, status=status, key=key, error=error, spec_keys=[])


def report(*rows, heals=(), canaries=()):
    return dict(rows=list(rows), green=all(r['status'] == 'green' for r in rows),
                heals=list(heals), canaries=list(canaries))


def stuck(r):
    return dict(feature=r['feature'], test=r['test'], status='set_aside')


def run(ask=None, **o):
    base = dict(state={}, report=None, previous=None, manifest=None, subject=None, beats={},
                now=1000.0, budget=30, returned=[], unconsumed=[], env=None, doctrine=None,
                spec=None, asked=None, reply=None, canaries=None, changed=None, modules=None)
    base.update(o)
    return audit.audit(base, ask)


class Flow(unittest.TestCase):
    def test_the_path_of_a_red_test_is_a_witness_and_never_a_verdict(self):
        seen = dict(path='checkout:enter, total:enter', last=dict(function='total', line=7))
        plain = run(asked='why', report=report(row('red'), row('green', feature='b')))
        traced = run(asked='why', report=report(dict(row('red'), flow=seen),
                                                row('green', feature='b')))
        found = [w for w in traced['witnesses'] if (w['kind'], w['name']) == ('canary', 'flow')]
        self.assertEqual([w['fact'] for w in found], [seen])
        self.assertEqual(traced['Canary Status']['value'], plain['Canary Status']['value'])


class Calls:
    def __init__(self, **reply):
        self.reply, self.packets = reply, []

    def __call__(self, packet):
        self.packets.append(packet)
        return self.reply


def field(record, name):
    return record[name]['value']


def red_after_heal(error='AssertionError: 1 != 2', **more):
    r = row('red', error=error)
    good = row('green', test='T.test_y')
    return dict(report=report(r, good, heals=[stuck(r)]), **more)


class NotCalled(unittest.TestCase):
    def test_a_green_finished_run_makes_no_record_and_no_call(self):
        calls = Calls()
        self.assertIsNone(run(calls, state=session(complete=True), report=report(row('green'))))
        self.assertEqual(calls.packets, [])

    def test_an_ordinary_red_goes_to_spot_heal_not_to_her(self):
        self.assertIsNone(run(Calls(), report=report(row('red'))))

    def test_a_live_run_makes_no_record(self):
        self.assertIsNone(run(Calls(), state=session(active=True), beats={'t1': 990.0}))


class States(unittest.TestCase):
    def state(self, **o):
        return run(asked='what happened', **o)

    def test_running_needs_a_progress_mark_and_means_wait(self):
        record = self.state(state=session(active=True), beats={'t1': 990.0})
        self.assertEqual((field(record, 'State'), record['next_action'], record['repair_allowed']),
                         ('Running', 'wait', False))

    def test_a_dead_worker_that_looks_running_is_dropped(self):
        record = self.state(state=session(active=True), beats={'t1': 100.0})
        self.assertEqual(field(record, 'State'), 'Dropped')

    def test_an_open_ticket_with_no_progress_mark_stays_open(self):
        record = self.state(state=session(active=True))
        self.assertEqual(field(record, 'State'), 'Open')
        self.assertIn('State', record['open'])
        self.assertFalse(record['repair_allowed'])

    def test_held_with_nothing_to_release_it_is_deadlocked(self):
        record = self.state(state=session(held=dict(reason='x', reconcile=False)))
        self.assertEqual(field(record, 'State'), 'Deadlocked')

    def test_held_with_an_unknown_effect_is_timed_out_unreconciled(self):
        record = self.state(state=session(held=dict(reason='stalled: no tokens', reconcile=True)))
        self.assertEqual(field(record, 'State'), 'Timed-Out-Unreconciled')

    def test_a_reply_never_consumed_is_silent_complete(self):
        record = self.state(state=session(active=True), returned=['t1'])
        self.assertEqual(field(record, 'State'), 'Silent-Complete')


class Classes(unittest.TestCase):
    PASSED = report(row('green'))

    def test_direct_regression(self):
        record = run(previous=self.PASSED, changed=['a.py'], modules=['a.py'], **red_after_heal())
        self.assertEqual((field(record, 'Class'), record['Class']['by']),
                         ('Regression (Direct)', 'code'))

    def test_collateral_regression(self):
        record = run(previous=self.PASSED, changed=['b.py'], modules=['a.py'], **red_after_heal())
        self.assertEqual(field(record, 'Class'), 'Regression (Collateral)')

    def test_substrate_drift(self):
        record = run(previous=self.PASSED, changed=[], env=[{'python': '3.12'}, {'python': '3.13'}],
                     **red_after_heal())
        self.assertEqual(field(record, 'Class'), 'Substrate Drift')

    def test_never_built(self):
        record = run(asked='why', report=report(row('not_run', error='no module written: a.py'),
                                                row('green', feature='b')))
        self.assertEqual((field(record, 'Class'), field(record, 'Canary Status')),
                         ('Never-Built', 'Missing'))

    def test_a_canary_that_cannot_tell_pass_from_fail_is_an_evidence_defect(self):
        record = run(state=session(held=dict(reason='x', reconcile=False)),
                     report=report(row('hollow'), row('green', feature='b')), asked='why')
        self.assertEqual((field(record, 'Canary Status'), field(record, 'Class'),
                          record['next_action']),
                         ('Non-Discriminating', 'Evidence Defect', 'fix test'))

    def test_an_explicit_canary_without_separating_controls_is_downgraded(self):
        canary = dict(scope='a/T.test_x', revision='a/T.test_x@111', result='pass',
                      controls=dict(valid='pass', invalid='pass'))
        record = run(canaries=[canary], **red_after_heal())
        self.assertEqual(field(record, 'Canary Status'), 'Non-Discriminating')
        stale = run(canaries=[dict(canary, revision='old')], **red_after_heal())
        self.assertEqual(field(stale, 'Canary Status'), 'Stale')
        blocked = run(canaries=[dict(canary, result='blocked')], **red_after_heal())
        self.assertEqual(field(blocked, 'Canary Status'), 'Blocked')

    def test_an_edited_frozen_test_is_an_evidence_defect(self):
        changed = dict(kind='changed', feature='a', test='tests/test_a.py', was='1', now='2',
                       by='judge', cleared=False)
        record = run(report=report(row('green'), canaries=[changed]))
        self.assertEqual(field(record, 'Class'), 'Evidence Defect')

    def test_spec_hole_recorded_by_a_gate(self):
        failures = [dict(address=LANE + '/03', gates=['G2'], edited=False)]
        state = session(held=dict(reason='x', reconcile=False), failures=failures,
                        accepted={'Build/card:b/03': {}},
                        gaps=[dict(address=LANE + '/03', judgment='G2', note='two readings')])
        record = run(state=state)
        self.assertEqual(field(record, 'Class'), 'Spec Hole (Undetermined)')

    def test_spec_hole_from_a_worker_needs_the_specification_words(self):
        with tempfile.TemporaryDirectory() as temp:
            spec = Path(temp)/'slice.md'
            spec.write_text('R7 The index lists messages newest first.')
            answer = dict(value='Spec Hole (Undisclosed)', rival='Never-Built', witnesses=['W1'])
            good = run(Calls(**{'class': dict(answer, spec_quote='lists messages newest first')}),
                       spec=[str(spec)], state=session(held=dict(reason='x', reconcile=False)),
                      **red_after_heal())
            bad = run(Calls(**{'class': dict(answer, spec_quote='sorted by sender name')}),
                      spec=[str(spec)], **red_after_heal())
        self.assertEqual(field(good, 'Class'), 'Spec Hole (Undisclosed)')
        self.assertEqual(good['next_action'], 'revise spec')
        self.assertEqual(field(bad, 'Class'), 'Open')

    def test_regression_is_refused_without_a_prior_pass(self):
        calls = Calls(**{'class': dict(value='Regression (Direct)', witnesses=['W1'])})
        record = run(calls, **red_after_heal())
        self.assertEqual(field(record, 'Class'), 'Open')
        self.assertIn('no prior verified pass', record['refused'][0]['why'])
        self.assertNotIn('Regression (Direct)', calls.packets[0]['questions']['class']['one_of'])
        self.assertEqual(record['next_action'], 'fetch witness')
        self.assertEqual(record['model_calls'], 1)

    def test_a_claim_with_no_real_witness_stays_open(self):
        answer = dict(value='Never-Built', witnesses=['W99'])
        record = run(Calls(**{'class': answer}), **red_after_heal())
        self.assertEqual(field(record, 'Class'), 'Open')


class Admissions(unittest.TestCase):
    ACCEPTED = {LANE + '/06': dict(G1='PASS', actor='worker:9', notes='Edits made in test_a.py'),
                'Build/card:b/01': {}}

    def test_an_admitting_gate_is_flagged_only_on_its_own_words(self):
        state = session(held=dict(reason='x', reconcile=False), accepted=self.ACCEPTED)
        manifest = dict(crossings=[dict(id='ab', **{'from': 'a', 'to': 'b'})])
        calls = Calls(admitted_defects=[
            dict(witness='W4', quote='Edits made in test_a.py', defect='edited what it judged'),
            dict(witness='W4', quote='removed every assertion', defect='invented')])
        record = run(calls, state=state, manifest=manifest)
        number = next(w['id'] for w in record['witnesses'] if w['name'].startswith('admitting'))
        calls.reply['admitted_defects'][0]['witness'] = number
        calls.reply['admitted_defects'][1]['witness'] = number
        record = run(calls, state=state, manifest=manifest)
        self.assertEqual([v['gate'] for v in record['Approval Point']['value']], [LANE + '/06'])
        self.assertEqual(record['dependent_claims_to_reopen'], [LANE + '/06', 'Build/card:b/01'])
        self.assertTrue(any('quote is not in' in r['why'] for r in record['refused']))


class CentralReport(unittest.TestCase):
    def test_a_check_that_never_ran_must_be_quoted_from_its_own_judge(self):
        rows = [dict(id='W1', name='judge notes a/09', fact='No runner here, so nothing was run.'),
                dict(id='W2', name='judge notes b/09', fact='No runner here, so nothing was run.')]
        claim = dict(witness='W1', quote='so nothing was run', run_needed='the suite')
        self.assertEqual(audit.unrun_check(claim, rows, 'a/09')['run_needed'], 'the suite')
        for bad in (None, dict(claim, witness='W2'), dict(claim, quote='it passed cleanly')):
            self.assertIsNone(audit.unrun_check(bad, rows, 'a/09'))

    def test_never_built_is_a_spec_hole_when_the_contract_cannot_carry_the_duty(self):
        with tempfile.TemporaryDirectory() as temp:
            spec = Path(temp)/'slice.md'
            spec.write_text('R7 An old pass is renewed before it is sent.')
            answer = dict(value='Never-Built', rival='Regression', witnesses=['W1'],
                          contract_can_carry_it=False, spec_quote='renewed before it is sent')
            record = run(Calls(**{'class': answer}), spec=[str(spec)],
                         state=session(held=dict(reason='x', reconcile=False)), **red_after_heal())
        self.assertEqual(field(record, 'Class'), 'Spec Hole (Undisclosed)')

    def test_a_never_built_that_code_confirms_opens_the_repair(self):
        with tempfile.TemporaryDirectory() as temp:
            test, product = Path(temp)/'test_a.py', Path(temp)/'a.py'
            test.write_text('import a\nassert a.ping() == 1\n')
            product.write_text('X = 1\n')
            nodes = dict(
                s=dict(step='e1/Spec#0', op='spec'),
                d={'step': 'e1/Testgen/card:a/03#1', 'scope': 'card:a', 'op': 'megistus.plan',
                   'paths': dict(k=str(test))},
                n={'step': f'e1/{LANE}/09#1', 'scope': 'card:a', 'op': 'megistus.code',
                   'paths': dict(m=str(product)), 'from': [dict(node='s')]})
            state = session(held=dict(reason='x', reconcile=False),
                            accepted={'Build/card:b/09': {}},             # the clean control
                            failures=[dict(address=LANE + '/09', gates=['G1'], edited=False)])
            state['deferred'][LANE]['address'] = LANE + '/09'
            answer = dict(value='Never-Built', rival='Regression', witnesses=['W1'])
            with mock.patch.object(audit, 'keyed_slice', return_value=(SLICE, None)):
                record = run(Calls(**{'class': answer}), state=state, nodes=nodes)
        self.assertEqual((record['Class'].get('advisory'), record['repair_allowed']), (None, True))

    def test_a_never_built_that_code_cannot_see_stays_locked(self):
        answer = dict(value='Never-Built', rival='Regression', witnesses=['W1'])
        record = run(Calls(**{'class': answer}),
                     state=session(held=dict(reason='x', reconcile=False)), **red_after_heal())
        self.assertEqual((field(record, 'Class'), record['repair_allowed'], record['recipient'],
                          record['next_action']),
                         ('Never-Built', False, 'owner', 'owner decides'))

    def test_without_a_slice_spec_hole_is_not_offered(self):
        calls = Calls()
        record = run(calls, state=session(held=dict(reason='x')))
        self.assertFalse([c for c in calls.packets[0]['questions']['class']['one_of']
                          if c.startswith('Spec Hole')])
        self.assertIn('not offered', calls.packets[0]['spec_slice'])
        self.assertEqual(record['spec_slice'], 'no session with a specification was given')

    def test_a_failed_gate_that_edited_is_flagged_by_code_from_hashes(self):
        state = session(held=dict(reason='x'), accepted={'Build/card:b/06': {}},
                        failures=[dict(address=LANE + '/06', gates=['G2'], edited=False)])
        state['gate_hashes'] = {LANE + '/06': [dict(before='1', after='2')]}
        record = run(state=state)
        self.assertEqual(record['gate_edits'],
                         [dict(gate=LANE + '/06', status='verified by hash')])
        self.assertEqual(field(record, 'Class'), 'Evidence Defect')
        self.assertEqual(record['model_calls'], 0)
        self.assertEqual(record['recipient'], 'test author, not the code author')
        self.assertNotIn('Approval Point', record['open'])

    def test_an_edit_claim_without_hashes_is_reported_not_verified(self):
        state = session(held=dict(reason='x'), accepted={'Build/card:b/06': {}},
                        failures=[dict(address=LANE + '/06', gates=['G2'], edited=False)])
        calls = Calls(admitted_defects=[dict(witness='W6', quote='changed the test file',
                                             defect='edit', edited=True)])
        record = run(calls, state=state,
                     gate_notes={LANE + '/06': 'I changed the test file.'})
        named = {w['id']: w['name'] for w in record['witnesses']}
        self.assertEqual(named['W6'], 'failed gate ' + LANE + '/06', named)
        self.assertEqual(record['gate_edits'][0]['status'], 'reported, not verified')

    def test_open_names_the_missing_witness_then_goes_to_the_owner(self):
        state = session(held=dict(reason='x'), accepted={'Build/card:b/06': {}},
                        failures=[dict(address=LANE + '/06', gates=['G2'], edited=False)])
        first = run(state=state)
        self.assertEqual((first['next_action'], first['recipient']),
                         ('fetch witness', 'host operator'))
        self.assertEqual(first['missing'][0]['field'], 'Class')
        second = run(state=state, asked_before=True)
        self.assertEqual((second['next_action'], second['recipient']), ('owner decides', 'owner'))
        self.assertFalse(second['repair_allowed'])

    def node(self, address, parents=(), op='megistus.code', read=(), wrote=()):
        return dict(sg='node', op=op, step='e1/' + address + '#1', **{'in': list(read)},
                    out=list(wrote), **{'from': [dict(step=p, node=p) for p in parents]})

    def stall(self):
        return session(held=dict(reason='x'), accepted={'Build/card:b/06': {}},
                       failures=[dict(address=LANE + '/06', gates=['G2'], edited=False)])

    def test_the_walk_runs_from_the_stopped_step_to_the_specification(self):
        nodes = {'s': self.node('spec', op='spec'), 'c': self.node(LANE + '/03', ['s']),
                 'g': self.node(LANE + '/06', ['c'], read=['f:1@a'], wrote=['f:1@b'])}
        record = run(state=self.stall(), nodes=nodes)
        self.assertTrue(record['walk']['complete'], record['walk'])
        self.assertEqual(record['gate_edits'],
                         [dict(gate=LANE + '/06', status='verified by hash')])
        self.assertEqual(field(record, 'Class'), 'Evidence Defect')
        self.assertFalse(record['repair_allowed'])

    def test_a_missing_node_is_named_and_not_guessed_over(self):
        nodes = {'g': self.node(LANE + '/06', ['gone'])}
        record = run(state=self.stall(), nodes=nodes)
        self.assertFalse(record['walk']['complete'])
        self.assertIn('gone', record['walk']['gaps'][0])
        self.assertEqual(field(record, 'First Divergence'), 'Open')

    def test_a_run_with_no_nodes_is_marked_reported(self):
        record = run(state=self.stall())
        self.assertFalse(record['walk']['complete'])
        self.assertEqual(record['First Divergence']['basis'], 'reported')

    def test_a_live_worker_does_not_hide_a_dead_one(self):
        state = session(active=True)
        state['active']['t2'] = dict(state['active']['t1'])
        record = run(state=state, beats=dict(t1=999.0, t2=1.0))
        self.assertEqual(field(record, 'State'), 'Dropped')

    def test_only_a_shared_mechanical_cause_is_one_group(self):
        state = session(held=dict(reason='no frozen tests for a'))
        state['deferred']['Build/card:b'] = dict(address='Build/card:b/03',
                                                 reason='no frozen tests for b')
        self.assertEqual(list(audit.stalls(state).values()), [[LANE, 'Build/card:b']])
        for lane in state['deferred']:
            state['deferred'][lane]['reason'] = 'unqualified crossing: G2'
        self.assertEqual(len(audit.stalls(state)), 2)

    def test_a_silent_worker_is_marked_by_its_own_limit_and_costs_no_call(self):
        state = session(held=dict(reason='interrupted', reconcile=True))
        state['deferred'][LANE]['active'] = dict(t9=dict(silent=900.0, limit=600))
        calls = Calls()
        record = run(calls, state=state)
        self.assertEqual(field(record, 'State'), 'Dropped')
        self.assertIn('600', record['State']['why'])
        self.assertEqual((calls.packets, record['recipient'], record['open']),
                         ([], 'host operator', ['First Divergence'] if record['First Divergence']
                          ['value'] == 'Open' else []))
        self.assertFalse(record['repair_allowed'])

    def test_a_control_ruled_defective_is_refused(self):
        state = session(held=dict(reason='x'), failures=[dict(address=LANE + '/06', gates=['G2'])],
                        accepted={'Build/card:b/06': dict(G1='PASS', actor='j',
                                                          notes='I edited the test.')})
        calls = Calls(admitted_defects=[dict(witness='W5', quote='I edited the test.',
                                             defect='edit', edited=True)])
        record = run(calls, state=state)
        self.assertEqual(field(record, 'First Divergence'), 'Open', record['refused'])

    def test_only_a_code_class_unlocks_code_repair(self):
        held = dict(lifts='a newer ruling')
        rulings = {LANE: dict(repair_allowed=False, open=[], hold=held), 'Build/edge:c:d': dict(hold=held,
            repair_allowed=False, open=['Class'])}
        for card in ('a', 'c', 'd'):
            self.assertIn('no repair', audit.barred(rulings, card))
        self.assertIsNone(audit.barred(rulings, 'b'))
        self.assertIn('no repair', audit.barred({'Build/ROOT': dict(repair_allowed=False, hold=held)}, 'b'))
        record = run(state=session(held=dict(reason='x')), report=report(row('hollow')))
        self.assertEqual(field(record, 'Class'), 'Evidence Defect')
        self.assertFalse(record['repair_allowed'])

    def test_a_finished_run_ruling_holds_nothing(self):
        record = run(state=session(complete=True), asked='what happened')
        self.assertIsNone(record['hold'])
        self.assertIsNone(audit.barred({'': record}, 'anything'))

    def test_every_hold_names_what_lifts_it(self):
        record = run(state=session(held=dict(reason='x')))
        self.assertIn('newer ruling', record['hold']['lifts'])
        self.assertIn('no repair', audit.barred({LANE: record}, 'a'))

    def test_with_every_control_defective_she_asks_for_one_by_name(self):
        state = session(held=dict(reason='x'), failures=[dict(address=LANE + '/06', gates=['G2']),
                        dict(address='Build/card:b/06', gates=['G2'])])
        first = run(state=state)
        self.assertEqual(first['First Divergence']['why'],
                         'no clean control: every candidate is defective')
        self.assertEqual(first['defective_controls'], ['Build/card:b/06'])
        asked = [m for m in first['missing'] if m['field'] == 'First Divergence'][0]
        self.assertIn('fresh gate', asked['witness'])
        self.assertEqual(asked['fetched_by'], 'horus')
        self.assertEqual(run(state=state, asked_before=True)['recipient'], 'owner')

    def test_receipts_heartbeats_and_revision_changes_are_witnesses(self):
        state = session(active=True)
        state['jobs'] = dict(Build=dict(decision='accept'))
        state['ledger'] = [dict(ticket='t1', operator='megistus.code', phase='execute')]
        state['active']['t1']['heard'] = 999.0
        state['children'] = dict(c=dict(owner='a', original_revision='v1', returned='e'))
        record = run(state=state, asked='status')
        self.assertEqual(field(record, 'State'), 'Running')
        facts = {w['kind']: w['fact'] for w in record['witnesses']}
        self.assertEqual(facts['ticket']['admitted'], dict(decision='accept'))
        self.assertEqual(len(facts['ticket']['dispatches']), 1)
        self.assertEqual(facts['revisions']['repairs'][0]['original_revision'], 'v1')

    def test_the_command_writes_the_packet_it_asks_with(self):
        with tempfile.TemporaryDirectory() as temp:
            session_dir = Path(temp)/'session'
            session_dir.mkdir()
            (session_dir/'CanaryBox.json').write_text(json.dumps(session(held=dict(reason='x'))))
            packet = Path(temp)/'out/packet.json'
            audit.main(['--out', str(Path(temp)/'out'), '--session', str(session_dir),
                        '--packet', str(packet)])
            self.assertIn('class', json.loads(packet.read_text())['questions'])

    def test_the_record_goes_into_the_central_report_and_stays(self):
        import report as central
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            plan = dict(features=[dict(name='a', tests=str(out/'none'), source=[], modules=[])])
            options = type('O', (), dict(jobs=1, propose=None, author='x'))()
            central.report(plan, out, options)
            record = run(asked='why', report=json.loads((out/'report.json').read_text()))
            audit.publish(record, out)
            self.assertIn('## Audit:', (out/'report.md').read_text())
            again = central.report(plan, out, options)
            self.assertEqual(len(again['audits']), 1)
            self.assertIn('## Audit:', (out/'report.md').read_text())


if __name__ == '__main__':
    unittest.main()
