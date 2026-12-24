"""Inject changes into files at the smallest size: only the characters that differ are written.

No model. A change is {key, file, old, new}: the exact old text, found exactly once in the file as
the earlier changes left it, and the exact new text. An empty old text appends at the end of the
file (or creates the file when it does not exist). Changes are applied in order, in memory. Every
change is proved before anything is written: the characters outside the changed spots are the
same as before, and the result equals the old text swapped for the new. A group is written only if
every change of it is proved, and each file is swapped in whole, once, from a copy.

usage: inject.py ROOT CHANGES.json     CHANGES.json: [{"key","file","old","new"}, ...] in order
Exit 0 written, 2 stopped (the change's key and the reason are printed, nothing was written).
"""
import difflib
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

MAX_MIDDLE = 4000        # characters; a larger differing middle is written as one replace


class Stop(Exception):
    def __init__(self, key, why):
        super().__init__(f'{key}: {why}')
        self.key, self.why = key, why


def spans(old, new):
    """Smallest (start, end, text) edits over characters that turn old into new, in order."""
    a = 0
    while a < min(len(old), len(new)) and old[a] == new[a]:
        a += 1
    b = 0
    while b < min(len(old), len(new)) - a and old[-1 - b] == new[-1 - b]:
        b += 1
    mid_old, mid_new = old[a:len(old) - b], new[a:len(new) - b]
    if not mid_old and not mid_new:
        return []
    if max(len(mid_old), len(mid_new)) > MAX_MIDDLE:
        return [(a, a + len(mid_old), mid_new)]
    return [(a + i1, a + i2, mid_new[j1:j2]) for op, i1, i2, j1, j2 in
            difflib.SequenceMatcher(None, mid_old, mid_new, autojunk=False).get_opcodes()
            if op != 'equal']


def cut(text, edits):
    """The text with the given (start, end) spans removed."""
    out, last = [], 0
    for start, end in edits:
        out.append(text[last:start])
        last = end
    return ''.join(out) + text[last:]


def line_ending(text):
    crlf, lf = text.count('\r\n'), text.count('\n')
    if text.count('\r') != crlf:
        return None                                   # a lone CR
    return '\r\n' if crlf and crlf == lf else '\n' if not crlf else None


def sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def count(text, old):
    """How many times old occurs, counting overlapping matches ('aa' is in 'aaa' twice)."""
    found, at = 0, text.find(old)
    while at != -1:
        found += 1
        at = text.find(old, at + 1)
    return found


def inject(text, changes):
    """-> (new text, one record per change). Raises Stop; writes nothing."""
    style, records = line_ending(text), []
    if style is None:
        raise Stop(changes[0]['key'], 'mixed line endings or a lone CR in the file')
    for change in changes:
        key = change['key']
        old, new = (s.replace('\r\n', '\n').replace('\n', style) for s in (change['old'], change['new']))
        if old == '':
            at = len(text)
        else:
            found = count(text, old)
            if found != 1:
                raise Stop(key, f'old text found {found} times in {change.get("file", "the file")}'
                                ' (it must be found exactly once)')
            at = text.index(old)
        edits = [(at + s, at + e, t) for s, e, t in spans(old, new)]
        after, shift, placed = text, 0, []
        for s, e, t in edits:
            after = after[:s + shift] + t + after[e + shift:]
            placed.append((s + shift, s + shift + len(t)))
            shift += len(t) - (e - s)
        # The proof: nothing outside the changed spots moved, and the result is the swap.
        if cut(text, [(s, e) for s, e, _ in edits]) != cut(after, placed) \
                or after != text[:at] + new + text[at + len(old):]:
            raise Stop(key, 'the proof failed: the result is not the old text swapped for the new')
        records.append(dict(key=key, file=change.get('file'), edits=len(edits),
                            deleted=sum(e - s for s, e, _ in edits),
                            inserted=sum(len(t) for _, _, t in edits),
                            byte_at=[len(text[:s].encode('utf-8')) for s, _, _ in edits],
                            before=sha(text), after=sha(after)))
        text = after
    return text, records


def process_umask():
    mask = os.umask(0)
    os.umask(mask)
    return mask


def swap(path, data):
    """Write a copy beside the file and replace the file with it in one step."""
    path = Path(path)
    mode = path.stat().st_mode & 0o7777 if path.exists() else 0o666 & ~process_umask()
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix='.' + path.name + '.', suffix='.inject')
    try:
        with os.fdopen(handle, 'wb') as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        os.chmod(temp, mode)
        os.replace(temp, path)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def read(path, key):
    try:
        return path.read_bytes().decode('utf-8') if path.exists() else None
    except UnicodeDecodeError:
        raise Stop(key, f'{path.name} is not UTF-8') from None


def apply_group(root, changes):
    """Prove every change of the group, then swap each touched file in whole. -> records."""
    root, files, records = Path(root), {}, []
    for change in changes:                                     # all proofs first, in memory
        path = (root/change['file']).resolve()           # one entry per real file, whatever name it came by
        if path not in files:
            text = read(path, change['key'])
            if text is None and change['old'] != '':
                raise Stop(change['key'], f"{change['file']} does not exist")
            files[path] = dict(first=text, text=text or '', changes=[])
        files[path]['changes'].append(change)
    for path, held in files.items():
        held['text'], found = inject(held['text'], held['changes'])
        records += found
    written = []
    try:
        for path, held in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            swap(path, held['text'].encode('utf-8'))
            written.append(path)
    except OSError:
        for path in written:                                   # put back what was swapped
            if files[path]['first'] is None:
                path.unlink()
            else:
                swap(path, files[path]['first'].encode('utf-8'))
        raise
    return records


def write_changed(path, new_bytes, key='heal'):
    """Write new_bytes over the file at the smallest size. For the repairs the heal loop makes."""
    path = Path(path)
    old, new = read(path, key), new_bytes.decode('utf-8')
    if old is None or old == new:                      # a missing file is the caller's to create; nothing to change
        return None
    return apply_group(path.parent, [dict(key=key, file=path.name, old=old, new=new)])


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        sys.exit(__doc__)
    try:
        print(json.dumps(apply_group(argv[0], json.loads(Path(argv[1]).read_text(encoding='utf-8'))), indent=1))
    except Stop as stop:
        print(f'STOP {stop.key}: {stop.why}')
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
