"""The one resolver for spec pieces, Patron doctrine and Legis scripts.

Keys follow Supergit (supergit/scripts/supergit/hashing.py, loaded from the pinned Patron, not
reimplemented): a stable key names an item, the revision is the SHA-256 of its content, and a
reference is key@revision. A reference whose content no longer matches is refused.

usage: keys.py resolve STORE KEY@REVISION    print one piece
       keys.py run NAME [args ...]           run a listed script, refused if it changed
       keys.py index                         rewrite index.json after editing a script
"""
import importlib.util
import json
import os
import re
import sys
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
    """Content by revision, plus the revision each key currently has."""

    def __init__(self, directory, hashing=None):
        self.root = Path(directory)
        self.hashing = hashing or supergit()
        (self.root/'objects').mkdir(parents=True, exist_ok=True)

    def revision(self, text):
        return self.hashing.revision(dict(text=text))

    def put(self, namespace, kind, name, text):
        key = self.hashing.mint(namespace, kind, name)['key']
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
    """name -> key@revision for every script, from the files as they are now."""
    hashing = hashing or supergit()
    return {p.name: hashing.mint('legis', 'script', slug(p.name))['key'] + '@'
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
