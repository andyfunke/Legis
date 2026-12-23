"""A file queue between a run and whoever launches its workers.

The host callable calls ask(); a supervisor serves the queue with the command line. One
request is one fresh worker, which gets the request text and writes its JSON reply to the
path the request names.

usage: work_queue.py QUEUE list [LIMIT]            claim pending requests and print them
       work_queue.py QUEUE finish ID[:TOKENS] ...  hand the workers' replies back
"""
import json
import sys
import threading
import time
from pathlib import Path

LOCK = threading.Lock()


def folders(queue):
    root = Path(queue)
    for name in ('pending', 'taken', 'work', 'done'):
        (root/name).mkdir(parents=True, exist_ok=True)
    return root


def ask(queue, text, meta, poll=1.0, deadline=900):
    """Post one request and wait for its reply."""
    root = folders(queue)
    with LOCK:
        number = f'{len(list((root/"pending").glob("*.json"))) + 1:04d}'
        (root/'pending'/f'{number}.md').write_text(
            f'{text}\n\nWrite your reply (one JSON object, nothing else) to '
            f'{root.resolve()/"work"/(number + ".json")}')
        (root/'pending'/f'{number}.json').write_text(json.dumps(meta))
    done, end = root/'done'/f'{number}.json', time.monotonic() + deadline
    while not done.exists():
        if time.monotonic() > end:
            raise TimeoutError(f'request {number} was not served')
        time.sleep(poll)
    return json.loads(done.read_text())


def claim(queue, limit=20):
    root, claimed = folders(queue), []
    for path in sorted((root/'pending').glob('*.json')):
        number = path.stem
        if len(claimed) < limit and not (root/'taken'/number).exists():
            (root/'taken'/number).write_text('')
            claimed.append(dict(id=number, request=str((root/'pending'/f'{number}.md').resolve()),
                                **json.loads(path.read_text())))
    return claimed


def finish(queue, number, tokens=None):
    root = folders(queue)
    try:
        reply = json.loads((root/'work'/f'{number}.json').read_text())
        assert isinstance(reply, dict)
    except (OSError, ValueError, AssertionError) as error:
        reply = dict(_error=f'worker reply missing or invalid: {error}'[:200])
    if tokens is not None:
        reply['_tokens'] = tokens
    (root/'done'/f'{number}.json').write_text(json.dumps(reply))
    return reply


if __name__ == '__main__':
    args = sys.argv[1:]
    if len(args) >= 2 and args[1] == 'list':
        for row in claim(args[0], int(args[2]) if len(args) > 2 else 20):
            print(json.dumps(row))
    elif len(args) >= 3 and args[1] == 'finish':
        for item in args[2:]:
            number, _, tokens = item.partition(':')
            finish(args[0], number, int(tokens) if tokens.isdigit() else None)
            print(number, 'done')
    else:
        raise SystemExit(__doc__)
