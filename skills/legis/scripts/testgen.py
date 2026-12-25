#!/usr/bin/env python3
"""Testgen: the English suite, and two booleans read off the text.

No model, no process, no made-up feature. Nothing here runs a test.

suite(tree, scope, source, limit, size, pieces)   capped tree -> numbered sentences, cases, cuts
words(suite)                                      {number: {born_red, born_green, why}}
code(suite, files)                                {test: {sentence, born_red, born_green, why, sha}}

born_red    the test should fail while nothing is built.
born_green  the test would pass while nothing is built: a corpse.
Admitted    born_red and not born_green. It says a test is not obviously dead, and nothing more.

One sentence is one leaf of the case tree: {"title", "spec", "given", "when", "then", "absent",
"values"}. Its number (P03) is in the name of the test that lowers it: `test_p03_...` in Python, a
title starting `P03 ` in TypeScript.

usage: testgen.py words TREE.json
       testgen.py code TREE.json TEST_FILE ...
"""
import ast
import hashlib
import json
import os
import re
import sys
from pathlib import Path

FIELDS = ('title', 'spec', 'given', 'when', 'then', 'absent', 'values')
KEPT = FIELDS + ('cut', 'number')
STDLIB = set(sys.stdlib_module_names)
SHARED = {'contracts'}          # contracts_gen.py's output: types, not the feature under test
PRESENT = {'assertEqual', 'assertEquals', 'assertIs', 'assertIn', 'assertIsInstance',
           'assertAlmostEqual', 'assertRaises', 'assertRaisesRegex', 'assertRegex',
           'assertGreater', 'assertGreaterEqual', 'assertLess', 'assertLessEqual', 'assertTrue',
           'assertCountEqual', 'assertListEqual', 'assertDictEqual', 'assertSetEqual',
           'assertTupleEqual', 'assertSequenceEqual', 'assertMultiLineEqual', 'assertLogs',
           'assertWarns', 'assert_called', 'assert_called_once', 'assert_called_with',
           'assert_called_once_with', 'assert_has_calls', 'assert_any_call'}
ABSENT = {'assertNotEqual', 'assertIsNot', 'assertNotIn', 'assertNotIsInstance', 'assertIsNotNone',
          'assertFalse', 'assertIsNone', 'assertNotRegex', 'assertNotAlmostEqual', 'assertNoLogs',
          'assert_not_called'}
SKIPS = {'skipTest', 'skip', 'skipIf', 'skipUnless', 'expectedFailure', 'SkipTest'}
TS_PRESENT = 'equal strictEqual deepEqual deepStrictEqual partialDeepStrictEqual ok match rejects throws'.split()
TS_ABSENT = ('notEqual notStrictEqual notDeepEqual notDeepStrictEqual doesNotMatch doesNotThrow '
             'doesNotReject ifError').split()


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


# ---- the English suite -------------------------------------------------------------------------

def bounded(tree, limit, size):
    """Cap a case tree, depth first. A branch that loses anything is marked cut."""
    def node(item):
        if not isinstance(item, dict) or not isinstance(item.get('title'), str) or not item['title']:
            raise ValueError('case tree node without a title')
        children = item.get('children', [])
        if not isinstance(children, list):
            raise ValueError('case tree children are not a list')
        return children

    def encoded(value):
        return len(json.dumps(value, sort_keys=True).encode())

    node(tree)
    kept = {k: tree[k] for k in KEPT if k in tree}
    leaves, truncated = 0, False

    def fill(source, target):
        nonlocal leaves, truncated
        children = node(source)
        if 'children' not in source:
            return
        target['children'] = []
        for child in children:
            node(child)
            copy_ = {k: child[k] for k in KEPT if k in child}
            leaf = 'children' not in child and not child.get('cut')
            target['children'].append(copy_)
            # Leave room for the cut marks on every open branch.
            if (leaf and leaves >= limit) or encoded(kept) > size - 200:
                target['children'].pop()
                target['cut'] = truncated = True
                return
            leaves += leaf
            if 'children' in child:
                fill(child, copy_)

    fill(tree, kept)
    if 'children' not in tree and not tree.get('cut'):
        leaves = 1
    if not leaves or encoded(kept) > size:
        raise ValueError('no case fits the cap')
    return dict(tree=kept, leaves=leaves, truncated=truncated)


def leaves(tree, path='root'):
    """Every sentence with its path, in order. A cut branch still gives the leaves it kept."""
    if 'children' in tree:
        for i, child in enumerate(tree['children']):
            yield from leaves(child, f'{path}/{i}')
    elif not tree.get('cut'):
        yield path, tree


def cuts(tree, path='root'):
    if tree.get('cut'):
        yield path
    for i, child in enumerate(tree.get('children', [])):
        yield from cuts(child, f'{path}/{i}')


def suite(tree, scope, source, limit=40, size=24_000, pieces=()):
    """The numbered sentences of one scope. `source` names the exact tree they came from; `pieces`
    are the names of the specification pieces this scope was handed (R05, a row's name)."""
    found = bounded(tree, limit, size)
    sentences = {}
    for i, (path, leaf) in enumerate(leaves(found['tree']), 1):
        number = f'P{i:02}'
        case = sha(json.dumps([scope, source, path]))
        values = leaf.get('values', [])
        sentences[number] = dict({k: leaf[k] for k in FIELDS if k in leaf}, number=number, case=case,
                                 path=path, values=values if isinstance(values, list) else [values])
    cases = {s['case']: [scope, s['path'], json.dumps(s.get('spec', ''), sort_keys=True), s['title']]
             for s in sentences.values()}
    return dict(scope=scope, source=source, sentences=sentences, cases=cases,
                cuts=list(cuts(found['tree'])), pieces=list(pieces), tree=found['tree'],
                leaves=found['leaves'], truncated=found['truncated'])


def second(tree, reply, turned):
    """The first tree with each turned-back sentence replaced by the reply's sentence of the same
    number. Every other sentence stays exactly as it was."""
    tree = json.loads(json.dumps(tree))
    given = [leaf for _, leaf in leaves(reply)]
    named = {str(s['number']).upper(): s for s in given if s.get('number')}
    if not named and len(given) == len(turned):
        named = dict(zip(sorted(turned, key=lambda n: int(n[1:])), given))
    for i, (_, leaf) in enumerate(leaves(tree), 1):
        new = named.get(f'P{i:02}')
        if f'P{i:02}' in turned and new:
            leaf.clear()
            leaf.update({k: new[k] for k in FIELDS if k in new})
    return tree


def sentence_text(value):
    return isinstance(value, str) and bool(value.strip())


def cites(spec, pieces):
    text = spec if isinstance(spec, str) else json.dumps(spec)
    if not text.strip(' "'):
        return False
    return not pieces or any(re.search(rf'(?<![\w-]){re.escape(p)}(?![\w-])', text, re.I)
                             for p in pieces)


def words(suite):
    """The two booleans for every sentence."""
    out = {}
    for number, s in suite['sentences'].items():
        seen, why = sentence_text(s.get('then')), []
        cited = cites(s.get('spec', ''), suite['pieces'])
        if not seen:
            why.append('`then` is empty: say what is seen, not only what must not happen')
        if not cited:
            why.append('`spec` names no piece on the list handed over')
        out[number] = dict(born_red=seen and cited, born_green=not seen, why=why)
    return out


def admitted(mark):
    return mark['born_red'] and not mark['born_green']


# ---- the lowered tests -------------------------------------------------------------------------

NUMBER = re.compile(r'[Pp](\d{2,})(?![0-9A-Za-z])')


def number_of(name):
    """`test_p03_x` and `P03 x` -> P03; None for a test that names no sentence."""
    found = NUMBER.match(re.sub(r'^test_?', '', name.split('.')[-1] if ' ' not in name else name))
    return 'P' + found[1] if found else None


def numerals(text):
    text = re.sub(r'(?<=\d)[_,](?=\d{3}(?!\d))', '', text)
    return {float(n) for n in re.findall(r'(?<![\w.])\d+(?:\.\d+)?', text)} | {
        float(n) for n in re.findall(r'\d+(?:\.\d+)?', text)}


def holds(value, text, numbers):
    """Whether one stated value is written somewhere in the test."""
    if isinstance(value, (list, tuple)):
        return all(holds(v, text, numbers) for v in value)
    if isinstance(value, dict):
        return all(holds(v, text, numbers) for v in value.values())
    if value is None or isinstance(value, bool):
        spelled = {None: ('none', 'null', 'undefined'), True: ('true', 'assert.ok'),
                   False: ('false',)}[value]
        return any(w in text.lower() for w in spelled)
    if isinstance(value, (int, float)):
        return abs(float(value)) in numbers
    flat = lambda t: re.sub(r'\s+', ' ', t).casefold().strip()
    if not flat(str(value)) or flat(str(value)) in flat(text):
        return True
    wanted = numerals(str(value))       # "1950 cents" is written 1950
    return bool(wanted) and wanted <= numbers


def names(node):
    return {x.id for x in ast.walk(node) if isinstance(x, ast.Name)} | {
        x.attr for x in ast.walk(node) if isinstance(x, ast.Attribute)
        and isinstance(x.value, ast.Name) and x.value.id in ('self', 'cls')}


def stores(node):
    return {x.id for x in ast.walk(node) if isinstance(x, ast.Name)
            and isinstance(x.ctx, ast.Store)} | {
        x.attr for x in ast.walk(node) if isinstance(x, ast.Attribute)
        and isinstance(x.ctx, ast.Store)}


def product_names(tree, local):
    """What the file imports that is neither the standard library nor its own support code."""
    found = set()
    known = STDLIB | SHARED | set(local)
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            found |= {(a.asname or a.name).split('.')[0] for a in n.names
                      if a.name.split('.')[0] not in known}
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module.split('.')[0] not in known:
            found |= {a.asname or a.name for a in n.names}
    return found


def python_file(text, module, local):
    """test id -> (test source, everything the test reaches, reaches the feature, checks, faults)."""
    tree = ast.parse(text)
    product = product_names(tree, local)
    functions = {n.name: n for n in ast.walk(tree)
                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    constants = {}
    for n in ast.walk(tree):
        if isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value is not None:
            for name in stores(n):
                constants.setdefault(name, []).append(n)
    for cls in tree.body:
        if not isinstance(cls, ast.ClassDef):
            continue
        setup = [m for m in cls.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
                 and m.name in ('setUp', 'setUpClass', 'asyncSetUp')]
        for m in cls.body:
            if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and m.name.startswith('test'):
                yield (f'{module}.{cls.name}.{m.name}', ast.get_source_segment(text, m) or '',
                       *python_test(text, m, cls, setup, functions, constants, product))


def python_test(text, test, cls, setup, functions, constants, product):
    seen, todo, bodies = set(), [test] + setup, []
    while todo:
        body = todo.pop()
        bodies.append(body)
        for x in names(body) | {a.attr for a in ast.walk(body) if isinstance(a, ast.Attribute)}:
            if x in functions and x not in seen and not x.startswith('test'):
                seen.add(x)
                todo.append(functions[x])
    used = set().union(*(names(b) for b in bodies))
    told = [spoken(b) for b in bodies]
    for name in used:
        told += [ast.unparse(n) for n in constants.get(name, [])]
    reach = bool(used & product) or any(
        names(n) & product for name in used for n in constants.get(name, []))
    faults = set()
    for spot in [*test.decorator_list, *cls.decorator_list, test]:
        if any(isinstance(d, ast.Attribute) and d.attr in SKIPS or isinstance(d, ast.Name)
               and d.id in SKIPS for d in ast.walk(spot)):
            faults.add('the test is skipped')
    present = absent = 0
    for body in bodies:
        parents = {c: p for p in ast.walk(body) for c in ast.iter_child_nodes(p)}
        for x in ast.walk(body):
            kind = python_check(x)
            if not kind:
                continue
            if swallowed(x, parents):
                faults.add('a failure is swallowed')
            elif kind == 'present':
                present += 1
            else:
                absent += 1
    return '\n'.join(told), reach, present, absent, faults


def spoken(body):
    """What the body does, without its name, its comments or its bare strings: a value named only
    there is not checked."""
    return '\n'.join(ast.unparse(n) for n in body.body
                     if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)))


def python_check(x):
    """'present', 'absent', or None for anything that checks nothing."""
    if isinstance(x, ast.Assert):
        return 'present' if names(x.test) else None
    if not (isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute)):
        return None
    name, args = x.func.attr, x.args[:2]
    if name not in PRESENT | ABSENT:
        return None
    if name.startswith('assert_') or name in ('assertRaises', 'assertRaisesRegex'):
        return 'absent' if name in ABSENT else 'present'
    if not any(names(a) for a in x.args):                      # fixed values only
        return None
    if len(args) == 2 and ast.dump(args[0]) == ast.dump(args[1]):   # a thing with itself
        return None
    if name == 'assertFalse' and isinstance(args[0], ast.Attribute):
        return 'present'
    return 'present' if name in PRESENT else 'absent'


def swallowed(node, parents):
    while node in parents:
        parent = parents[node]
        if isinstance(parent, ast.Try) and node in parent.body and any(
                (h.type is None or names(h.type) & {'Exception', 'BaseException', 'AssertionError'})
                and all(isinstance(z, (ast.Pass, ast.Return, ast.Continue)) for z in h.body)
                for h in parent.handlers):
            return True
        node = parent
    return False


# TypeScript is read as text: strings are masked so brackets and commas in them do not count.

def masked(text):
    """The same length of text twice: comments and the inside of strings blanked, then comments
    alone."""
    out, bare, i = list(text), list(text), 0
    while i < len(text):
        two, c = text[i:i + 2], text[i]
        if two in ('//', '/*') and (i == 0 or text[i - 1] not in ':\\'):
            end = text.find('\n' if two == '//' else '*/', i + 2)
            end = len(text) if end < 0 else end + (0 if two == '//' else 2)
            for k in range(i, end):
                out[k] = bare[k] = ' ' if text[k] != '\n' else '\n'
            i = end
        elif c in '\'"`':
            k = i + 1
            while k < len(text) and text[k] != c and not (c != '`' and text[k] == '\n'):
                step = 2 if text[k] == '\\' else 1
                for j in range(k, min(k + step, len(text))):
                    out[j] = 'x' if text[j] != '\n' else '\n'
                k += step
            i = k + 1
        else:
            i += 1
    return ''.join(out), ''.join(bare)


def closing(text, start):
    """Where the bracket opened at `start` closes, in masked text."""
    depth = 0
    for i in range(start, len(text)):
        depth += (text[i] in '([{') - (text[i] in ')]}')
        if depth == 0:
            return i
    return len(text)


def arguments(mask, text, start):
    end, depth, last, found = closing(mask, start), 0, start + 1, []
    for i in range(start + 1, end):
        depth += (mask[i] in '([{') - (mask[i] in ')]}')
        if mask[i] == ',' and depth == 0:
            found.append((mask[last:i], text[last:i]))
            last = i + 1
    return found + [(mask[last:end], text[last:end])]


def fixed(mask):
    """No name in it: only literals."""
    bare = re.sub(r'([\'"`])x*\1', ' ', mask)
    return not (set(re.findall(r'[A-Za-z_$][\w$]*', re.sub(r'\d[\w.]*', ' ', bare)))
                - {'true', 'false', 'null', 'undefined', 'x'})


def typescript_file(text):
    mask, bare = masked(text)
    product, asserts, direct = set(), {'assert'}, {}
    for m in re.finditer(r'import\s+([^\'";]*?)\s+from\s+[\'"]([^\'"]+)[\'"]', text):
        found = re.findall(r'([\w$]+)(?:\s+as\s+([\w$]+))?', m[1].replace('* as', ''))
        if re.match(r'(?:\.\./)+src/(?!contracts/)', m[2]):
            product |= {b or a for a, b in found} - {'type'}
        elif re.fullmatch(r'(?:node:)?assert(?:/strict)?', m[2]):
            for a, b in found:
                if a in TS_PRESENT + TS_ABSENT:
                    direct[b or a] = a
                elif a != 'type':
                    asserts.add(b or a)
    for m in re.finditer(r'(?:const|let|var)\s+([^=;]+?)\s*=\s*await\s+import\(\s*[\'"]'
                         r'(?:\.\./)+src/(?!contracts/)', text):
        product |= set(re.findall(r'[\w$]+', m[1]))
    helpers = {}
    for m in re.finditer(r'^(?:export\s+)?(?:async\s+)?(?:function\*?|const|let|var|class)\s+([\w$]+)',
                         mask, re.M):
        end = m.end()
        while end < len(mask):
            if mask[end] in '([{':
                end = closing(mask, end)
                if mask[end:end + 1] == '}' and mask[m.start():m.start() + 40].split()[0] in (
                        'function', 'async', 'class', 'export') and '=' not in mask[m.end():m.end() + 2]:
                    break
            elif mask[end] == ';' or (mask[end] == '\n' and re.match(r'\n\S', mask[end:end + 2])
                                      and mask[end + 1] not in ')]}.'):
                break
            end += 1
        helpers[m[1]] = (m.start(), end + 1)
    for m in re.finditer(r'(?<![\w$.])(?:test|it)(\.skip|\.todo)?\(\s*([\'"`])', mask):
        opened = mask.index('(', m.start())
        end = closing(mask, opened)
        quote = m.end() - 1
        title = text[quote + 1:mask.index(m[2], quote + 1)]
        spans, used, todo = [(m.start(), end + 1)], set(), [(m.start(), end + 1)]
        while todo:
            a, b = todo.pop()
            words_ = set(re.findall(r'[\w$]+', mask[a:b]))
            for h in words_ & set(helpers) - used:
                used.add(h)
                if not (helpers[h][0] <= m.start() < helpers[h][1]):
                    spans.append(helpers[h])
                    todo.append(helpers[h])
        faults = set()
        if m[1] or re.search(r'(?<![\w$])\w+\.(?:skip|todo)\(|[{,]\s*(?:skip|todo)\s*:',
                             mask[m.start():end]):
            faults.add('the test is skipped')
        present = absent = 0
        for a, b in spans:
            silent = quiet(mask, a, b)
            for kind, where in checks(mask, text, a, b, asserts, direct):
                if any(s <= where < e for s, e in silent):
                    faults.add('a failure is swallowed')
                elif kind == 'present':
                    present += 1
                else:
                    absent += 1
        body = mask.index(m[2], quote + 1)                      # the title proves nothing
        told = '\n'.join([bare[body:end + 1]] + [bare[a:b] for a, b in spans[1:]])
        reach = any(re.search(rf'(?<![\w$]){re.escape(p)}(?![\w$])', mask[a:b])
                    for p in product for a, b in spans)
        yield title, text[m.start():end + 1], told, reach, present, absent, faults


def checks(mask, text, start, end, asserts, direct):
    base = '|'.join(re.escape(a) for a in sorted(asserts))
    alone = '|'.join(re.escape(a) for a in sorted(direct))
    pattern = rf'(?<![\w$])(?:{base})(?:\.(\w+))?\s*\(' + (
        rf'|(?<![\w$.])({alone})\s*\(' if alone else '')
    for m in re.finditer(pattern, mask[start:end]):
        name = (direct[m[2]] if m.lastindex and m.lastindex >= 2 and m[2] else m[1]) or 'ok'
        if name not in TS_PRESENT + TS_ABSENT:
            continue
        found = arguments(mask, text, start + m.end() - 1)[:2]
        if name in ('throws', 'rejects', 'doesNotThrow', 'doesNotReject'):
            pass
        elif all(fixed(a) for a, _ in found[:1 if name == 'ok' else 2]):
            continue
        elif len(found) == 2 and name != 'ok' and found[0][1].split() == found[1][1].split():
            continue
        yield 'present' if name in TS_PRESENT else 'absent', start + m.start()


def quiet(mask, start, end):
    """Spans of `try` blocks whose catch does nothing."""
    out = []
    for m in re.finditer(r'(?<![\w$.])try\s*\{', mask[start:end]):
        opened = start + m.end() - 1
        closed = closing(mask, opened)
        caught = re.match(r'\s*catch\s*(?:\([^)]*\))?\s*\{', mask[closed + 1:])
        if caught:
            at = closed + caught.end()
            if re.fullmatch(r'\s*(?:return\s*;?|continue\s*;?)?\s*', mask[at + 1:closing(mask, at)]):
                out.append((opened, closed))
    return out


def folder(files):
    """The folder test names are read from: the one that holds every test file."""
    return Path(os.path.commonpath([str(Path(f).parent) for f in files])) if files else Path('.')


def is_test(path):
    name = Path(path).name
    return name.startswith('test') and name.endswith('.py') or name.endswith('.test.ts')


def code(suite, files):
    """The two booleans for every test in these files. A file that does not parse, or that holds a
    test without a sentence number, is turned back too, under its own name."""
    out, files = {}, sorted(map(str, files))
    root = folder(files)
    local = {Path(f).stem for f in files}

    def judge(name, body, told, reach, present, absent, faults):
        number = number_of(name)
        sentence = suite['sentences'].get(number)
        why = sorted(faults)
        if not present:
            why.append('only absence is checked: check what is there, with an exact value'
                       if absent else 'nothing in the test checks anything the feature produced')
        green = bool(why)
        missing = []
        if sentence is None:
            why.append('its name carries no sentence number from the list')
        else:
            numbers = numerals(told)
            missing = [v for v in sentence['values'] if not holds(v, told, numbers)]
            if missing:
                why.append('the test never mentions ' + ', '.join(json.dumps(v) for v in missing))
        if not reach:
            why.append('the test never uses the feature')
        if name in out:
            why.append('another test has the same name')
        out[name] = dict(sentence=number if sentence else None, sha=sha(body), why=why,
                         born_red=bool(sentence and not missing and reach and present
                                       and name not in out), born_green=green)

    for file in files:
        if not is_test(file):
            continue
        path = Path(file)
        text = path.read_text(encoding='utf-8')
        found = False
        try:
            if path.suffix == '.py':
                module = '.'.join(path.relative_to(root).with_suffix('').parts)
                rows = python_file(text, module, local)
            else:
                rows = typescript_file(text)
            for name, body, *rest in rows:
                found = True
                judge(name, body, *rest)
        except (SyntaxError, ValueError) as error:
            found = True
            out[path.name] = dict(sentence=None, sha=sha(text), born_red=False, born_green=False,
                                  why=[f'the file does not parse: {error}'])
        if not found:
            out[path.name] = dict(sentence=None, sha=sha(text), born_red=False, born_green=True,
                                  why=['the file holds no test'])
    return out


def main(argv):
    if len(argv) < 2 or argv[0] not in ('words', 'code'):
        raise SystemExit(__doc__)
    tree = json.loads(Path(argv[1]).read_text())
    english = suite(tree, 'ROOT', sha(json.dumps(tree, sort_keys=True)))
    marks = words(english) if argv[0] == 'words' else code(english, argv[2:])
    print(json.dumps(marks, indent=1))
    return 0 if all(admitted(m) for m in marks.values()) else 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
