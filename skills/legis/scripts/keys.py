"""The one resolver for spec pieces, Patron doctrine and Legis scripts.

Keys follow Supergit (supergit/scripts/supergit/hashing.py, loaded from the pinned Patron, not
reimplemented): a key says where an item sits in the tree, the revision is the SHA-256 of its
content, and a reference is key@revision. A reference whose content no longer matches is refused.

usage: keys.py resolve STORE KEY@REVISION    print one piece
       keys.py run NAME [args ...]           run a listed script, refused if it changed
       keys.py index                         rewrite index.json after editing a script
"""
import importlib.util
import json
import os
import re
import sys
import threading
from pathlib import Path


def supergit(path=None):
    """Supergit's own hashing module: $SUPERGIT, or the sibling Patron in a materialized package."""
    path = Path(path or os.environ.get('SUPERGIT')
                or Path(__file__).resolve().parents[2]/'supergit/scripts/supergit/hashing.py')
    if not path.is_file():
        raise LookupError(f'Supergit hashing not found at {path}')
    spec = importlib.util.spec_from_file_location('supergit_hashing', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def slug(text):
    return re.sub(r'[^a-z0-9_.]+', '-', text.lower()).strip('-.') or 'unnamed'


class Store:
    """Content by revision, and names.jsonl, the one table of the names behind the keys."""

    def __init__(self, directory, hashing=None):
        self.root = Path(directory)
        self.hashing = hashing or supergit()
        (self.root/'objects').mkdir(parents=True, exist_ok=True)
        self.table, self.lock = self.root/'names.jsonl', threading.Lock()
        lines = self.table.read_text(encoding='utf-8').splitlines() if self.table.is_file() else []
        self.names = self.hashing.Names(map(json.loads, lines))

    def top(self, namespace):
        return self.hashing.top(namespace)

    def place(self, parent, kind, name):
        """The key of a named child, given the next number there if it is new."""
        with self.lock:
            known = (parent, kind, name) in self.names
            return self.names.place(parent, kind, name) if known else \
                self.write(self.names.place(parent, kind, name), name)

    def write(self, key, name):
        with self.table.open('a', encoding='utf-8', newline='\n') as handle:
            handle.write(json.dumps([key, name]) + '\n')
        return key

    def learn(self, key, name):
        """Name a key that was numbered elsewhere, as flow.py numbers the markers in a file."""
        at = self.hashing.position(key)
        with self.lock:
            taken = self.names.get((at['parent'], at['kind'], name))
            if taken not in (None, key):                       # two of one name under one parent
                name = f"{name} {at['number']}"
                taken = self.names.get((at['parent'], at['kind'], name))
            if taken != key:
                self.write(self.names.learn(key, name), name)

    def revision(self, text):
        return self.hashing.revision(dict(text=text))

    def put(self, key, text):
        revision = self.revision(text)
        (self.root/'objects'/revision).write_text(text, encoding='utf-8', newline='')
        return f'{key}@{revision}'

    def get(self, reference):
        _, _, revision = reference.partition('@')
        if not re.fullmatch(r'[0-9a-f]{64}', revision):
            raise LookupError(f'not a key@revision reference: {reference}')
        path = self.root/'objects'/revision
        if not path.is_file():
            raise LookupError(f'unresolved reference {reference}')
        text = path.read_bytes().decode('utf-8')
        if self.revision(text) != revision:
            raise LookupError(f'content changed under {reference}')
        return text


SCRIPTS = Path(__file__).resolve().parent


def script_index(hashing=None):
    """name -> key@revision for every script, from the files as they are now. A script keeps the
    number it has in index.json, and a new one takes the next."""
    hashing = hashing or supergit()
    recorded = json.loads((SCRIPTS/'index.json').read_text())
    names = hashing.Names((r.split('@')[0], n) for n, r in recorded.items())
    return {p.name: names.place(hashing.top('legis'), 'file', p.name) + '@'
            + hashing.revision(dict(text=p.read_bytes().decode('utf-8')))
            for p in sorted(SCRIPTS.iterdir()) if p.suffix in ('.py', '.mjs')}


def script(name, scripts=None, hashing=None):
    """(reference, path) of a script, refused unless it matches the recorded index."""
    folder = Path(scripts or SCRIPTS)
    recorded = json.loads((folder/'index.json').read_text())
    if name not in recorded:
        raise LookupError(f'unlisted script {name}')
    hashing = hashing or supergit()
    path = folder/name
    revision = hashing.revision(dict(text=path.read_bytes().decode('utf-8')))
    if recorded[name].split('@')[1] != revision:
        raise LookupError(f'{name} changed without a new key')
    return recorded[name], path


if __name__ == '__main__':
    command, args = (sys.argv[1:2] or [''])[0], sys.argv[2:]
    if command == 'resolve' and len(args) == 2:
        sys.stdout.write(Store(args[0]).get(args[1]))
    elif command == 'index' and not args:
        (SCRIPTS/'index.json').write_text(json.dumps(script_index(), indent=2) + '\n')
    elif command == 'run' and args:
        reference, path = script(args[0])
        print(f'running {reference}', file=sys.stderr)
        os.execvp('node' if path.suffix == '.mjs' else sys.executable,
                  ['node' if path.suffix == '.mjs' else sys.executable, str(path), *args[1:]])
    else:
        raise SystemExit(__doc__)
