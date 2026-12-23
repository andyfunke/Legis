"""Fetch every Patron a lock names, at its commit, and verify each file's hash.

usage: fetch.py LOCK.json PACKAGE_DIR [--mirror DIR]
Writes PACKAGE_DIR/<path> for each file. --mirror is a folder of local clones named by
repository, used instead of GitHub. A private repository needs the caller's own git access.
Exit 1 on any fetch failure or hash mismatch; nothing should run from that package.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path


def fetch(lock, package, mirror=None):
    problems, package = [], Path(package).resolve()
    with tempfile.TemporaryDirectory() as scratch:
        for name, module in json.loads(Path(lock).read_text())['skills'].items():
            for relative, item in module['files'].items():
                # A file may come from another repository than the rest of its Patron.
                url = item.get('repo') or module['repo']
                if '/' not in url:
                    url = module['repo'].rsplit('/', 1)[0] + '/' + url
                url = url if '://' in url else f'https://github.com/{url}'
                repo = url.rstrip('/').rsplit('/', 1)[1]
                clone = Path(mirror)/repo if mirror else Path(scratch)/repo

                def git(*args, clone=clone):
                    return subprocess.run(['git', '-C', str(clone), *args], capture_output=True)

                if not mirror and not clone.exists():
                    subprocess.run(['git', 'init', '-q', str(clone)], check=True)
                    git('remote', 'add', 'origin', url)
                commit = item.get('git_commit') or item.get('commit') or module['commit']
                if not mirror and git('cat-file', '-e', commit).returncode:
                    git('fetch', '-q', '--depth', '1', 'origin', commit)
                source = item.get('repository_path') or item.get('source_path')
                got = git('show', f'{commit}:{source}')
                if got.returncode or hashlib.sha256(got.stdout).hexdigest() != item['sha256']:
                    problems.append(f'{name}/{relative}: not the locked bytes at {commit[:12]}')
                    continue
                target = (package/item.get('path', f'references/patrons/{name}/{relative}')).resolve()
                if package not in target.parents:
                    problems.append(f'{name}/{relative}: path outside the package')
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(got.stdout)
    return problems


if __name__ == '__main__':
    args = sys.argv[1:]
    mirror = args.pop(args.index('--mirror') + 1) if '--mirror' in args else None
    args = [a for a in args if a != '--mirror']
    if len(args) != 2:
        raise SystemExit(__doc__)
    found = fetch(*args, mirror=mirror)
    print('\n'.join(found) if found else 'every locked file verified')
    sys.exit(1 if found else 0)
