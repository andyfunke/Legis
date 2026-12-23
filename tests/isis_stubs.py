"""Stand-ins for the host and the workers of an Isis run. No model is called."""
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import threading
from pathlib import Path

# Horus scripts: HORUS_SCRIPTS, else a sibling checkout named horus next to this repository.
HORUS = Path(os.environ.get('HORUS_SCRIPTS') or Path(__file__).resolve().parents[2] / 'horus/skills/horus/scripts') / 'isis_host.py'
FIXTURE = Path(__file__).resolve().parent / 'fixtures/tasks'


def mixin():
    spec = importlib.util.spec_from_file_location('isis_host_for_tests', HORUS)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


class Host:
    """The smallest host the mixin needs: a state dict, a value store and a node store."""
    def __new__(cls):
        base = mixin().IsisHost

        class Tiny(base):
            def __init__(self):
                self.state = dict(ast={}, mail=[])
                self.lock = threading.RLock()
                self.values, self.nodes_out = {}, {}

            def put(self, address, value):
                raw = json.dumps(value, sort_keys=True)
                digest = hashlib.sha256(raw.encode()).hexdigest()
                self.values[digest] = raw
                return dict(address=address, sha256=digest)

            def read(self, reference):
                return json.loads(self.values[reference['sha256']])

            def value_key(self, name, value):
                return f"{name}@{hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()}"

            def node_put(self, node):
                raw = json.dumps(node, sort_keys=True, default=str)
                ref = f"{node['step']}@{hashlib.sha256(raw.encode()).hexdigest()}"
                self.nodes_out[ref] = node
                return ref

            def save(self):
                pass

        return Tiny()


def git(path, *args):
    return subprocess.run(['git', '-C', str(path), *args], check=True, capture_output=True, text=True).stdout.strip()


def make_repo(root, remote=True):
    repo = Path(root) / 'repo'
    shutil.copytree(FIXTURE, repo, ignore=shutil.ignore_patterns('__pycache__', 'oracle_refs.py'))
    subprocess.run(['git', 'init', '-q', '-b', 'main', str(repo)], check=True)
    git(repo, 'config', 'user.name', 't')
    git(repo, 'config', 'user.email', 't@x')
    git(repo, 'add', '-A')
    git(repo, 'commit', '-q', '-m', 'base')
    if remote:
        bare = Path(root) / 'remote.git'
        subprocess.run(['git', 'init', '-q', '--bare', str(bare)], check=True)
        git(repo, 'remote', 'add', 'origin', str(bare))
    return repo, git(repo, 'rev-parse', 'HEAD')
