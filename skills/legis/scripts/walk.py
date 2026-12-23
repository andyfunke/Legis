"""Walk a run's AST from an output back to the specification.

usage: walk.py SESSION HASH_OR_KEY@HASH

SESSION is the folder Horus keeps (nodes are in SESSION/ast). Every node on the way must resolve;
a missing one names the step it belonged to. Exit 0 when every path reaches the spec node, 1 when
one breaks.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import keys                                                           # noqa: E402


def nodes(store):
    """ref -> node, for every node in the store."""
    found = {}
    for path in sorted((store.root/'objects').iterdir()):
        try:
            text = path.read_text(encoding='utf-8')
            node = json.loads(text)
        except (ValueError, OSError):
            continue
        if isinstance(node, dict) and node.get('sg') == 'node' and store.revision(text) == path.name:
            found[path.name] = node
    return found


def walk(session, wanted, hashing=None):
    """(steps reached, breaks). Each node's parents are named by reference and followed."""
    store = keys.Store(Path(session)/'ast', hashing)
    every = nodes(store)
    start = [n for n in every.values()
             if any(o == wanted or o.split('@')[1] == wanted for o in n['out'])]
    if not start:
        return [], [f'no node records {wanted}']
    # A gate repeats the revision it read: begin at the step that made it, else at any that has it.
    made = [n for n in start if any(o not in n['in'] and (o == wanted or o.endswith('@' + wanted))
                                    for o in n['out'])]
    queue, reached, seen, breaks = [(made or start)[0]], [], set(), []
    spec = False
    while queue:
        node = queue.pop(0)
        if node['step'] in seen:
            continue
        seen.add(node['step'])
        reached.append(node)
        spec = spec or node['op'] == 'spec'
        for parent in node['from']:
            if not parent['node']:
                breaks.append(f"step {parent['step']} recorded no node")
                continue
            try:
                queue.append(json.loads(store.get(parent['node'])))
            except LookupError:
                breaks.append(f"the node of step {parent['step']} is missing or changed")
    if not spec and not breaks:
        breaks.append('the walk ends before the spec node')
    return reached, breaks


def main(argv):
    if len(argv) != 2:
        raise SystemExit(__doc__)
    reached, breaks = walk(*argv)
    for node in reached:
        print(f"{node['step']}  {node['op']}  {node['status']}")
    for line in breaks:
        print('BREAK: ' + line)
    return 1 if breaks else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
