"""Export a run's ledger from its session folder. Read-only on the run.

usage: export.py SESSION OUT_DIR
Writes OUT_DIR/ledger.json (one row per call, with the keys each step held) and summary.json.
"""
import json
import sys
from pathlib import Path


def export(session, out):
    session, out = Path(session), Path(out)
    state = json.loads((session/'run.json').read_text())
    out.mkdir(parents=True, exist_ok=True)
    summary = dict(identity=state['identity'], complete=state['complete'],
                   spend=state['spend'], accepted=len(state['accepted']),
                   held=sorted(state['deferred']), findings=state['findings'])
    ledger = [dict(row, keys=json.loads((session/'refs'/row['keys']).read_text()))
              if row.get('keys') else row for row in state['ledger']]
    for name, value in (('ledger', ledger), ('summary', summary)):
        (out/f'{name}.json').write_text(json.dumps(value, indent=1, sort_keys=True, default=str))
    return summary


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    print(json.dumps(export(*sys.argv[1:]), default=str)[:500])
