import hashlib, itertools, pathlib, pickle, sys, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'skills/legis/scripts'))
import declarants
import versions


def book(name, scope):
    made = declarants.read((HERE / f'rows/{name}.md').read_text(), scope)
    return dict(made, name=scope)


def wrong(made, scope):
    return [list(versions.changes(op, 7, 5, made['state'].get(scope, ()))) for op in made['ops'].values()]


def running(text):
    scope = {}
    exec(text, scope)
    return scope


def seen(call, given):
    try:
        return repr(call(*given))
    except Exception as error:
        return type(error).__name__


ROW = '| {0} | `f(x)` | {1} | {2} | `{3}` | `{4}` | `{5}` | `{6}` | val | - | Words. |\n'
HEAD = '''## Rules

R01 • One • One. Words.

## Rows

| Row | Operation | Kind | When | Declares | Positive | Adverse twin | Invariant twin | Witness | Unresolved | Source |
|---|---|---|---|---|---|---|---|---|---|---|
'''
TAIL = '''
## Epochs

| Epoch | Module | Contract |
|---|---|---|
| One | one.py | none |
'''


def one(declares, *cases, when='-', kind='Calculation'):
    return declarants.read(HEAD + ROW.format('R01.1-One', kind, when, declares, *(cases or ('f(1) -> 1', 'f(2) -> 2', 'f(1) -> 1'))) + TAIL, 'One')


class Rows(unittest.TestCase):
    def test_the_two_trial_apps_read_as_before(self):
        for name, scope, count, mark in EXPECT:
            made = book(name, scope)
            made.pop('name')
            found = wrong(made, scope)
            self.assertEqual((made['open'], sum(map(len, found))), ([], count), scope)
            made['owners'] = sorted(made['owners'])
            self.assertEqual(hashlib.sha256(repr((made, found)).encode()).hexdigest()[:16], mark, scope)

    def test_text_rows_give_code(self):
        made = book('drawer', 'Name')
        self.assertEqual(made['open'], [])
        free = running(versions.module(made, 'Name'))['free']
        self.assertEqual([free(' Plan ', []), free('PLAN', ['plan'])], ['plan', 'plan (2)'])
        self.assertRaises(ValueError, free, 5, [])

    def test_list_rows_give_code(self):
        made = book('drawer', 'Pick')
        self.assertEqual(made['open'], [])
        code = running(versions.module(made, 'Pick'))
        files = [code['File'](name='z', size=5), code['File'](name='a', size=7), code['File'](name='b', size=4)]
        self.assertEqual((code['big'](files, 5), code['room'](files)), (['a', 'z'], 16))

    def test_a_kept_table_gives_code(self):
        made = book('drawer', 'Store')
        self.assertEqual(made['open'], [])
        code = running(versions.module(made, 'Store'))
        self.assertEqual([code['size_of']('a'), code['put']('a', 5), code['put']('a', 6), code['put']('b', 1), code['size_of']('a')], [0, 1, 1, 2, 6])

    def test_every_wrong_version_shows_on_an_input_beside_the_rows_own(self):
        for scope in ('Name', 'Pick'):
            made = book('drawer', scope)
            right = running(versions.module(made, scope))
            for op_name, op in made['ops'].items():
                tries = list(itertools.product(*(t or [3, 4, 5, 6, 7, 8] for t in op['takes'])))
                for hole, words, code in versions.changes(op, 0, 0):
                    try:
                        other = running(versions.module(made, scope, {hole: code}))
                    except SyntaxError as error:
                        self.fail(f'{words}: {error}')
                    if op['holes'][hole][1] == code:
                        continue
                    self.assertTrue(any(seen(right[op_name], g) != seen(other[op_name], g) for g in tries), words)

    def test_the_wrong_versions_of_the_new_words(self):
        words = lambda made: {w.split('` ', 1)[1] for o in made['ops'].values() for _, w, _ in versions.changes(o, 0, 0, {})}
        self.assertLessEqual({'without strip', 'without lower', 'not in becomes in'}, words(book('drawer', 'Name')))
        self.assertLessEqual({'f.size >= least is not asked', '>= becomes >', 'not sorted', 'sorted the other way', 'the last one is left out'},
                             words(book('drawer', 'Pick')))
        self.assertLessEqual({'nothing is put in', 'everything else is lost'}, words(book('drawer', 'Store')))

    def test_what_a_row_may_not_say_stays_open(self):
        for code in ('open(x)', 'x.__class__', 'x.pop()', 'eval(x)', 'y', '[y for x in x]', 'sorted(x, foo=1)', 'x if y else 1'):
            self.assertIn('R01.1-One, Declares', one(f'result = {code}')['open'][0][2], code)
        self.assertEqual(one('result = x', when='`x > 1 and (x < 3 or x == 5)`')['open'][0][2][:15], 'R01.1-One, When')

    def test_a_function_with_a_named_argument_is_no_record(self):
        rows = [dict(Kind='Calculation', Declares='`result = Item(id=max(x, default=0), tags=sorted(x, key=lambda y: -y))`', Positive='`f([1]) -> Item(id=1, tags=[1])`')]
        self.assertEqual(declarants.records(rows), ({'Item': ['id', 'tags']}, set()))

    def test_a_record_reads_and_writes_the_same(self):
        found = declarants.case("f([Item(name='a', size=3)]) -> 3")
        self.assertEqual(repr(found[0]), "(('f', [Item(name='a', size=3)]),)")
        self.assertEqual(found, declarants.case("f([Item(name='a', size=3)]) -> 3"))
        self.assertEqual(repr(pickle.loads(pickle.dumps(found[0]))), repr(found[0]))
        self.assertEqual(repr(declarants.case("put(Item(name='a')); ride(fare(3)) -> 3")[0]), "(('put', Item(name='a')), ('ride(fare)', 3))")

    def test_an_input_the_contract_forbids_is_never_tried(self):
        types, takes, empty = declarants.contract("""### Shared types

Identifiers are nonempty strings.

| Type | Definition |
|---|---|
| Id | `string` |
| Kind | `enum{big, small}` |
| Item | `{id: Id; kind: Kind; size: int?}` |

### Typed ports

| Port | Producer | Consumer | Operations |
|---|---|---|---|
| Store | store | user | `get(id: Id): Item; put(item: Item, all: Item[]): int` |
""")
        self.assertEqual((takes, empty), ({'store': {'get': {'id': 'Id'}, 'put': {'item': 'Item', 'all': 'Item[]'}}}, False))
        item = declarants.case("f(Item(id='a', kind='big', size=1)) -> 1")[0][0][1]
        self.assertEqual([*dict.fromkeys(repr(v) for v in declarants.near(item) if declarants.fits(v, 'Item', types, empty))], [
            f"Item(id={i}, kind='big', size={n})" for i, n in (("'a'", 1), ("'a '", 1), ("'A'", 1), ("'a'", 0), ("'a'", 2))])
        self.assertTrue(declarants.fits([item], 'Item[]', types))
        self.assertFalse(declarants.fits('', 'Id', types, empty))

    def test_near_gives_the_value_first_and_leaves_it_alone(self):
        value = [{'a': 1}, {'b': 'x'}]
        found = list(declarants.near(value))
        self.assertEqual((found[0], value), (value, [{'a': 1}, {'b': 'x'}]))
        self.assertIn([{'a': 2}, {'b': 'x'}], found)
        self.assertIn([], found)


EXPECT = [         # app, epoch, wrong versions, mark of everything read and made
    ('parking', 'Duration', 111, '7dbe804e8a380d5b'),
    ('parking', 'Fee', 42, '0a2d83005b5e7419'),
    ('ride-card', 'Fare', 50, '8f8f98530d3286c9'),
    ('ride-card', 'Card', 1105, 'a76a5f76d2dfd237'),
]

if __name__ == '__main__':
    unittest.main()
