#!/usr/bin/env python3
"""The deadman's switch between the two Testgens, one scope at a time. Plain code: no model, no timer,
no round count. The trigger is only what a Testgen reports.

Mechanical Testgen (mechanical.py) goes first for every scope that has Jacquard rows. The English
Testgen (testgen.py, Hecate's sentences) takes over only what the mechanical one did not finish, and
only when it gives a sign of trouble: an error, a cut, an open item or a turned-back test. The tests it
finished are kept. A scope with no rows goes straight to English. If English fails too, the scope is
held by name. The receipt says which Testgen wrote each test and why it switched.

    resolve(rows, mechanical, english=None) -> {'route', 'missing', 'kept', 'writers', 'why'}
      rows        True when the scope has Jacquard rows
      mechanical  None, or {'error', 'cases', 'cut', 'rejected', 'kept'} as mechanical.py reports it
                  ('same' names the wrong versions no kind of state tells apart: closed, and passed on by name)
      english     None when English did not run, else {'error', 'kept'} as testgen.py reports it, and
                  'unclosed': {row: survivors} from `mechanical.py closes`, when its tests let a survivor through.
                  Such a row stays open and holds the scope; everything finished is kept
"""


def _names(value):
    return sorted(set(value or ()))


def resolve(rows, mechanical=None, english=None, enabled=True):
    """enabled=False is the Constellation-only method: English alone, exactly as without this switch."""
    mech = dict(mechanical or {})
    kept = _names(mech.get('kept')) if enabled else []
    writers = {name: 'mechanical' for name in kept}
    if not enabled:
        return _english(english, [], 'mechanical Testgen turned off', writers, [])
    if not rows:
        return _english(english, [], 'no Jacquard rows for this scope', writers, [])
    if mechanical is None or mech.get('error'):
        why = 'mechanical Testgen gave no answer' if mechanical is None else \
            'mechanical Testgen failed: ' + str(mech['error'])
        return _english(english, [], why, writers, [])
    open_items = _names(list(mech.get('cut') or ()) + list(mech.get('rejected') or ()))
    if open_items:
        return _english(english, open_items, f'mechanical Testgen left {len(open_items)} open', writers, kept)
    if not mech.get('cases'):
        return _english(english, [], 'mechanical Testgen found no case', writers, [])
    return dict(route='mechanical', missing=[], kept=kept, writers=writers, why='no sign of trouble')


def _english(english, missing, why, writers, kept):
    """English takes the missing items only; a missing set of 'all' is written as []. If English
    fails, the scope is held by name."""
    if english is None:
        return dict(route='english', missing=missing or 'all', kept=kept, writers=writers, why=why)
    if english.get('error'):
        return dict(route='held', missing=missing or 'all', kept=kept, writers=writers,
                    why=f'{why}; English Testgen also failed: {english["error"]}')
    for name in _names(english.get('kept')):
        writers.setdefault(name, 'english')
    if english.get('unclosed'):
        still = _names(english['unclosed'])
        return dict(route='held', missing=still, kept=kept, writers=writers,
                    why=f"{why}; the English tests still let a survivor of {', '.join(still)} through")
    return dict(route='english', missing=missing or 'all', kept=kept, writers=writers, why=why)


if __name__ == '__main__':
    import json, sys
    print(json.dumps(resolve(**json.loads(sys.stdin.read())), indent=1, sort_keys=True))
