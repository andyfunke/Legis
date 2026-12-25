#!/usr/bin/env python3
"""contracts_gen.py SPEC.md OUTDIR : materialize the Shared types and Typed ports tables into
OUTDIR/contracts/__init__.py (Python dataclasses and protocols) and OUTDIR/contracts/index.ts
(TypeScript interfaces), then check every type, field and operation appears in both. No model.
A specification that declares a record named Refusal may refuse any operation: every return type
then reads `T | Refusal`, and both files offer one test for it, is_refusal and isRefusal.
OUTDIR/contracts/connections.json lists which ports each consumer in Interface use is given.
Free of any product name: reads only the tables. Exit 0 only when nothing is missing."""
import sys, re, json, pathlib, importlib.util

def section(text, head):
    m = re.search(r'^### ' + head + r'\s*$', text, re.M)
    if not m: raise ValueError('no table: ' + head)
    rest = text[m.end():]
    n = re.search(r'^#{2,3} ', rest, re.M)
    return rest[:n.start()] if n else rest

def rows(block):
    for l in block.splitlines():
        if l.startswith('|') and not l.startswith('|---') and not l.startswith('| Type') and not l.startswith('| Port'):
            c = [x.strip() for x in l.strip().strip('|').split('|')]
            yield c

def split_top(s, sep):
    out, d, cur = [], 0, ''
    for ch in s:
        if ch in '<{(': d += 1
        if ch in '>})': d -= 1
        if ch == sep and d == 0: out.append(cur.strip()); cur = ''
        else: cur += ch
    if cur.strip(): out.append(cur.strip())
    return out

def parse(spec):
    types, ports = {}, []
    for c in rows(section(spec, 'Shared types')):
        if len(c) >= 2 and c[0] and c[1].startswith('`'):
            d = c[1].strip('`')
            if d.startswith('enum{'): types[c[0]] = ('enum', [x.strip() for x in d[5:-1].split(',')])
            elif d.startswith('{'):
                f = []
                for part in split_top(d[1:-1], ';'):
                    n, _, t = part.partition(':'); f.append((n.strip(), t.strip()))
                types[c[0]] = ('record', f)
            else: types[c[0]] = ('alias', d)
    for c in rows(section(spec, 'Typed ports')):
        if len(c) >= 4 and c[3].startswith('`'):
            ops = []
            for o in split_top(c[3].strip('`'), ';'):
                m = re.match(r'(\w+)\((.*)\)\s*:\s*(.+)$', o)
                args = []
                for a in split_top(m[2], ','):
                    if a: n, _, t = a.partition(':'); args.append((n.strip(), t.strip()))
                ops.append((m[1], args, m[3].strip()))
            ports.append((c[0], ops))
    return types, ports

def connections(spec):
    """{consumer: [[producer, port], ...]} in the order of the Interface use table, or {} without one."""
    try: block = section(spec, 'Interface use')
    except ValueError: return {}
    found = {}
    for c in rows(block):
        if len(c) >= 4 and c[0] != 'Consumer' and [c[1], c[2]] not in found.setdefault(c[0], []):
            found[c[0]].append([c[1], c[2]])
    return found

def fields(body):
    """(every field, the ones that must be there) of one record."""
    return [n for n, _ in body], [n for n, t in body if not t.endswith('?')]

def refusable(types):
    """The fields of the specification's Refusal record, or None when it has none."""
    kind, body = types.get('Refusal', ('', []))
    return fields(body) if kind == 'record' else None

def alike(types):
    """Records that cannot be told from a refusal by their fields."""
    shape = refusable(types)
    if not shape: return []
    return [n for n, (k, d) in types.items() if k == 'record' and n != 'Refusal'
            and set(shape[1]) <= set(fields(d)[0]) and set(fields(d)[1]) <= set(shape[0])]

PY = {'string': 'str', 'int': 'int', 'bool': 'bool', 'bytes': 'bytes', 'void': 'None', 'Json': 'Any', 'Element': 'Any', 'Handler': 'Callable[..., Any]'}
def py(t):
    if t.endswith('?'): return 'Optional[' + py(t[:-1]) + ']'
    if t.endswith('[]'): return 'list[' + py(t[:-2]) + ']'
    m = re.match(r'Map<(.+),(.+)>$', t)
    if m: return 'dict[' + py(m[1].strip()) + ', ' + py(m[2].strip()) + ']'
    return PY.get(t, t)
TS = {'string': 'string', 'int': 'number', 'bool': 'boolean', 'bytes': 'string', 'void': 'void', 'Json': 'unknown', 'Element': 'any', 'Handler': '(...args: any[]) => any'}
def ts(t):
    if t.endswith('?'): return ts(t[:-1]) + ' | undefined'
    if t.endswith('[]'):
        i = ts(t[:-2]); return ('(' + i + ')[]') if ' ' in i else i + '[]'
    m = re.match(r'Map<(.+),(.+)>$', t)
    if m: return 'Record<' + ts(m[1].strip()) + ', ' + ts(m[2].strip()) + '>'
    return TS.get(t, t)
PYKW = {'from', 'global', 'class', 'in', 'is', 'not', 'import', 'return', 'lambda', 'pass', 'with'}
def pyname(n): return n + '_' if n in PYKW else n

def gen(types, ports):
    p = ['"""Materialized from the Shared types and Typed ports tables. Do not edit."""',
         'from __future__ import annotations', 'from dataclasses import dataclass', 'from enum import Enum',
         'from typing import TYPE_CHECKING, Any, Callable, Optional, Protocol', '']
    refusal = refusable(types)
    if refusal is not None: p += ['if TYPE_CHECKING:', '    from typing_extensions import TypeIs', '']
    t = ['// Materialized from the Shared types and Typed ports tables. Do not edit.', '']
    for n, (k, d) in types.items():
        if k == 'alias': p.append(f'{n} = {py(d)}'); t.append(f'export type {n} = {ts(d)};')
    p.append('')
    for n, (k, d) in types.items():
        if k == 'enum':
            p += [f'class {n}(str, Enum):'] + [f'    {pyname(v)} = "{v}"' for v in d] + ['']
            t.append(f'export type {n} = ' + ' | '.join(f'"{v}"' for v in d) + ';')
        elif k == 'record':
            p += ['@dataclass', f'class {n}:'] + [f'    {pyname(a)}: {py(b)}' for a, b in d] + ['']
            t += [f'export interface {n} {{'] + [f'  {a}{"?" if b.endswith("?") else ""}: {ts(b[:-1] if b.endswith("?") else b)};' for a, b in d] + ['}']
    if refusal is not None:
        p += ['def is_refusal(value: object) -> TypeIs[Refusal]:',
              '    """The one test for a refused answer."""', '    return isinstance(value, Refusal)', '']
        t += ['/** The one test for a refused answer. */', 'export function isRefusal(value: unknown): value is Refusal {',
              "  return typeof value === 'object' && value !== null" + ''.join(f" && '{a}' in value" for a in refusal[1]),
              f'    && Object.keys(value).every((name) => {json.dumps(refusal[0])}.includes(name));', '}']
    or_py = lambda r: r if refusal is None or r.rstrip('?') == 'Refusal' else r + ' | Refusal'
    or_ts = lambda r: r if refusal is None or r.split(' ')[0] == 'Refusal' else r + ' | Refusal'
    for n, ops in ports:
        p += [f'class {n}(Protocol):']
        t.append(f'export interface {n} {{')
        for o, args, r in ops:
            p.append(f'    def {o}(self' + ''.join(f', {pyname(a)}: {py(b)}' for a, b in args) + f') -> {or_py(py(r))}: ...')
            last = max([i for i, (_, b) in enumerate(args) if not b.endswith('?')], default=-1)   # a parameter before a required one is not optional in TypeScript
            t.append(f'  {o}(' + ', '.join(f'{a}?: {ts(b[:-1])}' if b.endswith('?') and i > last else f'{a}: {ts(b)}' for i, (a, b) in enumerate(args)) + f'): {or_ts(ts(r))};')
        p.append(''); t.append('}')
    return '\n'.join(p) + '\n', '\n'.join(t) + '\n'

def main():
    text = pathlib.Path(sys.argv[1]).read_text(); out = pathlib.Path(sys.argv[2]) / 'contracts'
    types, ports = parse(text); out.mkdir(parents=True, exist_ok=True)
    pyc, tsc = gen(types, ports)
    (out / '__init__.py').write_text(pyc); (out / 'index.ts').write_text(tsc)
    (out / 'connections.json').write_text(json.dumps(connections(text), indent=1) + '\n')
    s = importlib.util.spec_from_file_location('contracts_chk', out / '__init__.py'); m = importlib.util.module_from_spec(s); sys.modules['contracts_chk'] = m; s.loader.exec_module(m)
    missing = ['a record that reads as a refusal: ' + n for n in alike(types)]
    known = {n for n, _ in ports}
    missing += [f'port {port} used by {who}' for who, given in connections(text).items() for _, port in given if port not in known]
    for n, (k, d) in types.items():
        if not hasattr(m, n): missing.append('py type ' + n)
        if not re.search(r'export (type|interface) ' + n + r'\b', tsc): missing.append('ts type ' + n)
        if k == 'record':
            for a, _ in d:
                if pyname(a) not in getattr(m, n).__dataclass_fields__: missing.append(f'py field {n}.{a}')
                if not re.search(r'\b' + a + r'\??:', tsc[tsc.index(f'interface {n} {{'):].split('}')[0]): missing.append(f'ts field {n}.{a}')
        if k == 'enum':
            for v in d:
                if pyname(v) not in getattr(m, n).__members__: missing.append(f'py enum {n}.{v}')
                if f'"{v}"' not in tsc.split(f'export type {n} =')[1].split(';')[0]: missing.append(f'ts enum {n}.{v}')
    for n, ops in ports:
        for o, _, _ in ops:
            if not hasattr(getattr(m, n), o): missing.append(f'py op {n}.{o}')
            if not re.search(r'\b' + o + r'\(', tsc[tsc.index(f'interface {n} {{'):].split('\n}')[0]): missing.append(f'ts op {n}.{o}')
    nf = sum(len(d) for k, d in types.values() if k == 'record'); no = sum(len(o) for _, o in ports)
    json.dump(dict(types=len(types), fields=nf, ports=len(ports), operations=no, missing=missing,
                   python_field_renames=sorted({a for k, d in types.values() if k == 'record' for a, _ in d if a in PYKW})), open(out / 'CHECK.json', 'w'), indent=1)
    print(f'types {len(types)} fields {nf} ports {len(ports)} operations {no} missing {len(missing)}', *missing[:20])
    sys.exit(1 if missing else 0)
if __name__ == '__main__':
    main()
