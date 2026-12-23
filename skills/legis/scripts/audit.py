"""Ariadne's audit: collect the witnesses, settle what code can, ask one read-only worker the rest.

It reads a stopped or suspect run and writes one record. It repairs nothing and changes no run
file. A green, finished run and a live one need no record and no worker.

usage: audit.py --out DIR [--session DIR] [--report report.json] [--previous report.json]
                [--manifest manifest.json] [--subject EPOCH] [--heartbeat beats.json] [--now S]
                [--budget S] [--replies DIR --consumed DIR] [--env BEFORE AFTER]
                [--all] [--doctrine SKILL.md] [--slices STORE] [--spec SLICE ...]
                [--asked-before] [--gate-notes notes.json] [--canaries records.json] [--asked TEXT] [--ask CMD | --reply FILE]
                [--packet FILE]

--ask reads the packet on stdin and prints the reply JSON: one call, to a worker that may read
and nothing else. --gate-notes is {gate address: the judge's stored reply notes} for a session
that did not keep them. A host that runs workers its own way writes the packet with --packet and
passes the answer back with --reply. --heartbeat is {ticket: last progress, epoch seconds}.

The worker gets the keyed specification slice of the stopped epoch (--slices, the store
slices.py admit wrote; a Horus session names its own) and the contracts generated from it. With
no slice it is not offered Spec Hole. Every ruling names a next action and who receives it.

Her case is walked by hash from the stopped step back to the specification, over the AST nodes
the run wrote (the session's "ast" index, resolved in SESSION/ast). A missing node is named as a gap and never filled from
anybody's account. --all rules once on each distinct stall and accounts for every stopped step.

Only Regression and Never-Built allow a code repair; barred() is what every repair path asks.

Exit 0: nothing to audit, or no decisive field Open. Exit 4: a decisive field is Open.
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
RECIPIENTS = {'Spec Hole': 'owner', 'Evidence Defect': 'test author, not the code author',
              'Never-Built': 'build owner', 'Regression': 'build owner',
              'Substrate Drift': 'host operator'}
EXCERPT = 1600
GATES_SHOWN = 8
OPEN = 'Open'
NO_FAULT = 'None: nothing was produced'
RECONCILE = 'host operator'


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


def scope_of(address):
    """(kind, name) of the scope in 'Job/kind:name/NN'."""
    kind, _, name = address.split('/')[1].partition(':') if '/' in address else (address, '', '')
    return (kind, name)


def reopened(faults, cards, edges, accepted):
    """(accepted claims to reopen, cards they cover) for faults at cards, crossings or ROOT.

    A fault's own cards are the card, both ends of the crossing, or every card. Those and every
    card downstream reopen, with each crossing touching one of them, and ROOT with any card."""
    own = set()
    for name in faults:
        edge = next((e for e in edges if e.get('id') == name), None)
        if edge:
            own |= {edge['from'], edge['to']}
        elif name == 'ROOT':
            own |= set(cards)
        elif name in cards:
            own.add(name)
    fed = own | downstream(own, edges)
    touching = {e['id'] for e in edges if e['from'] in fed or e['to'] in fed}
    stale = set()
    for claim in accepted:
        kind, name = scope_of(claim)
        if (kind == 'card' and name in fed) or (kind == 'edge' and name in touching) \
                or (kind == 'ROOT' and fed):
            stale.add(claim)
    return stale, fed


# State ---------------------------------------------------------------------------------------

def liveness(ticket, row, o, rows=None):
    """One worker, by what the run recorded on its ticket: its own limit, never a general one
    when the ticket carries it."""
    if ticket in o['returned'] or row.get('returned'):
        return 'returned'
    if row.get('silent'):
        return 'silent'
    beat = o['beats'].get(ticket, row.get('heard'))
    if beat is None:                         # no activity yet: from dispatch, or from its turn
        start = row.get('sent')
        for name in row.get('ahead') or []:
            other = (rows or {}).get(name)
            if not other:
                continue
            if other.get('returned'):
                end = other['returned']
            elif liveness(name, other, o, rows) == 'live':
                return 'live'                # queued behind a worker: not timed
            else:                            # the first whole second it counted as silent
                last = other.get('heard', other.get('sent'))
                end = None if last is None else last + (other.get('limit') or o['budget']) + 1
            if end is not None and start is not None:
                start = max(start, end)
        beat = start
    if beat is None:
        return 'unknown'
    return 'live' if o['now'] - beat <= (row.get('limit') or o['budget']) else 'silent'


def lane_state(lane, state, o):
    """(value, why, tickets) for one lane, from tickets, progress marks and returns."""
    held_rows = (state.get('deferred', {}).get(lane) or {}).get('active') or {}
    dead = [t for t, r in held_rows.items() if r.get('silent') and not r.get('returned')]
    if dead:                                  # the run marked it silent past its own limit
        return 'Dropped', ('silent past its limit of ' + str(held_rows[dead[0]].get('limit'))
                           + ' seconds: ' + ', '.join(dead)), held_rows
    tickets = {t: r for t, r in state.get('active', {}).items() if r.get('lane') == lane}
    held = state.get('deferred', {}).get(lane)
    if tickets:
        rows = dict(state.get('active', {}))
        for other in state.get('deferred', {}).values():
            rows.update(other.get('active') or {})
        seen = [liveness(t, r, o, rows) for t, r in tickets.items()]
        if 'silent' in seen:                 # each worker is judged: a live one hides nobody
            dead = [t for t, v in zip(tickets, seen) if v == 'silent']
            return 'Dropped', ('open past the budget with no progress: ' + ', '.join(dead)), tickets
        if 'unknown' in seen:
            return OPEN, ('a ticket is open and nothing shows progress or death; silence does '
                          'not show a live worker'), tickets
        if 'live' in seen:
            return 'Running', 'progress inside the budget', tickets
        return 'Silent-Complete', 'the reply exists and was never consumed', tickets
    if held:
        if held.get('reconcile'):
            return 'Timed-Out-Unreconciled', 'held with an effect nobody reconciled', tickets
        return 'Deadlocked', 'held with no open ticket and nothing scheduled to release it', tickets
    if state.get('complete'):
        return 'Silent-Complete', 'the session is complete and no return was recorded', tickets
    return 'Deadlocked', 'unfinished, not held and not ticketed', tickets


# Repair --------------------------------------------------------------------------------------

def barred(rulings, card, revision=None):
    """Why this card's code may not be repaired under the rulings {lane: record}, or None.
    Every repair path asks. A ruling on the whole run or on a crossing covers each card in it."""
    for lane, r in rulings.items():
        if not r.get('hold') and not (r.get('repair_allowed') and r.get('live')):
            continue                              # information about no live stop holds nothing
        name = lane.partition('/')[2] if '/' in lane else lane
        kind, _, rest = name.partition(':')
        cards = rest.split(':') if kind == 'edge' else [rest or kind]
        if name not in ('', 'ROOT') and card not in cards:
            continue
        if r.get('repair_allowed') is not True:
            return 'Ariadne left this open, no repair: ' + ', '.join(
                r.get('open') or ['the next action is not a code repair'])
        if revision and r.get('current') and r['current'] != revision:
            return 'Ariadne ruled on another revision, no repair until she rules on this one'
    return None


def stalls(state, operators=None):
    """{cause: [lanes]} for every stopped step. Lanes share a ruling only when code can show they
    share a cause: the same operator and word for word the same mechanical reason. A verdict or
    a decision is particular to its lane, so each gets its own. A gate flagged as edited is a
    stop too, held or not."""
    operators, found = operators or {}, {}
    held = dict(state.get('deferred', {}))
    for lane, h in sorted(held.items()):
        reason = str(h.get('reason'))
        own = any(lane_of(f['address']) == lane for f in state.get('gate_failures', [])) \
            or reason.startswith(('unresolved', 'unqualified', 'set aside'))
        cause = (lane.partition('/')[0], operators.get(h.get('address'), ''),
                 reason.replace(lane.rpartition(':')[2], '*'), *([lane] if own else []))
        found.setdefault(' | '.join(cause), []).append(lane)
    for f in state.get('gate_failures', []):
        lane = lane_of(f['address'])
        if f.get('edited') and lane not in held and lane not in found.get('edited gate', []):
            found.setdefault('edited gate', []).append(lane)
    return found


# The walk ------------------------------------------------------------------------------------

def address_of(step):
    """'<run>/<address>#<attempt>' -> address."""
    return str(step).partition('#')[0].partition('/')[2]


def read_nodes(session, state):
    """{ref: node} for the AST a run wrote: state["ast"] names them, SESSION/ast holds them.
    One that does not resolve is left out, so the walk reports it as a gap."""
    found = {}
    refs = (state or {}).get('ast') or {}
    if not session or not refs:
        return found
    store = keys.Store(Path(session)/'ast')
    for ref in refs.values():
        try:
            found[ref] = json.loads(store.get(ref))
        except Exception:
            continue
    return found


def gate_marks(nodes, gates):
    """{gate address: [before and after]} for gates that have a node: the revisions it read
    against the revisions it wrote, key by key."""
    marks = {}
    for node in nodes.values():
        address = address_of(node.get('step'))
        if address not in gates:
            continue
        before = dict(k.split('@', 1) for k in node.get('in', []) if '@' in k)
        after = dict(k.split('@', 1) for k in node.get('out', []) if '@' in k)
        same = {k: v for k, v in before.items() if k in after}
        marks.setdefault(address, []).append(
            dict(before=same, after={k: after[k] for k in same}))
    return marks


def walk(nodes, address):
    """Back from a step along from[].node to the specification. (path, gaps), causes first."""
    start = [(ref, n) for ref, n in nodes.items() if address_of(n.get('step')) == address]
    if not start:          # it never produced anything: walk from the last step of its lane
        before = sorted((address_of(n.get('step')), ref) for ref, n in nodes.items()
                        if lane_of(address_of(n.get('step'))) == lane_of(address)
                        and address_of(n.get('step')) < address)
        start = [(ref, nodes[ref]) for _, ref in before[-1:]]
    if not start:
        return [], [f'not recorded: step {address}']
    path, gaps, seen, rooted = [], [], set(), False

    def visit(ref, node):
        nonlocal rooted
        if ref in seen:
            return
        seen.add(ref)
        rooted = rooted or node.get('op') == 'spec'
        for parent in node.get('from', []):
            if parent.get('node') in nodes:
                visit(parent['node'], nodes[parent['node']])
            else:
                gaps.append(f"not recorded: {parent.get('step')}, read by {node.get('step')}")
        path.append(dict(node, ref=ref))

    for ref, node in start:
        visit(ref, node)
    if not rooted:
        gaps.append('the walk never reaches a specification node')
    return path, sorted(set(gaps))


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

def gate_bytes(state, address):
    """True or False when the judged files were hashed around this gate, else None."""
    seen = (state.get('gate_hashes') or {}).get(address)
    return any(h['before'] != h['after'] for h in seen) if seen else None



def clean_control(accepted, address, dirty):
    """An intact accepted step of another lane in the same run, the same position first."""
    clean = [a for a in accepted if a not in dirty and lane_of(a) != lane_of(address)]
    step = address.rsplit('/', 1)[-1]
    return next((a for a in clean if a.rsplit('/', 1)[-1] == step), clean[0] if clean else None)


def events(state, report, gate_notes):
    """Departures from the contract, in causal order, each from the recipient's side."""
    found = []
    accepted = state.get('accepted', {})
    held = state.get('deferred', {})
    dirty = {f['address'] for f in state.get('gate_failures', [])} \
        | {a for a in state.get('gate_hashes') or {} if gate_bytes(state, a)}
    for i, failure in enumerate(state.get('gate_failures', [])):
        address = failure['address']
        control = clean_control(accepted, address, dirty)
        kept = state.get('gate_repairs', {})
        note = next((r['open']['notes'] for k, r in kept.items()
                     if k.endswith('/' + address) and r.get('open')), gate_notes.get(address))
        hashed = gate_bytes(state, address)
        edited = bool(failure.get('edited')) if hashed is None else hashed
        verdict = 'not PASS: ' + ', '.join(failure.get('gates') or [])
        found.append(dict(
            order=i, lane=lane_of(address), address=address, obligation='gate verdict',
            kind='gate edited' if edited else 'gate failed',
            intended='all six judgments PASS and the judged files unchanged',
            actual=('the judged files changed during the gate (hashes differ)' if hashed else
                    'the judge was flagged as editing (reported, not verified)' if edited else
                    verdict),
            notes=note, control=control,
            revision=state.get('current', {}).get(epoch_of(lane_of(address)), 'v1')))
    for address in state.get('gate_hashes') or {}:        # a pass whose files changed
        if gate_bytes(state, address) and not any(e['address'] == address for e in found):
            found.append(dict(
                order=len(found), lane=lane_of(address), address=address,
                obligation='gate verdict', kind='gate edited',
                intended='the judged files unchanged by the gate',
                actual='the judged files changed during the gate (hashes differ)',
                notes=None, revision=state.get('current', {}).get(epoch_of(lane_of(address)), 'v1'),
                control=clean_control(accepted, address, dirty)))
    rows = (report or {}).get('rows', [])
    control = next((r['feature'] + '/' + r['test'] for r in rows
                    if r['status'] == 'green' and r['test'] != 'wiring'), None)
    for c in (report or {}).get('canaries', []):
        if c['kind'] == 'changed' and not c.get('cleared') and c.get('step') != 'report correction':
            found.append(dict(order=len(found), lane='Build/card:' + c['feature'],
                              address=c['test'], obligation='frozen test unchanged',
                              kind='test edited', intended='frozen bytes ' + str(c.get('was')),
                              actual='bytes ' + str(c.get('now')) + ' by ' + str(c.get('by')),
                              control=control, notes=None, revision=c.get('now')))
    for r in rows:
        if r['status'] != 'green':
            where = 'Build/ROOT' if r['feature'] == 'ROOT' else \
                'Wiring/edge:' + r['feature'] if r['test'] == 'wiring' else 'Build/card:' + r['feature']
            found.append(dict(
                order=len(found), lane=where, address=r['test'],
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


def contracts(text):
    """Python contracts generated from the typed tables of a slice, and from nothing else."""
    import contracts_gen
    try:
        types, ports = contracts_gen.parse(text)
        return contracts_gen.gen(types, ports)[0] if types or ports else None
    except Exception:                                      # a table it cannot read
        return None


def keyed_slice(o, state, epoch):
    """(text, problem): the keyed pieces this epoch reaches, the same the run was handed."""
    store = o.get('slices') or state.get('slice_store')
    if not store:
        return None, 'no slice store was given'
    try:
        import slices
        refs, text = slices.packet(store, epoch or 'ROOT')
    except (LookupError, OSError, ValueError) as error:
        return None, f'the slice did not resolve: {error}'
    used = (state.get('slices') or {}).get(epoch or 'ROOT')
    if used and set(used) != set(refs):
        return None, 'the store holds another revision of the slice than the run used'
    return text, None


def gate_accounts(state, lane, gate_notes):
    """(shown, left out): every gate's own account, passed or failed, this lane's first."""
    rows = [dict(address=a, verdict='PASS', actor=r.get('actor'), notes=r['notes'])
            for a, r in admitted_gates(state)]
    kept = state.get('gate_repairs', {})
    for failure in state.get('gate_failures', []):
        address = failure['address']
        note = next((r['open']['notes'] for k, r in kept.items()
                     if k.endswith('/' + address) and r.get('open')), gate_notes.get(address))
        if note:
            rows.append(dict(address=address, verdict='not PASS', actor=None, notes=note))
    rows.sort(key=lambda r: lane_of(r['address']) != lane)
    own = sum(lane_of(r['address']) == lane for r in rows)
    shown = max(own, GATES_SHOWN)
    return [dict(r, limit=None if lane_of(r['address']) == lane else EXCERPT)
            for r in rows[:shown]], len(rows[shown:])


def spec_quote(quote, texts):
    flat = ' '.join(str(quote).split())
    return len(flat) >= 12 and any(flat in ' '.join(t.split()) for t in texts)


def audit(o, ask=None, hashing=None):
    """One record, or None when there is nothing to audit."""
    state, report = o.get('state') or {}, o.get('report')
    nodes = o.get('nodes') or {}
    gates = {f['address'] for f in state.get('gate_failures', [])} \
        | {a for a, _ in admitted_gates(state)}
    if nodes:
        state = dict(state, gate_hashes=gate_marks(nodes, gates))
    w = Witnesses(hashing)
    found = events(state, report, o.get('gate_notes') or {})
    active, held = state.get('active', {}), state.get('deferred', {})
    edited = [e for e in found if e['kind'] in ('gate edited', 'test edited')]
    stuck = {(h.get('feature'), h.get('test')) for h in (report or {}).get('heals', [])
             if h.get('status') != 'healed'}
    exhausted = [e for e in found if e.get('row') and (e['row']['feature'], e['row']['test']) in stuck]
    live = [t for t, r in active.items() if liveness(t, r, o) == 'live']
    reasons = []
    silent = [t for t, r in active.items() if liveness(t, r, o) == 'silent']
    idle = state.get('started') and not state.get('complete') and not active and not held
    if held or idle or silent or (active and not live):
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
        order = {h[1]: i for i, h in enumerate(state.get('history') or []) if len(h) > 1}
        chosen = min(found, default=None,                  # what came first, not what is loudest
                     key=lambda e: (order.get(e['address'], len(order)), e['order']))
        lane = chosen['lane'] if chosen else next(
            (r.get('lane') for r in active.values()), None)
    epoch = epoch_of(lane) if lane else None
    identity = state.get('identity', {})

    record = dict(schema='ariadne-ruling/v1', run_id=identity.get('execution'),
                  revision=(chosen or {}).get('revision'), epoch=epoch, subject=lane,
                  called_because=reasons, model_calls=0, refused=[],
                  also=list(o.get('also') or []))
    record['stopped'] = [dict(lane=l, address=h.get('address'), reason=h.get('reason'))
                         for l, h in sorted(held.items())]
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
            held=held.get(lane) and {k: held[lane].get(k)
                                     for k in ('address', 'reason', 'reconcile', 'ticket', 'active')},
            gate_record={k: v for k, v in state.get('gate_repairs', {}).items()
                         if lane and ('/' + lane + '/') in ('/' + k)},
            gate_edit_check=state.get('gate_edit_check'),
            admitted=(state.get('jobs') or {}).get(str(lane).partition('/')[0]),
            dispatches=[r for r in state.get('ledger', [])
                        if r.get('ticket') in set(tickets) | set((held.get(lane) or {}).get('active', {}))],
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
            defective = sorted(a for a in state.get('accepted', {})) + sorted(
                f['address'] for f in state.get('gate_failures', []))
            record['defective_controls'] = [a for a in defective if a != chosen['address']]
            record['First Divergence']['value'] = OPEN
            record['First Divergence']['why'] = 'no clean control: every candidate is defective'
        cite['First Divergence'].append(w.add('followed', lane, followed(state, chosen)))
    else:
        record['First Divergence'] = dict(value=OPEN, why='no recorded departure for ' + str(lane))

    # The walk. With nodes, a gap means an earlier divergence cannot be ruled out.
    path, gaps_ = walk(nodes, chosen['address']) \
        if nodes and chosen else ([], ['this run recorded no AST node'])
    record['walk'] = dict(complete=not gaps_, gaps=gaps_[:20],
                          path=[n.get('step') for n in path])
    for n in path:
        cite['First Divergence'].append(w.add('node', str(n.get('step')), dict(
            op=n.get('op'), ref=n.get('ref'), read=n.get('in'), wrote=n.get('out'))))
    if nodes and gaps_:
        record['First Divergence'] = dict(value=OPEN, why='walk incomplete: ' + gaps_[0])
    elif nodes and chosen:
        broken = {e['address'] for e in found}
        first = next((address_of(n['step']) for n in path
                      if address_of(n['step']) in broken), None)
        if first and first != chosen['address']:           # an earlier node broke its contract
            chosen = next(e for e in found if e['address'] == first)
            record['First Divergence'].update(value=first, intended=chosen['intended'],
                                              actual=chosen['actual'])
    elif chosen:
        record['First Divergence'].update(basis='reported')
        record['First Divergence'].setdefault('why', 'walk incomplete: ' + gaps_[0])

    # Canary
    canaries = list(o.get('canaries') or [])
    status, why = canary_status(chosen, report, canaries)
    record['Canary Status'] = dict(value=status, why=why)
    cite['Canary Status'].append(w.add('canary', 'coverage', dict(
        registry=o.get('registry'),
        explicit_canaries=canaries, report_canaries=(report or {}).get('canaries', [])[:20],
        looked_for=chosen and chosen['obligation'])))

    # What each gate said it did. An account is a report, not a fact.
    shown, left = gate_accounts(state, lane, o.get('gate_notes') or {})
    for row_ in shown:
        passed = row_['verdict'] == 'PASS'
        w.add('reported', ('admitting gate ' if passed else 'failed gate ') + row_['address'], dict(
            gate=row_['address'], actor=row_['actor'], verdict=row_['verdict'],
            judge_says=str(row_['notes'])[:row_['limit']]))
    if left:
        record['gate_accounts_not_examined'] = left
    hashed = [dict(gate=a_, status='verified by hash')
              for a_ in state.get('gate_hashes') or {} if gate_bytes(state, a_)]
    gaps = state.get('spec_gaps', [])
    if gaps:
        w.add('spec', 'recorded specification gaps', gaps[:10])
    specs = [Path(p).read_text(encoding='utf-8') for p in o.get('spec') or []]
    sliced, slice_problem = keyed_slice(o, state, epoch)
    if sliced:
        specs.append(sliced)
        slice_problem = None
    for i, text in enumerate(specs):
        w.add('spec', f'slice {i}', text)
        made = contracts(text)
        if made:
            w.add('contracts', f'generated from slice {i}', made)

    # Class
    before = prior_pass(chosen, o.get('previous')) if chosen else None
    env = o.get('env')
    drifted = env and env[0] != env[1]
    if env:
        cite['Class'].append(w.add('environment', 'diff', dict(before=env[0], after=env[1])))
    allowed = [c for c in CLASSES
               if (before or not c.startswith('Regression'))
               and (drifted or c != 'Substrate Drift')
               and (specs or not c.startswith('Spec Hole'))]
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
    quiet = chosen and chosen['kind'] == 'held' \
        and record['State']['value'] in ('Dropped', 'Timed-Out-Unreconciled')
    if chosen and not value and not quiet:
        need.append('class')
    if shown and not quiet:
        need.append('admitted_defects')
    reply = {}
    if need:
        packet = dict(
            subject=dict(run=record['run_id'], epoch=epoch, revision=record['revision']),
            settled={k: record.get(k, {}).get('value') for k in FIELDS if k in record},
            witnesses=w.rows,
            spec_slice='given in the witnesses' if specs else
            (slice_problem or 'none') + '; Spec Hole is not offered',
            prior_verified_pass=bool(before),
            questions=dict(
                **({'class': dict(one_of=allowed + [OPEN], reply_fields=[
                    'contract_can_carry_it (first: false when the duty needs an operation, type or '
                    'field that the declared ports do not have)', 'value', 'why', 'rival', 'witnesses', 'spec_quote (Spec Hole only)',
                    'would_settle (when Open)'])} if 'class' in need else {}),
                **({'check_not_run': 'Only if the judge says a failed check was never run or could '
                    'not be judged at all, because the host, a tool or an input was missing: '
                    '{witness, quote, run_needed}, quote copied exactly from that witness. A judge '
                    'who reached a fail verdict is not this, even when a case could not be '
                    'written. Else null.'} if 'class' in need else {}),
                **({'admitted_defects': 'For each gate account, passed or failed, that shows the '
                    'gate changed a file it judged, and for each admitting gate that passed with a '
                    'duty unmet: [{witness, quote, defect, edited}], quote copied exactly from that '
                    'witness, edited true or false. Else [].'}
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
        elif label.startswith('Spec Hole') and not spec_quote(answer.get('spec_quote'), specs):
            problem = 'Spec Hole needs words quoted from the specification, and none matched'
        if label == 'Never-Built' and answer.get('contract_can_carry_it') is False and specs:
            label = 'Spec Hole (Undisclosed)'        # by definition: nothing could have built it
        unrun = unrun_check(reply.get('check_not_run'), w.rows, chosen['address'])
        if unrun:
            # A check that never ran witnesses no class, whatever class was offered.
            record['Class'] = dict(value=OPEN, by='code', why='the failed check never ran: '
                                   + unrun['quote'], would_settle=unrun['run_needed'])
            cite['Class'] += [unrun['witness']]
        elif problem:
            record['Class'] = dict(value=OPEN, why=problem, by='worker',
                                   would_settle=answer.get('would_settle'))
            if label not in (None, OPEN):
                record['refused'].append(dict(field='Class', claimed=label, why=problem))
        else:
            record['Class'] = dict(value=label, why=answer.get('why'), rival=answer.get('rival'),
                                   by='worker')
            if label.startswith('Spec Hole'):
                record['quoted'] = ' '.join(str(answer['spec_quote']).split())
            cite['Class'] += cited
    record.setdefault('Class', dict(value=OPEN, why='no diverging event to classify'))
    if record['State']['value'] in ('Dropped', 'Timed-Out-Unreconciled') \
            and (not chosen or chosen['kind'] == 'held'):
        record['Class'] = dict(value=OPEN, why='no artifact departed')

    # A worker's or report's "never built" opens a repair only where code can see the same.
    if record['Class']['value'] == 'Never-Built' and not (
            record.get('walk', {}).get('complete')
            and unbuilt(o.get('nodes') or {}, epoch, sliced)):
        record['Class']['advisory'] = True
        lines = [x for x in (sliced or '').splitlines() if epoch and epoch.lower() in x.lower()]
        record['quoted'] = ' '.join(' '.join(lines).split())[:600] or None

    # Approval point
    flagged, reported = [], []
    for item in reply.get('admitted_defects') or []:
        row_ = next((r for r in w.rows if r['id'] == item.get('witness')
                     and r['name'].startswith(('admitting gate ', 'failed gate '))), None)
        if row_ is None:                                  # the same notes under their other name
            notes = next((r['name'] for r in w.rows if r['id'] == item.get('witness')
                          and r['name'].startswith('judge notes ')), None)
            row_ = next((r for r in w.rows if notes and r['name'] == 'failed gate ' + notes[12:]), None)
        said = ' '.join(str(row_['fact']['judge_says']).split()) if row_ else ''
        quote = ' '.join(str(item.get('quote', '')).split())
        sound = row_ and len(quote) >= 12 and quote in said
        if sound and item.get('edited') and gate_bytes(state, row_['fact']['gate']) is None:
            reported.append(dict(gate=row_['fact']['gate'], status='reported, not verified',
                                 quote=quote, witness=row_['id']))
        if sound and row_['fact']['verdict'] != 'PASS':
            continue                                       # it admitted nothing
        if sound:
            flagged.append(dict(revision=record['revision'] or 'v1', gate=row_['fact']['gate'],
                                actor=row_['fact']['actor'], defect=item.get('defect'),
                                quote=quote, witness=row_['id']))
        else:
            record['refused'].append(dict(field='Approval Point', claimed=item,
                                          why='the quote is not in that gate record'))
    for failure in state.get('gate_failures', []):         # an older run's flag, no hashes
        a_ = failure['address']
        if failure.get('edited') and gate_bytes(state, a_) is None \
                and not any(r['gate'] == a_ for r in reported):
            reported.append(dict(gate=a_, status='reported, not verified'))
    if hashed or reported:
        record['gate_edits'] = hashed + reported
    merged = {}
    for f in flagged:                                      # one entry per gate
        if f['gate'] in merged:
            merged[f['gate']]['defect'] = f"{merged[f['gate']]['defect']} {f['defect']}"
        else:
            merged[f['gate']] = f
    flagged = list(merged.values())
    bad_gates = {f['gate'] for f in flagged} | {r['gate'] for r in reported}
    if record['First Divergence'].get('control') in bad_gates:
        clean = clean_control(state.get('accepted', {}), record['First Divergence']['value'],
                              bad_gates | {f['address'] for f in state.get('gate_failures', [])})
        record['refused'].append(dict(field='First Divergence',
                                      claimed=record['First Divergence']['control'],
                                      why='the control is itself ruled defective'))
        record['First Divergence']['control'] = clean
        if not clean:
            record['defective_controls'] = sorted(bad_gates)
            record['First Divergence'].update(
                value=OPEN, why='no clean control: every candidate is defective')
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
            why="reported, not verified: from the judge's own account")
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
    elif chosen and chosen['kind'] in ('gate failed', 'gate edited', 'held'):
        record['Approval Point'] = dict(value='none: stopped at ' + str(chosen['address'])
                                        + ', nothing admitted it')
        cite['Approval Point'] += cite['First Divergence'][:1]
    else:
        record['Approval Point'] = dict(value=OPEN, why='no gate or grant record shows what '
                                        'admitted this')

    # What changed between revisions, from the nodes and the repairs
    changes = dict(
        current=(state.get('current') or {}).get(epoch),
        repairs=[{k: c.get(k) for k in ('original_revision', 'returned')}
                 for c in (state.get('children') or {}).values() if c.get('owner') == epoch],
        nodes=[dict(step=n.get('step'), read=n.get('in'), wrote=n.get('out')) for n in path
               if {k.split('@')[0] for k in n.get('in', [])}
               & {k.split('@')[0] for k in n.get('out', [])}])
    if any(changes.values()):
        cite['Approval Point'].append(w.add('revisions', epoch or 'run', changes))

    # Claims to reopen: whatever stands on the faulted or flagged epochs
    edges = (o.get('manifest') or {}).get('crossings', [])
    accepted = state.get('accepted', {})
    bad = {epoch_of(lane_of(f['gate'])) for f in flagged}
    cards = (o.get('manifest') or {}).get('cards') or sorted(
        {scope_of(a)[1] for a in accepted if scope_of(a)[0] == 'card'}
        | {e[end] for e in edges for end in ('from', 'to')})
    stale, fed = reopened(bad | ({epoch} if epoch else set()), cards, edges, accepted)
    if chosen and chosen['address'] in accepted:
        stale.add(chosen['address'])
    record['dependent_claims_to_reopen'] = sorted(stale)
    record['dependent_epochs_waiting'] = sorted(fed)

    for f in FIELDS:
        record[f]['witnesses'] = sorted(set(cite[f]), key=lambda i: int(i[1:]))
        if record[f]['value'] != OPEN and not record[f]['witnesses']:
            record[f] = dict(value=OPEN, why='no witness', witnesses=[])
    record['witnesses'] = w.rows
    record['spec_slice'] = 'given' if specs else slice_problem or 'none'
    record['at'] = chosen and chosen['address']
    stopped = set(held) | {r.get('lane') for r in active.values()}
    record['live'] = not state.get('complete') and bool(stopped & ({lane} | set(record['also'])))
    return close(record, o.get('asked_before'))


def unrun_check(claim, rows, address):
    """The claim that a failed check never ran, if this step's own judge is quoted saying it."""
    if not isinstance(claim, dict):
        return None
    quote = ' '.join(str(claim.get('quote', '')).split())
    for row in rows:
        if row['id'] != claim.get('witness') \
                or row['name'] not in (f'judge notes {address}', f'failed gate {address}'):
            continue
        fact = row['fact']
        said = fact.get('judge_says') if isinstance(fact, dict) else fact
        if len(quote) >= 12 and quote in ' '.join(str(said).split()):
            run_needed = claim.get('run_needed') or 'the failed check, run where it can run'
            return dict(witness=row['id'], quote=quote, run_needed=str(run_needed))
    return None


def unbuilt(nodes, card, sliced):
    """Whether code can see that a duty keyed to this card was never built: the card has a
    keyed specification slice, its code was judged, and no step outside test design carries
    a file that test design did not."""
    mine = [n for n in nodes.values() if str(n.get('scope', '')).partition(':')[2] == card]
    design = [n for n in mine if '/Testgen/' in n['step']]
    build = [n for n in mine if '/Testgen/' not in n['step']]
    tests = {p for n in design for p in (n.get('paths') or {}).values()}
    return bool(sliced) and any(n.get('op') == 'megistus.code' for n in build) \
        and not any(p not in tests for n in build for p in (n.get('paths') or {}).values())


def missing(record, field):
    """(the witness that would close this field, who fetches it)."""
    if field == 'State':
        return 'a progress mark for the open ticket', 'host operator'
    if field == 'First Divergence' and record.get('defective_controls'):
        return ('a fresh gate, run read-only on an unchanged neighbouring suite, in place of '
                + ', '.join(record['defective_controls'][:5]), 'horus')
    if field == 'First Divergence':
        return 'an intact passing control and the receiving side\'s record', 'horus'
    if field == 'Approval Point':
        return 'the gate or grant record that admitted the change', 'horus'
    c = record['Class']
    if c.get('why') == 'no worker answered':
        return 'a read-only worker answer to the packet', 'host operator'
    if c.get('would_settle'):
        return str(c['would_settle']), 'horus'
    if record.get('spec_slice') != 'given':
        return 'the keyed specification slice (' + str(record.get('spec_slice')) + ')', 'horus'
    return 'an observation that separates the two closest classes', 'horus'


def close(record, asked_before=False):
    """The six judgments, both directions, the next action and who receives it."""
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
    nothing_made = record['State']['value'] in ('Dropped', 'Timed-Out-Unreconciled') \
        and label == OPEN and record['Class'].get('why') == 'no artifact departed'
    if nothing_made:                       # a worker that never answered is not a fault class
        fd = record['First Divergence']
        if fd['value'] == OPEN and record.get('at'):
            record['First Divergence'] = dict(value=record['at'], control=None,
                                              why='the step was sent and nothing came back',
                                              witnesses=record['State']['witnesses'])
        opened = [f for f in FIELDS if record[f]['value'] == OPEN]
        action, decisive = 'reconcile the ticket', []
        opened = [f for f in opened if f != 'Class']
        record['Class'] = dict(value=NO_FAULT, why='no artifact departed', witnesses=
                               record['State']['witnesses'])
        label = NO_FAULT
    needed = [dict(field=f, witness=w_, fetched_by=who)
              for f in decisive for w_, who in [missing(record, f)]] if not action else []
    record.update(open=opened, next_action=action, missing=needed)
    record['repair_allowed'] = action == 'reopen and repair' \
        and label.startswith(('Regression', 'Never-Built'))
    if record['next_action'] == 'wait':
        to = 'horus'
    elif record['next_action']:
        to = RECONCILE if label == NO_FAULT else RECIPIENTS[label.split(' (')[0]]
    elif needed and not asked_before:                      # fetch it, then ask once more
        record['next_action'], to = 'fetch witness', needed[0]['fetched_by']
    else:
        record['next_action'], to = 'owner decides', 'owner'
    record['recipient'] = to
    record['judgments'] = judge(record)
    if 'FAIL' in record['judgments'].values() or record['Class'].get('advisory'):
        record.update(repair_allowed=False, recipient='owner', next_action='owner decides')
    record['hold'] = dict(
        lifts='the step returns' if record['next_action'] == 'wait' else
        f"'{record['next_action']}' is done, or a newer ruling on the same step") \
        if record.get('live') and not record['repair_allowed'] else None
    return record


def judge(record):
    """Each judgment is a question this record can fail."""
    rows = {r['id']: r['kind'] for r in record['witnesses']}
    label, rival = record['Class']['value'], record['Class'].get('rival')
    fd = record['First Divergence']
    held = [f for f in FIELDS if record[f]['value'] != OPEN]
    passed = dict(
        necessity=all(set(record[f]['witnesses']) <= set(rows) and record[f]['witnesses']
                      for f in held),
        sufficiency=bool(record['next_action'] and record['recipient']),
        discrimination=label in (OPEN, NO_FAULT) or bool(rival) and rival != label,
        composition=not (label.startswith('Regression') and 'prior' not in rows.values())
        and not (record['State']['value'] == 'Running' and record['repair_allowed']),
        reconstruction=fd['value'] == OPEN or label == NO_FAULT or bool(fd.get('control'))
        and fd.get('control') != fd['value'],
        closure=all(f in {m['field'] for m in record['missing']} for f in record['open']
                    if f in DECISIVE and record['next_action'] != 'wait')
        and not (record['repair_allowed'] and set(record['open']) & set(DECISIVE)))
    return {k: 'PASS' if passed[k] else 'FAIL' for k in JUDGMENTS}


def block(rulings):
    """The audit section of the central report."""
    lines = []
    for r in rulings:
        if 'called_because' not in r:                     # an owner's decision, not a ruling
            lines += ['', f"## Owner decision: {r.get('subject')}: repair "
                      f"{'allowed' if r.get('repair_allowed') else 'refused'}. {r.get('decided', '')}"]
            continue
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
        for e in r.get('gate_edits', []):
            lines.append(f"\nGate edit, {e['status']}: {e['gate']}")
        for m in r.get('missing', []):
            lines.append(f"\nMissing for {m['field']}: {m['witness']} (fetched by {m['fetched_by']})")
        if r.get('quoted'):
            lines.append(f"\nQuoted from the specification: {r['quoted']}")
        lines += ['', f"Next action: {r['next_action']}, for {r['recipient']}. "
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
        for path in sorted(Path(args.replies).glob('*.json')):
            if path.name not in done and path.stem.isdigit():     # earlier skips count too
                unconsumed.append(path.stem)
                body = load(path)
                if isinstance(body, dict) and body.get('ticket'):
                    returned.append(body['ticket'])
    out, session = Path(args.out), Path(args.session) if args.session else None
    earlier = sorted(out.glob('history/report-*.json'), key=lambda p: p.stat().st_mtime)
    report_ = args.report or (out/'report.json' if (out/'report.json').is_file() else None)
    previous = args.previous or (earlier[-1] if earlier else None)
    return dict(nodes=read_nodes(session, state),
                registry=registry(session) if session else None, state=state, gate_notes=load(args.gate_notes), report=load(report_), previous=load(previous),
                manifest=load(args.manifest), subject=args.subject,
                beats=load(args.heartbeat) or {}, now=args.now or time.time(), budget=args.budget,
                returned=returned, unconsumed=unconsumed,
                env=[load(p) for p in args.env] if args.env else None,
                doctrine=args.doctrine, spec=args.spec, slices=args.slices, asked=args.asked,
                asked_before=args.asked_before,
                reply=load(args.reply), canaries=load(args.canaries) if args.canaries else None,
                changed=args.changed, modules=args.modules)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--out', required=True)
    for name in ('--session', '--report', '--previous', '--manifest', '--subject', '--heartbeat',
                 '--replies', '--consumed', '--doctrine', '--asked', '--ask', '--reply',
                 '--packet', '--canaries', '--gate-notes', '--slices'):
        p.add_argument(name)
    p.add_argument('--asked-before', action='store_true')
    p.add_argument('--all', action='store_true', help='one ruling for each distinct stall')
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
    if args.all and o['state'] and stalls(o['state']):
        found = []
        for lanes in stalls(o['state']).values():
            r = audit(dict(o, subject=lanes[0], also=lanes[1:]), ask if args.ask else None, hashing)
            publish(r, args.out)
            found.append(dict(subject=r['subject'], also=r['also'], recipient=r['recipient'],
                              next_action=r['next_action'], open=r['open']))
        print(json.dumps(dict(rulings=found, stopped=sum(1 + len(r['also']) for r in found))))
        return 4 if any(r['open'] for r in found) else 0
    record = audit(o, ask if args.ask else None, hashing)
    if record is None:
        print(json.dumps(dict(audit=None, model_calls=0, why='nothing stopped, nothing edited, '
                              'nothing left red and nobody asked')))
        return 0
    if args.packet:
        Path(args.packet).parent.mkdir(parents=True, exist_ok=True)
        Path(args.packet).write_text(json.dumps(o.get('packet'), indent=1, default=str))
        if o.get('packet') and o['reply'] is None and not args.ask:
            print(json.dumps(dict(packet=args.packet)))
            return 0
    path = publish(record, args.out)
    print(json.dumps(dict(record=str(path), **{f: record[f]['value'] for f in FIELDS
                                               if f != 'Approval Point'},
                          next_action=record['next_action'], recipient=record['recipient'],
                          open=record['open'],
                          model_calls=record['model_calls'])))
    return 0 if record['next_action'] == 'wait' or not set(record['open']) & set(DECISIVE) else 4


if __name__ == '__main__':
    sys.exit(main())
