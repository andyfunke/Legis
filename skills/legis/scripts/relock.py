"""Rewrite the version locks after Legis or Horus changed. Reads committed bytes only.

usage: relock.py horus HORUS_CLONE --legis LEGIS_CLONE [--also NAME=CLONE ...]
       relock.py chiron CHIRON_CLONE --legis LEGIS_CLONE --horus HORUS_CLONE --package OLD_PACKAGE
                 [--also NAME=CLONE ...]
--also names any other Patron whose own files changed, such as trismegistus=../trismegistus, and Archimedes and
the engines, which stand at the top of their repositories: archimedes, testgen, codegen, oraclecompiler.
OLD_PACKAGE is what fetch.py wrote from the lock as it was. It is updated in place to the new lock, so
it can be tested at once; give a scratch copy. Unchanged documents come from it.
Each Patron is pinned at the clone's HEAD. `horus` rewrites Horus's pin-lock.json for Legis; commit
that before `chiron`. `chiron` copies skills/horus from the Horus commit and rewrites the lock,
the compendium index, the universe template (with the hashes of the rail and the doctrine
index) and pantheon.json. A new script of Legis
or Horus is added. A Patron no longer in pantheon.json leaves the other files too. Commit order: Legis, horus, chiron-constellation.
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

REF = 'skills/chiron-constellation/references'
SCRIPTS = 'skills/legis/scripts'
ENGINES = dict(archimedes='andyfunke/archimedes', testgen='andyfunke/testgen', codegen='andyfunke/codegen',
               oraclecompiler='andyfunke/oracle-compiler')     # the whole repository is the part, without its tests


def git(clone, *args):
    return subprocess.run(['git', '-C', str(clone), *args], capture_output=True, check=True).stdout


def head(clone):
    return git(clone, 'rev-parse', 'HEAD').decode().strip()


def facts(data):
    return dict(sha256=hashlib.sha256(data).hexdigest(), bytes=len(data),
                git_blob=hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest())


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, value):
    Path(path).write_bytes((json.dumps(value, indent=2) + '\n').encode())


def scripts(clone, commit, folder=SCRIPTS):
    listed = git(clone, 'ls-tree', '--name-only', commit, folder + '/').decode().split()
    return [p for p in listed if p.endswith(('.py', '.mjs', '.json', '.md'))]


def pin_horus(horus, legis, also=()):
    path = Path(horus)/'skills/horus/pin-lock.json'
    lock, commit = read(path), head(legis)
    module = lock['skills']['legis']
    module['commit'] = commit
    listed = scripts(legis, commit)
    for name in [n for n, i in module['files'].items() if i['source_path'].startswith(SCRIPTS + '/')
                 and i['source_path'] not in listed]:
        del module['files'][name]                              # a script that was removed
    for source in listed:
        name = source[len('skills/legis/'):]
        module['files'].setdefault(name, dict(repo='Legis', source_path=source))
    for item in module['files'].values():
        item.update(facts(git(legis, 'show', f"{commit}:{item['source_path']}")), git_commit=commit)
    for name, clone in dict(also).items():
        if name not in lock['skills']:
            continue
        commit = lock['skills'][name]['commit'] = head(clone)
        for module in lock['skills'].values():                 # and where another Patron carries it
            for item in module['files'].values():
                if item['repo'] == name:
                    item.update(facts(git(clone, 'show', f"{commit}:{item['source_path']}")),
                                git_commit=commit)
    write(path, lock)


def pin_chiron(chiron, legis, horus, also=()):
    chiron, ref = Path(chiron), Path(chiron)/REF
    clones = dict(legis=legis, horus=horus, **dict(also))
    commits = {name: head(clone) for name, clone in clones.items()}
    listed = git(horus, 'ls-tree', '-r', '--name-only', commits['horus'], 'skills/horus/').decode().split()
    for path in (chiron/'skills/horus').rglob('*'):
        if path.is_file() and path.relative_to(chiron).as_posix() not in listed:
            path.unlink()                                      # a file that was removed
    for source in listed:
        target = chiron/source
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(git(horus, 'show', f"{commits['horus']}:{source}"))

    lock = read(ref/'constellation-lock.json')
    index = read(ref/'compendium-index.json')
    template = read(ref/'universe-template.json')
    pantheon = read(chiron/'pantheon.json')
    for name, clone in clones.items():
        if name in ENGINES and name not in lock['skills']:     # the first time it is named
            at = dict(repo=ENGINES[name], commit=commits[name], entry=f'references/patrons/{name}/README.md')
            lock['skills'][name] = dict(at, files={})
            index['modules'][name] = dict(at, documents={}, objects={})
            template['bindings'][name] = dict(module=name, kind='object', **at, entry_sha256=None, host_binding=None,
                                              status='unbound', receipt=None)
            pantheon['skills'][name] = dict(repo=at['repo'], commit=at['commit'])
            lock['objects'].append(name)
    contents = {}
    for name in [n for n in lock['skills'] if n not in pantheon['skills']]:   # a Patron that was removed
        for table in (lock['skills'], index['modules'], template['bindings']):
            table.pop(name, None)

    def keep(name, relative, item, data):
        contents[item['sha256']] = data
        target = Path(PACKAGE)/item['path']                    # the scratch package follows the lock
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        if item['path'] == template['bindings'][name]['entry']:
            template['bindings'][name]['entry_sha256'] = item['sha256']
        document = relative.endswith(('.md', '.json', '.tsv'))
        table = index['modules'][name]['documents' if document else 'objects']
        table[relative] = dict(path=item['path'], block=item['sha256'],
                               source=item['repository_path']) if document else dict(
            sha256=item['sha256'], path=item['path'], source=item['repository_path'])

    own = {name: module['repo'] for name, module in lock['skills'].items()}
    for name in lock['skills']:
        # A module moves when its own clone does, or that of a Patron whose files it carries.
        source = {own[n]: n for n in clones if own[n] != own[name] and n == own[n].split('/')[1]}
        for relative, item in lock['skills'][name]['files'].items():
            if item.get('repo', own[name]) in source:
                carried = source[item['repo']]
                data = git(clones[carried], 'show', f"{commits[carried]}:{item['repository_path']}")
                item.update(facts(data), commit=commits[carried])
                keep(name, relative, item, data)
    for name, clone in clones.items():
        commit, module = commits[name], lock['skills'][name]
        module['commit'] = index['modules'][name]['commit'] = commit
        template['bindings'][name]['commit'] = pantheon['skills'][name]['commit'] = commit
        there = git(clone, 'ls-tree', '-r', '--name-only', commit).decode().split('\n')
        for relative in [r for r, i in module['files'].items() if i['repository_path'] not in there
                         and i.get('repo', module['repo']) == module['repo']]:
            del module['files'][relative]                      # a file that was removed
            for table in index['modules'][name].values():
                if isinstance(table, dict):
                    table.pop(relative, None)
        if name in ('legis', 'horus'):
            for source in scripts(clone, commit, f'skills/{name}/scripts'):
                relative = source[len(f'skills/{name}/'):]
                module['files'].setdefault(relative, dict(
                    path=f'references/patrons/{name}/{relative}', repository_path=source))
        if name in ENGINES:
            for source in there:
                if source and not source.startswith(('tests/', '.')):
                    module['files'].setdefault(source, dict(path=f'references/patrons/{name}/{source}', repository_path=source))
        for relative, item in module['files'].items():
            if item.get('commit') or item.get('repo', module['repo']) != module['repo']:
                continue                                       # another Patron's file, pinned there
            data = git(clone, 'show', f"{commit}:{item['repository_path']}")
            item.update(facts(data))
            keep(name, relative, item, data)

    # The compendium is every document once, in lock order, exactly as dispatch.verify rebuilds it.
    install = (ref/'INSTALL.md').read_text().split('```text\n')[1].split('```')[0]
    body = bytearray(install.encode() + b'\n')
    old, blocks = index['blocks'], {}
    for name, module in lock['skills'].items():
        for relative, item in module['files'].items():
            sha = item['sha256']
            if not relative.endswith(('.md', '.json', '.tsv')) or sha in blocks:
                continue
            data = contents.get(sha)
            if data is None:                                  # unchanged module: from its clone
                data = (Path(PACKAGE)/item['path']).read_bytes()
            repo, commit = item.get('repo', module['repo']), item.get('commit', module['commit'])
            body.extend((f"\n\n## {name} / {relative}\nSource: {repo}@{commit} "
                         f"{item['repository_path']}\nSHA256: {sha}\n"
                         "Exact literal begins:\n\n").encode())
            blocks[sha] = dict(old.get(sha, {}), offset=len(body), length=len(data), sha256=sha,
                               module=name, source=item['repository_path'])
            body.extend(data)
    index['blocks'] = blocks
    index['compendium_sha256'] = template['compendium_sha256'] = hashlib.sha256(body).hexdigest()
    write(ref/'constellation-lock.json', lock)
    template['source_register_sha256'] = hashlib.sha256(
        (ref/'constellation-lock.json').read_bytes()).hexdigest()
    # dispatch.verify refuses a package whose rail or doctrine index is not the recorded one.
    template['rail_sha256'] = hashlib.sha256((ref/'pantheon-rail.json').read_bytes()).hexdigest()
    template['doctrine_sha256'] = hashlib.sha256(
        (ref.parent/'doctrine/index.json').read_bytes()).hexdigest()
    write(ref/'compendium-index.json', index)
    write(ref/'universe-template.json', template)
    write(chiron/'pantheon.json', pantheon)


def main(argv=None):
    global PACKAGE
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('which', choices=('horus', 'chiron'))
    parser.add_argument('clone')
    parser.add_argument('--legis', required=True)
    parser.add_argument('--horus')
    parser.add_argument('--package', help='a package materialized from the old lock (chiron)')
    parser.add_argument('--also', action='append', default=[], metavar='NAME=CLONE')
    o = parser.parse_args(argv)
    also = dict(pair.split('=', 1) for pair in o.also)
    PACKAGE = o.package
    if o.which == 'horus':
        pin_horus(o.clone, o.legis, also)
    else:
        if not (o.horus and o.package):
            raise SystemExit('chiron needs --horus and --package')
        pin_chiron(o.clone, o.legis, o.horus, also)
    return 0


if __name__ == '__main__':
    sys.exit(main())
