import json
import pathlib
import subprocess
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
SCRIPT = HERE.parent / 'skills/legis/scripts/holes.py'
sys.path.insert(0, str(SCRIPT.parent))
import holes

SPEC = '''# Two features

### Epoch table

| Epoch | Contract |
|---|---|
| store | none ~ keeps |
| front | store ~ shows |

### Shared types

| Type | Definition |
|---|---|
| Id | `string` |
| Item | `{id: Id; size: int}` |

### Typed ports

| Port | Producer | Consumer | Operations |
|---|---|---|---|
| Store | store | front | `get(id: Id): Item; first(id: Id): Item; count(): int; drop(id: Id): void` |
| Front | front | user | `get(id: Id): Item; show(id: Id): Item; total(): int; title(name: string): string` |

### Interface use

| Consumer | Producer | Port | Operations used |
|---|---|---|---|
| front | store | Store | get, first, count |

### Ownership

| Epoch | Language | Exclusive writable path |
|---|---|---|
| store | python | src/store/ |
| front | typescript | web/front/ |
'''
ROWS = '''
## Rules

R01 • Title • front. A title is the name without blanks around it. It is never longer than 80 characters.

## Rows

| Row | Operation | Kind | When | Declares | Positive | Adverse twin | Invariant twin | Witness | Unresolved | Source |
|---|---|---|---|---|---|---|---|---|---|---|
| R01.1-front | `title(name)` | Calculation | - | `result = name.strip()` | `title(' a') -> 'a'` | `title(' b') -> 'b'` | `title('a ') -> 'a'` | val | - | A title is the name without blanks around it. |

| Epoch | Module | Contract |
|---|---|---|
| front | front.ts | none |
'''


def by(made, name):
    return {o['name']: o['by'] for o in made['features'][name]['operations']}


class Holes(unittest.TestCase):
    def test_a_spec_whose_rows_say_everything_leaves_no_spot(self):
        for name in ('parking', 'ride-card', 'drawer'):
            made = holes.settle((HERE / f'rows/{name}.md').read_text())
            self.assertEqual((made['spots'], made['stops']), ([], []), name)
            self.assertEqual({o['by'] for f in made['features'].values() for o in f['operations']}, {'row'})

    def test_what_the_types_settle_and_what_they_leave(self):
        made = holes.settle(SPEC)
        self.assertEqual(by(made, 'store'), dict.fromkeys(('get', 'first', 'count', 'drop'), 'open'))
        self.assertEqual(by(made, 'front'), dict(get='passes', show='pick', total='pick', title='open'))
        front = made['features']['front']
        self.assertEqual([front[k] for k in ('language', 'path', 'port', 'takes', 'reads', 'opens', 'keeps')],
                         ['typescript', 'web/front/', 'Front', ['store'], ['store'], None, 'open'])
        self.assertEqual(front['operations'][0]['to'], ['store', 'get'])
        self.assertEqual([s for s in made['spots'] if s['spot'].startswith('front/')], [
            dict(spot='front/keeps', asks='keeps', gives=None),
            dict(spot='front/show', asks='pick', gives='Item', choices=[['store', 'get'], ['store', 'first']]),
            dict(spot='front/total', asks='pick', gives='int', choices=[['store', 'count']]),
            dict(spot='front/title', asks='rule', gives='string')])
        self.assertEqual(made['types']['Item'], ['record', [('id', 'Id'), ('size', 'int')]])

    def test_frozen_rows_close_their_spot_and_what_no_row_says_stays_open(self):
        made = holes.settle(SPEC, ROWS)
        self.assertEqual(by(made, 'front')['title'], 'row')
        self.assertEqual(made['features']['front']['operations'][3]['rows'], ['R01.1-front'])
        self.assertEqual(made['spots'][-1], dict(spot='front/words/1', asks='rule', gives=None,
                                                 words='It is never longer than 80 characters.'))
        self.assertEqual(made['stops'], [])

    def test_rows_that_cannot_be_read_stop_their_feature_and_no_other(self):
        made = holes.settle(SPEC, ROWS.replace('name.strip()', 'name.shout()'))
        self.assertEqual(made['stops'], [dict(feature='front', why=['R01.1-front, Declares: `result = name.shout()`'])])
        self.assertEqual(by(made, 'store'), by(holes.settle(SPEC), 'store'))

    def test_how_a_feature_is_opened_is_no_operation(self):
        made = holes.settle((HERE / 'rows/weaving-simulator.md').read_text())['features']['weaving']
        self.assertEqual(made['opens'], "create(LaunchOptions(dataDir='', seed=seed), CardParser)")
        self.assertEqual([o['name'] for o in made['operations']], ['load', 'weave', 'mend', 'unweave', 'state', 'cloth'])
        self.assertEqual(made['operations'][5]['rows'], ['R10.14-weaving', 'R14.5-weaving'])

    def test_what_a_sentence_says_of_create(self):
        rule = '\n## Rules\n\nR02 • Construction • all epochs. Each epoch exports create(one argument per prerequisite). '
        said = lambda clause, rows='': holes.settle(SPEC + rule + clause + '\n', rows)
        plain = said('An argument is never null.')
        self.assertEqual((plain['features']['front']['takes'], plain['features']['front']['told']), (['store'], None))
        made = said('Two exceptions: the edges from store to front serve tests and are not constructor arguments; the rest stays.')['features']['front']
        self.assertEqual((made['takes'], made['reads'], made['told']), ([], [], None))
        self.assertNotIn('passes', [o['by'] for o in made['operations']])
        for clause in ('One exception: front exports create(url: string, token: string) and is a client.', 'The arguments of front are absent in tests.'):
            made = said(clause)
            self.assertEqual(made['features']['front']['told'].rstrip('.'), clause[:-1])
            self.assertEqual({s['spot'].split('/')[0] for s in made['spots'] if s['asks'] == 'code'}, {'front'})
            self.assertIsNone(made['features']['store']['told'])

    def test_the_same_spec_gives_the_same_list(self):
        say = lambda: subprocess.run([sys.executable, '-B', str(SCRIPT), str(HERE / 'rows/ride-card.md')],
                                     capture_output=True, text=True, check=True).stdout
        self.assertEqual(say(), say())
        self.assertEqual(json.loads(say())['features']['Card']['keeps'], 'row')

    def test_a_text_without_features_is_refused(self):
        with self.assertRaises(ValueError):
            holes.settle('# Nothing')


if __name__ == '__main__':
    unittest.main()
