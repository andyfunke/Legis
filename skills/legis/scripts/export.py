"""Export a run's ledger and Canary matrix from its session folder. Read-only on the run.

usage: export.py PACKAGE SESSION OUT_DIR
Writes OUT_DIR/ledger.json (one row per call, with the keys each step held), canary.json
(expected against actual reads) and summary.json.
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path


def export(package, session, out):
    session, out = Path(session), Path(out)
    state = json.loads((session/'CanaryBox.json').read_text())
    patrons = Path(package)/'references/patrons'
    path = (patrons if patrons.is_dir() else Path(package))/'canary/scripts/canary.py'
    scope = {'__file__': str(path), '__name__': 'canary_export'}
    exec(compile(path.read_bytes(), str(path), 'exec'), scope)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as scratch:
        copy = Path(scratch)/'session'
        shutil.copytree(session, copy)
        canary = scope['Canary'](copy, state['identity']['authority'],
                                 state['identity']['execution'])
        matrix = canary.matrix()
    summary = dict(identity=state['identity'], complete=state['complete'],
                   spend=state['spend'], accepted=len(state['accepted']),
                   held=sorted(state['deferred']), findings=state['findings'])
    ledger = [dict(row, keys=json.loads((session/'refs'/row['keys']).read_text()))
              if row.get('keys') else row for row in state['ledger']]
    for name, value in (('ledger', ledger), ('canary', matrix), ('summary', summary)):
        (out/f'{name}.json').write_text(json.dumps(value, indent=1, sort_keys=True, default=str))
    return summary


if __name__ == '__main__':
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    print(json.dumps(export(*sys.argv[1:]), default=str)[:500])
