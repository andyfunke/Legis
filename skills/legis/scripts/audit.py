"""Ariadne's audit: collect the witnesses, settle what code can, ask one read-only worker the rest.

It reads a stopped or suspect run and writes one record. It repairs nothing and changes no run
file. A green, finished run and a live one need no record and no worker.

usage: audit.py --out DIR [--session DIR] [--report report.json] [--previous report.json]
                [--manifest manifest.json] [--subject EPOCH] [--heartbeat beats.json] [--now S]
                [--budget S] [--replies DIR --consumed DIR] [--env BEFORE AFTER]
                [--doctrine SKILL.md] [--spec SLICE ...] [--gate-notes notes.json] [--canaries records.json] [--asked TEXT] [--ask CMD | --reply FILE]
                [--packet FILE]

--ask reads the packet on stdin and prints the reply JSON: one call, to a worker that may read
and nothing else. --gate-notes is {gate address: the judge's stored reply notes} for a session
that did not keep them. A host that runs workers its own way writes the packet with --packet and
passes the answer back with --reply. --heartbeat is {ticket: last progress, epoch seconds}.

Exit 0: nothing to audit, or the next action is named. Exit 4: a decisive field is Open, so no
repair may be authorized.
"""
import argparse
import hashlib
import json
import sqlite3
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import keys                                                           # noqa: E402

FIELDS = ('State', 'First Divergence', 'Canary Status', 'Class', 'Approval Point')
DECISIVE = ('State', 'First Divergence', 'Class')
CLASSES = ('Spec Hole (Undisclosed)', 'Spec Hole (Undetermined)', 'Regression (Direct)',
           'Regression (Collateral)', 'Never-Built', 'Evidence Defect', 'Substrate Drift')
ACTIONS = {'Spec Hole': 'revise spec', 'Regression': 'reopen and repair',
           'Never-Built': 'reopen and repair', 'Substrate Drift': 'reopen and repair',
           'Evidence Defect': 'fix test'}
JUDGMENTS = ('necessity', 'sufficiency', 'discrimination', 'composition', 'reconstruction',
             'closure')
EXCERPT = 1600
OPEN = 'Open'


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Witnesses:
    """Every fact the ruling may cite, each under a Supergit key with its content revision."""

    def __init__(self, hashing=None):
        self.hashing, self.rows = hashing, []

    def add(self, kind, name, fact):
        text = json.dumps(fact, sort_keys=True, default=str)
        item = dict(id=f'W{len(self.rows) + 1}', kind=kind, name=name, fact=fact)
        if self.hashing:
            item['key'] = (self.hashing.mint('ariadne', 'witness', keys.slug(f'{kind}-{name}'))['key']
                           + '@' + self.hashing.revision(dict(text=text)))
        else:
            item['key'] = f'{kind}-{keys.slug(name)}@{digest(text.encode())}'
        self.rows.append(item)
        return item['id']


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8')) if path else None


def lane_of(address):
    return address.rsplit('/', 1)[0]


def epoch_of(lane):
    return lane.partition('/')[2].partition(':')[2] or lane.partition('/')[2]


def downstream(cards, edges):
    """Every card fed, directly or not, by these."""
    found, grew = set(cards), True
    while grew:
        more = {e['to'] for e in edges if e['from'] in found}
        grew = not more <= found
        found |= more
    return found - set(cards)


# State ---------------------------------------------------------------------------------------

def lane_state(lane, state, o):
    """(value, why, tickets) for one lane, from tickets, progress marks and returns."""
    tickets = {t: r for t, r in state.get('active', {}).items() if r.get('lane') == lane}
    held = state.get('deferred', {}).get(lane)
    if tickets:
        seen = []
        for ticket in tickets:
            beat = o['beats'].get(ticket)
            if ticket in o['returned']:
                seen.append('returned')
            elif beat is None:
                seen.append('unknown')
            else:
                seen.append('live' if o['now'] - beat <= o['budget'] else 'silent')
        if 'live' in seen:
            return 'Running', 'progress inside the budget', tickets
        if 'unknown' in seen:
            return OPEN, ('a ticket is open and nothing shows progress or death; silence does '
                          'not show a live worker'), tickets
        if 'silent' in seen:
            return 'Dropped', 'the ticket is open and its progress mark is past the budget', tickets
        return 'Silent-Complete', 'the reply exists and was never consumed', tickets
    if held:
        if held.get('reconcile'):
            return 'Timed-Out-Unreconciled', 'held with an effect nobody reconciled', tickets
        return 'Deadlocked', 'held with no open ticket and nothing scheduled to release it', tickets
    if state.get('complete'):
        return 'Silent-Complete', 'the session is complete and no return was recorded', tickets
    return 'Deadlocked', 'unfinished, not held and not ticketed', tickets


# Canary --------------------------------------------------------------------------------------

def canary_status(event, report, canaries):
    """Whether any canary saw this obligation, and whether it can tell pass from fail."""
    if event is None:
        return OPEN, 'no diverging event to look for a canary on'
    for c in canaries:                                     # explicit canary records
        if c.get('scope') == event['obligation']:
            if c.get('revision') != event.get('revision'):
                return 'Stale', 'registered for another revision'
            if c.get('result') in (None, 'blocked'):
                return 'Blocked', 'no read was possible'
            controls = c.get('controls') or {}
            if controls.get('valid') != 'pass' or controls.get('invalid') != 'fail':
                return 'Non-Discriminating', 'its controls do not separate pass from fail'
            return ('Valid-Green' if c['result'] == 'pass' else 'Valid-Red'), 'controls separate'
    row = event.get('row')
    if row:
        if row['status'] == 'hollow':
            return 'Non-Discriminating', 'the test passes with its module blanked'
        if row['status'] == 'green':
            return 'Valid-Green', 'passes, and fails with the module blanked'
        if row['status'] == 'not_run':
            why = (row.get('error') or '')
            if 'no module' in why or 'no test' in why:
                return 'Missing', why
            return 'Blocked', why or 'did not run'
        error = row.get('error') or ''
        if any(k in error for k in ('ImportError', 'ModuleNotFoundError', 'SyntaxError')):
            return 'Blocked', 'the check could not load'
        return 'Valid-Red', 'the test ran and failed'
    return 'Missing', 'no canary is registered for ' + event['obligation']


# Collecting ----------------------------------------------------------------------------------

def events(state, report, gate_notes):
    """Departures from the contract, in causal order, each from the recipient's side."""
    found = []
    accepted = state.get('accepted', {})
    held = state.get('deferred', {})
    for i, failure in enumerate(state.get('gate_failures', [])):
        address = failure['address']
        control = next((a for a in accepted if a.rsplit('/', 1)[1] == address.rsplit('/', 1)[1]
                        and lane_of(a) != lane_of(address)), None)
        kept = state.get('gate_repairs', {})
        note = next((r['open']['notes'] for k, r in kept.items()
                     if k.endswith('/' + address) and r.get('open')), gate_notes.get(address))
        found.append(dict(
            order=i, lane=lane_of(address), address=address, obligation='gate verdict',
            kind='gate edited' if failure.get('edited') else 'gate failed',
            intended='all six judgments PASS and the judged files unchanged',
            actual=('the judge edited what it judged' if failure.get('edited') else
                    'not PASS: ' + ', '.join(failure.get('gates') or [])),
            notes=note, control=control,
            revision=state.get('current', {}).get(epoch_of(lane_of(address)), 'v1')))
    rows = (report or {}).get('rows', [])
    control = next((r['feature'] + '/' + r['test'] for r in rows
                    if r['status'] == 'green' and r['test'] != 'wiring'), None)
    for c in (report or {}).get('canaries', []):
        if c['kind'] == 'changed' and not c.get('cleared'):
            found.append(dict(order=len(found), lane='Build/card:' + c['feature'],
                              address=c['test'], obligation='frozen test unchanged',
                              kind='test edited', intended='frozen bytes ' + str(c.get('was')),
                              actual='bytes ' + str(c.get('now')) + ' by ' + str(c.get('by')),
                              control=control, notes=None, revision=c.get('now')))
    for r in rows:
        if r['status'] != 'green':
            found.append(dict(
                order=len(found), lane='Build/card:' + r['feature'], address=r['test'],
                obligation=f"{r['feature']}/{r['test']}", kind='test ' + r['status'],
                intended='the test runs, passes and fails on a blank module',
                actual=f"{r['status']}: {(r.get('error') or '')[-300:]}", control=control,
                notes=None, revision=r.get('key'), row=r))
    # A bare hold says least, so it comes after anything that names what went wrong.
    for lane, h in held.items():
        if not any(e['lane'] == lane for e in found):
            found.append(dict(order=len(found), lane=lane, address=h.get('address'),
                              obligation='step return', kind='held', intended='the step returns',
                              actual=h.get('reason'), control=None, notes=None, revision='v1'))
    return found


def followed(state, event):
    """What the dispatcher did in that lane after the failure."""
    ops = [r.get('operator') for r in state.get('ledger', [])]
    later = [h[1:4:2] for h in state.get('history', []) if lane_of(h[1]) == event['lane']
             and h[1] > (event['address'] or '')]
    return dict(later_steps_in_lane=later,
                gate_repair_dispatched=ops.count('megistus.gate_repair'),
                test_runs_dispatched=ops.count('horus.run_suite'),
                open_ticket_in_lane=[r['address'] for r in state.get('active', {}).values()
                                     if r.get('lane') == event['lane']])


def admitted_gates(state):
    for address, result in state.get('accepted', {}).items():
        if result.get('G1') and result.get('notes'):
            yield address, result


def prior_pass(event, previous):
    """The earlier verified passing row for the same test, or None. A judge's PASS is not one."""
    row = event.get('row')
    for r in (previous or {}).get('rows', []) if row else []:
        if r['status'] == 'green' and (r['feature'], r['test']) == (row['feature'], row['test']):
            return r
    return None


def spec_quote(quote, texts):
    flat = ' '.join(str(quote).split())
    return len(flat) >= 12 and any(flat in ' '.join(t.split()) for t in texts)


def audit(o, ask=None, hashing=None):
    """One record, or None when there is nothing to audit."""
    state, report = o.get('state') or {}, o.get('report')
    w = Witnesses(hashing)
    found = events(state, report, o.get('gate_notes') or {})
    active, held = state.get('active', {}), state.get('deferred', {})
    edited = [e for e in found if e['kind'] in ('gate edited', 'test edited')]
    stuck = {(h.get('feature'), h.get('test')) for h in (report or {}).get('heals', [])
             if h.get('status') != 'healed'}
    exhausted = [e for e in found if e.get('row') and (e['row']['feature'], e['row']['test']) in stuck]
    live = [t for t in active if t in o['beats'] and o['now'] - o['beats'][t] <= o['budget']]
    reasons = []
    if held or (active and not live):
        reasons.append('stall')
    if exhausted:
        reasons.append('red left after spot heal')
    if edited:
        reasons.append('voided or edited gate or test')
    if o.get('asked'):
        reasons.append('asked: ' + o['asked'])
    if not reasons:
        return None

    subject = o.get('subject')
    if subject:
        chosen = next((e for e in found if subject in (e['lane'], epoch_of(e['lane']))), None)
        lane = chosen['lane'] if chosen else next(
            (l for l in [r.get('lane') for r in active.values()]
             if subject in (l, epoch_of(l))), subject)
    else:
        chosen = (exhausted or found or [None])[0]
        lane = chosen['lane'] if chosen else next(
            (r.get('lane') for r in active.values()), None)
    epoch = epoch_of(lane) if lane else None
    identity = state.get('identity', {})

    record = dict(schema='ariadne-ruling/v1', run_id=identity.get('execution'),
                  revision=(chosen or {}).get('revision'), epoch=epoch, subject=lane,
                  called_because=reasons, model_calls=0, refused=[])
    cite = {f: [] for f in FIELDS}

    # State
    lanes = sorted({*held, *(r.get('lane') for r in active.values() if r.get('lane'))})
    table = {l: lane_state(l, state, o)[0] for l in lanes}
    if state:
        value, why, tickets = lane_state(lane, state, o) if lane else (OPEN, 'no subject', {})
        cite['State'].append(w.add('ticket', lane or 'run', dict(
            open_tickets={t: {k: r.get(k) for k in ('address', 'operator', 'phase', 'attempt')}
                          for t, r in tickets.items()},
            progress={t: o['beats'].get(t) for t in tickets}, now=o['now'],
            budget_seconds=o['budget'], returned=sorted(set(tickets) & set(o['returned'])),
            held=held.get(lane) and {k: held[lane].get(k) for k in ('address', 'reason', 'reconcile')},
            session_complete=state.get('complete'))))
    else:
        value, why = OPEN, 'no session state was given'
    record['State'] = dict(value=value, why=why)
    record['run'] = {v: sorted(l for l, s in table.items() if s == v) for v in set(table.values())}
    if o['unconsumed']:
        cite['State'].append(w.add('queue', 'unconsumed replies', o['unconsumed']))
        record['unconsumed_replies'] = sorted(o['unconsumed'])

    # First divergence
    if chosen:
        fact = {k: chosen.get(k) for k in ('address', 'kind', 'intended', 'actual', 'control')}
        cite['First Divergence'].append(w.add('event', chosen['address'] or lane, fact))
        if chosen.get('notes'):
            cite['First Divergence'].append(w.add('reported', 'judge notes ' + chosen['address'],
                                                  str(chosen['notes'])[:EXCERPT]))
        record['First Divergence'] = dict(value=chosen['address'], intended=chosen['intended'],
                                          actual=chosen['actual'], control=chosen['control'])
        if not chosen['control']:
            record['First Divergence']['value'] = OPEN
            record['First Divergence']['why'] = 'no intact passing control in this run'
        cite['First Divergence'].append(w.add('followed', lane, followed(state, chosen)))
    else:
        record['First Divergence'] = dict(value=OPEN, why='no recorded departure for ' + str(lane))

    # Canary
    canaries = list(o.get('canaries') or [])
    status, why = canary_status(chosen, report, canaries)
    record['Canary Status'] = dict(value=status, why=why)
    cite['Canary Status'].append(w.add('canary', 'coverage', dict(
        registry=o.get('registry'),
        explicit_canaries=canaries, report_canaries=(report or {}).get('canaries', [])[:20],
        looked_for=chosen and chosen['obligation'])))

    # Admitted gates of the whole run: the judge's account of what it did
    for address, result in list(admitted_gates(state))[:8]:
        w.add('reported', 'admitting gate ' + address, dict(
            gate=address, actor=result.get('actor'), verdict='PASS',
            judge_says=str(result.get('notes'))[:EXCERPT]))
    gaps = state.get('spec_gaps', [])
    if gaps:
        w.add('spec', 'recorded specification gaps', gaps[:10])
    specs = [Path(p).read_text(encoding='utf-8') for p in o.get('spec') or []]
    spec_ids = [w.add('spec', f'slice {i}', t[:3000]) for i, t in enumerate(specs)]

    # Class
    before = prior_pass(chosen, o.get('previous')) if chosen else None
    env = o.get('env')
    drifted = env and env[0] != env[1]
    if env:
        cite['Class'].append(w.add('environment', 'diff', dict(before=env[0], after=env[1])))
    allowed = [c for c in CLASSES
               if (before or not c.startswith('Regression'))
               and (drifted or c != 'Substrate Drift')]
    value = why = rival = None
    kind = chosen['kind'] if chosen else ''
    row = (chosen or {}).get('row')
    if status == 'Non-Discriminating' or kind in ('gate edited', 'test edited'):
        value, why = 'Evidence Defect', 'the check itself cannot be trusted'
        rival = 'Never-Built'
    elif any(g.get('address') == (chosen or {}).get('address') for g in gaps):
        value, why = 'Spec Hole (Undetermined)', 'the gate recorded a specification gap'
        rival = 'Evidence Defect'
    elif row and before:
        cite['Class'].append(w.add('prior', 'passing row', before))
        same_test = before.get('key') == row.get('key')
        changed = o.get('changed')                       # modules changed since the prior pass
        if not same_test:
            value, why, rival = 'Evidence Defect', 'the test changed since it passed', \
                'Regression (Direct)'
        elif drifted and changed == []:
            value, why, rival = 'Substrate Drift', 'only the environment changed', \
                'Regression (Direct)'
        elif changed is not None and changed:
            own = o.get('modules') or []
            direct = bool(set(own) & set(changed))
            value = 'Regression (Direct)' if direct else 'Regression (Collateral)'
            why = 'passed before; ' + ('its own module' if direct else 'a dependency') + ' changed'
            rival = 'Substrate Drift'
    elif row and row['status'] == 'not_run' and 'no module written' in (row.get('error') or ''):
        value, why, rival = 'Never-Built', 'no module was ever written', 'Spec Hole (Undisclosed)'
    if value:
        record['Class'] = dict(value=value, why=why, rival=rival, by='code')
        cite['Class'] += cite['First Divergence'][:1]

    # The one question for a worker
    need = []
    if chosen and not value:
        need.append('class')
    if any(True for _ in admitted_gates(state)):
        need.append('admitted_defects')
    reply = {}
    if need:
        packet = dict(
            subject=dict(run=record['run_id'], epoch=epoch, revision=record['revision']),
            settled={k: record.get(k, {}).get('value') for k in FIELDS if k in record},
            witnesses=w.rows,
            prior_verified_pass=bool(before),
            questions=dict(
                **({'class': dict(one_of=allowed + [OPEN], reply_fields=[
                    'value', 'why', 'rival', 'witnesses', 'spec_quote (Spec Hole only)',
                    'would_settle (when Open)'])} if 'class' in need else {}),
                **({'admitted_defects': 'For each admitting gate whose own account shows it did '
                    'something a gate must not do, or passed with a duty unmet: [{witness, quote, '
                    'defect}], quote copied exactly from that witness. Else [].'}
                   if 'admitted_defects' in need else {})),
            answer='Reply one JSON object with the keys named in questions. No other text.')
        if o.get('doctrine'):
            text = Path(o['doctrine']).read_text(encoding='utf-8')
            packet['procedure'] = '## Ruling' + text.split('## Ruling', 1)[-1].split('\n## ', 1)[0]
        o['packet'] = packet
        if o.get('reply') is not None:
            reply, record['model_calls'] = o['reply'], 1
        elif ask:
            reply, record['model_calls'] = ask(packet), 1
        reply = reply if isinstance(reply, dict) else {}

    ids = {r['id'] for r in w.rows}
    if 'class' in need:
        answer = reply.get('class') or {}
        label, cited = answer.get('value'), [c for c in answer.get('witnesses') or [] if c in ids]
        problem = None
        if not answer:
            problem = 'no worker answered'
        elif label == OPEN:
            problem = 'the worker left it open'
        elif label and label.startswith('Regression') and not before:
            problem = 'Regression refused: no prior verified pass of this contract'
        elif label not in allowed:
            problem = f'{label!r} is not an allowed class here'
        elif not cited:
            problem = 'no witness cited'
        elif label.startswith('Spec Hole') and not spec_quote(
                answer.get('spec_quote'), specs + [str(r['fact']) for r in w.rows
                                                   if r['kind'] == 'spec']):
            problem = 'Spec Hole needs words quoted from the specification, and none matched'
        if problem:
            record['Class'] = dict(value=OPEN, why=problem, by='worker',
                                   would_settle=answer.get('would_settle'))
            if label not in (None, OPEN):
                record['refused'].append(dict(field='Class', claimed=label, why=problem))
        else:
            record['Class'] = dict(value=label, why=answer.get('why'), rival=answer.get('rival'),
                                   by='worker')
            cite['Class'] += cited
    record.setdefault('Class', dict(value=OPEN, why='no diverging event to classify'))

    # Approval point
    flagged = []
    for item in reply.get('admitted_defects') or []:
        row_ = next((r for r in w.rows if r['id'] == item.get('witness')
                     and r['name'].startswith('admitting gate ')), None)
        said = ' '.join(str(row_['fact']['judge_says']).split()) if row_ else ''
        quote = ' '.join(str(item.get('quote', '')).split())
        if row_ and len(quote) >= 12 and quote in said:
            flagged.append(dict(revision=record['revision'] or 'v1', gate=row_['fact']['gate'],
                                actor=row_['fact']['actor'], defect=item.get('defect'),
                                quote=quote, witness=row_['id']))
        else:
            record['refused'].append(dict(field='Approval Point', claimed=item,
                                          why='the quote is not in that gate record'))
    merged = {}
    for f in flagged:                                      # one entry per gate
        if f['gate'] in merged:
            merged[f['gate']]['defect'] = f"{merged[f['gate']]['defect']} {f['defect']}"
        else:
            merged[f['gate']] = f
    flagged = list(merged.values())
    here = [f for f in flagged if epoch_of(lane_of(f['gate'])) == epoch]
    elsewhere = [f for f in flagged if f not in here]
    if elsewhere:
        record['admitted_defects_elsewhere'] = elsewhere
    if here and chosen is None:
        # Nothing was recorded as failing here, but the admitting judge's own account is a departure.
        control = next((a for a in state.get('accepted', {})
                        if a not in {f['gate'] for f in flagged}), None)
        first = here[0]
        record['First Divergence'] = dict(
            value=first['gate'] if control else OPEN, control=control,
            intended='a gate changes no file it judges and passes no unmet duty',
            actual=str(first['defect'])[:300],
            why="from the judge's own account; the bytes were never compared")
        cite['First Divergence'] += [first['witness']]
        status, why = canary_status(dict(obligation='gate verdict'), report, canaries)
        record['Canary Status'] = dict(value=status, why=why)
        record['Class'] = dict(value='Evidence Defect', why='the admitting check cannot be trusted',
                               rival='Never-Built', by='code')
        cite['Class'] += [first['witness']]
    admitted = [dict(revision=record['revision'], gate=a, actor=r.get('actor'))
                for a, r in admitted_gates(state) if chosen and a == chosen['address']]
    if here:
        record['Approval Point'] = dict(value=here)
        cite['Approval Point'] += [f['witness'] for f in here]
    elif admitted:
        record['Approval Point'] = dict(value=admitted)
        cite['Approval Point'] += cite['First Divergence'][:1]
    elif chosen and chosen['kind'] in ('gate failed', 'held'):
        record['Approval Point'] = dict(value='none: stopped at ' + str(chosen['address'])
                                        + ', nothing admitted it')
        cite['Approval Point'] += cite['First Divergence'][:1]
    else:
        record['Approval Point'] = dict(value=OPEN, why='no gate or grant record shows what '
                                        'admitted this')

    # Claims to reopen: whatever stands on the faulted or flagged epochs
    edges = (o.get('manifest') or {}).get('crossings', [])
    accepted = state.get('accepted', {})
    bad = {epoch_of(lane_of(f['gate'])) for f in flagged}
    stale = {a for f in flagged for a in accepted
             if lane_of(a) == lane_of(f['gate']) and a >= f['gate']}
    fed = downstream(bad | ({epoch} if epoch else set()), edges)
    stale |= {a for a in accepted if epoch_of(lane_of(a)) in fed}
    if chosen and chosen['address'] in accepted:
        stale.add(chosen['address'])
    record['dependent_claims_to_reopen'] = sorted(stale)
    record['dependent_epochs_waiting'] = sorted(fed)

    for f in FIELDS:
        record[f]['witnesses'] = sorted(set(cite[f]), key=lambda i: int(i[1:]))
        if record[f]['value'] != OPEN and not record[f]['witnesses']:
            record[f] = dict(value=OPEN, why='no witness', witnesses=[])
    record['witnesses'] = w.rows
    return close(record)


def close(record):
    """The six judgments, both directions, and the next action."""
    opened = [f for f in FIELDS if record[f]['value'] == OPEN]
    decisive = [f for f in DECISIVE if f in opened]
    label = record['Class']['value']
    if record['State']['value'] == 'Running':
        action = 'wait'
    elif decisive:
        action = None
    else:
        action = ACTIONS[label.split(' (')[0]]
        if label.startswith('Regression') and 'Approval Point' in opened:
            action, decisive = None, ['Approval Point']
    ids = {r['id'] for r in record['witnesses']}
    passed = dict(
        necessity=all(f in record for f in FIELDS) and 'dependent_claims_to_reopen' in record,
        sufficiency=action is not None,
        discrimination=label == OPEN or bool(record['Class'].get('rival')),
        composition=not (label.startswith('Regression') and not any(
            r['kind'] == 'prior' for r in record['witnesses'])),
        reconstruction=all(record[f]['value'] == OPEN or record[f]['witnesses']
                           and set(record[f]['witnesses']) <= ids for f in FIELDS),
        closure=all(record[f].get('why') for f in opened))
    record.update(open=opened, next_action=action,
                  repair_allowed=action in ('reopen and repair', 'fix test', 'revise spec'),
                  judgments={k: 'PASS' if passed[k] else 'FAIL' for k in JUDGMENTS})
    if not (passed['composition'] and passed['reconstruction']):
        record.update(next_action=None, repair_allowed=False)
    return record


def block(rulings):
    """The audit section of the central report."""
    lines = []
    for r in rulings:
        lines += ['', f"## Audit: {r['subject']} ({', '.join(r['called_because'])})", '',
                  '| Field | Ruling | Witnesses |', '|---|---|---|']
        for f in FIELDS:
            value = r[f]['value']
            if isinstance(value, list):
                value = '; '.join(f"{v['gate']} by {v['actor']}" for v in value)
            why = r[f].get('why')
            text = f'{value}' + (f' ({why})' if why else '')
            lines.append(f"| {f} | {text[:300].replace('|', '/')} | "
                         f"{', '.join(r[f]['witnesses'])} |")
        for d in r.get('admitted_defects_elsewhere', []):
            lines.append(f"\nAlso admitted with a defect: {d['gate']} by {d['actor']} "
                         f"({d['witness']}): {str(d['defect'])[:200]}")
        lines += ['', f"Next action: {r['next_action'] or 'none, decisive fields are Open'}. "
                  f"Claims to reopen: {len(r['dependent_claims_to_reopen'])}. "
                  f"Model calls: {r['model_calls']}."]
    return '\n'.join(lines) + '\n'


def publish(record, out):
    """Keep the record beside the central report, and put it in it."""
    folder = Path(out)/'audits'
    folder.mkdir(parents=True, exist_ok=True)
    path = folder/f"{len(list(folder.glob('*.json'))) + 1:03d}-{keys.slug(record['epoch'] or 'run')}.json"
    path.write_text(json.dumps(record, indent=1, sort_keys=True, default=str))
    (folder/(path.stem + '.md')).write_text(block([record]))
    whole = Path(out)/'report.json'
    if whole.is_file():
        body = json.loads(whole.read_text())
        body['audits'] = body.get('audits', []) + [record]
        whole.write_text(json.dumps(body, indent=1, sort_keys=True, default=str))
    central = Path(out)/'report.md'
    old = central.read_text() if central.is_file() else '# Test report\n'
    central.write_text(old + block([record]))
    return path


def registry(session):
    """What Canary was told to expect and saw read, counted by site. Read-only."""
    path = Path(session)/'canary.sqlite'
    if not path.is_file():
        return None
    db = sqlite3.connect(f'file:{path.resolve().as_posix()}?mode=ro', uri=True)
    try:
        sites = {}
        for site, in db.execute('select site from reads'):
            sites[site] = sites.get(site, 0) + 1
        return dict(reads_by_site=sites, **{
            table: db.execute(f'select count(*) from {table}').fetchone()[0]
            for table in ('expected', 'reads', 'conflicts')})
    finally:
        db.close()


def options(args):
    state = load(Path(args.session)/'CanaryBox.json') if args.session else None
    returned, unconsumed = [], []
    if args.replies:
        done = {p.name for p in Path(args.consumed).glob('*.json')}
        last = max((int(n.split('.')[0]) for n in done if n[0].isdigit()), default=0)
        for path in sorted(Path(args.replies).glob('*.json')):
            if path.name not in done and path.stem.isdigit() and int(path.stem) > last:
                unconsumed.append(path.stem)
                body = load(path)
                if isinstance(body, dict) and body.get('ticket'):
                    returned.append(body['ticket'])
    return dict(registry=registry(args.session) if args.session else None, state=state, gate_notes=load(args.gate_notes), report=load(args.report), previous=load(args.previous),
                manifest=load(args.manifest), subject=args.subject,
                beats=load(args.heartbeat) or {}, now=args.now or time.time(), budget=args.budget,
                returned=returned, unconsumed=unconsumed,
                env=[load(p) for p in args.env] if args.env else None,
                doctrine=args.doctrine, spec=args.spec, asked=args.asked,
                reply=load(args.reply), canaries=load(args.canaries) if args.canaries else None,
                changed=args.changed, modules=args.modules)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--out', required=True)
    for name in ('--session', '--report', '--previous', '--manifest', '--subject', '--heartbeat',
                 '--replies', '--consumed', '--doctrine', '--asked', '--ask', '--reply',
                 '--packet', '--canaries', '--gate-notes'):
        p.add_argument(name)
    p.add_argument('--now', type=float)
    p.add_argument('--budget', type=float, default=30)
    p.add_argument('--env', nargs=2)
    p.add_argument('--spec', nargs='*')
    p.add_argument('--changed', nargs='*', help='modules changed since the prior pass')
    p.add_argument('--modules', nargs='*', help="the subject's own modules")
    args = p.parse_args(argv)
    o = options(args)

    def ask(packet):
        import spot_heal
        code, out, err = spot_heal.command(args.ask, Path(args.out).resolve().parent,
                                           stdin=json.dumps(packet, default=str), timeout=600)
        try:
            return json.loads(out[out.index('{'):out.rindex('}') + 1])
        except ValueError:
            return {}

    try:
        hashing = keys.supergit()
    except LookupError:
        hashing = None
    record = audit(o, ask if args.ask else None, hashing)
    if record is None:
        print(json.dumps(dict(audit=None, model_calls=0, why='nothing stopped, nothing edited, '
                              'nothing left red and nobody asked')))
        return 0
    if args.packet:
        Path(args.packet).write_text(json.dumps(o.get('packet'), indent=1, default=str))
        if o.get('packet') and o['reply'] is None and not args.ask:
            print(json.dumps(dict(packet=args.packet)))
            return 0
    path = publish(record, args.out)
    print(json.dumps(dict(record=str(path), **{f: record[f]['value'] for f in FIELDS
                                               if f != 'Approval Point'},
                          next_action=record['next_action'], open=record['open'],
                          model_calls=record['model_calls'])))
    return 0 if record['next_action'] else 4


if __name__ == '__main__':
    sys.exit(main())
