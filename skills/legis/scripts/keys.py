"""The one resolver for spec pieces, Patron doctrine and Legis scripts.

Keys follow Supergit (supergit/scripts/supergit/hashing.py, loaded from the pinned Patron, not
reimplemented): a stable key names an item, the revision is the SHA-256 of its content, and a
reference is key@revision. A reference whose content no longer matches is refused.

usage: keys.py resolve STORE KEY@REVISION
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


if __name__ == '__main__':
    if len(sys.argv) != 4 or sys.argv[1] != 'resolve':
        raise SystemExit(__doc__)
    sys.stdout.write(Store(sys.argv[2]).get(sys.argv[3]))
