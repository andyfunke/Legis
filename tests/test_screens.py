"""Screen rows, with stand-ins for the agents: what can be laid is frozen behind the rules, what cannot is refused once with every
reason, and a screen that stays wrong takes nothing else with it. Codegen's folder is in CODEGEN, the compiler in TYPESCRIPT."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'skills/legis/scripts'))
import english
import holes

SPEC = '''# A list

### Epoch table

| Epoch | Module | Contract |
|---|---|---|
| store | web/store/ | none ~ keeps |
| other | web/other/ | store ~ shows a name |
| front | web/front/ | store ~ shows the items |

### Shared types

| Type | Definition |
|---|---|
| Item | `{id: string; name: string}` |
| Code | `enum{invalid, gone}` |
| Refusal | `{code: Code; detail: string}` |
| Pane | `{dispose: Handler}` |

### Typed ports

| Port | Producer | Consumer | Operations |
|---|---|---|---|
| Store | store | front | `list(): Item[]; remove(id: string): void` |
| Other | other | front | `mount(host: Element): Pane` |
| Front | front | user | `mount(host: Element): Pane; label(name: string): string` |

### Interface use

| Consumer | Producer | Port | Operations used |
|---|---|---|---|
| front | store | Store | list, remove |
| front | other | Other | mount |

### Ownership

| Epoch | Language | Exclusive writable path |
|---|---|---|
| store | typescript | web/store/ |
| other | typescript | web/other/ |
| front | typescript | web/front/ |
'''
DRAWN = [dict(operation='mount', text='`mount(host)` shows a line with its name for each item.'),
         dict(operation='mount', text='In `mount(host)` the button of a line removes its item.')]
RULED = [dict(operation='label', text='`label(name)` answers the name without blanks around it.')]
RULES = dict(rows=[dict(sentence=3, operation='label(name)', kind='Calculation', when='-', declares='result = name.strip()')])
CASES = dict(cases=[dict(sentence=3, positive="label(' a') -> 'a'", adverse="label(' b') -> 'b'", invariant="label('a ') -> 'a'", given=[])])
ROWS = [[*r] for r in english.EXAMPLE]                               # the example the agent is shown is laid as it stands


def but(was, now):
    return [now if r == was else r for r in ROWS]


class Place(unittest.TestCase):
    def test_codegen_is_found_beside_legis_when_no_variable_names_it(self):
        with tempfile.TemporaryDirectory() as box, mock.patch.dict(os.environ):
            os.environ.pop('CODEGEN', None)
            box = Path(box).resolve()
            with mock.patch.object(english, 'HERE', box / 'legis/scripts'):
                self.assertIsNone(english.codegen())
                folder = box / 'front'
                (box / 'spec.md').write_text(SPEC)
                self.assertEqual(english.next('front', folder, box / 'spec.md'), ['sentences'])
                self.assertNotIn('acts there', english.tell('sentences', 'front', folder))
                (box / 'codegen/emit').mkdir(parents=True)
                (box / 'codegen/emit/html.py').write_text('')
                self.assertEqual(english.codegen(), box / 'codegen')
                self.assertIn('acts there', english.tell('sentences', 'front', folder))


@unittest.skipUnless(english.codegen(), 'no Codegen')
class Screens(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.at = Path(temp.name)
        self.spec(SPEC)

    def spec(self, text):
        (self.at / 'spec.md').write_text(text)

    def drive(self, *screens, sentences=(*DRAWN, *RULED), none=()):
        """As Horus does it. screens: the replies of the agent that draws, one after the other."""
        folder, went, self.told, self.refused, left = self.at / 'front', [], {}, [], [*screens]
        while steps := english.next('front', folder, self.at / 'spec.md'):
            went.append(steps)
            self.assertLess(len(went), 9, went)
            for step in steps:
                if step in ('ask', 'rows'):
                    told = english.perform(dict(do=step, folder=str(folder), spec=str(self.at / 'spec.md'), feature='front'))
                    self.assertIsNone(told.get('error'), told)
                    continue
                self.told[step] = english.tell(step, 'front', folder)
                say = lambda: json.dumps(dict(sentences=dict(sentences=[*sentences], dropped=[]), rules=RULES, cases=CASES, answers=dict(answers=[
                    dict(run=i, answers=[repr(c.split("'")[1].strip()) for c in q['calls']]) for i, q in enumerate((english.load(folder, 'ask') or dict(questions=[]))['questions'], 1)]))[step]
                                         if step != 'screens' else dict(rows=left.pop(0), none=[*none]))
                try:
                    english.take(step, 'front', folder, say())
                except ValueError as why:
                    self.refused.append(str(why))
                    self.told['again'] = english.tell(step, 'front', folder)
                    english.take(step, 'front', folder, say())
        self.assertEqual(left, [])
        return english.load(folder, 'rows'), went

    def by(self, told):
        return {o['name']: o['by'] for o in holes.settle(SPEC, Path(told['rows']).read_text())['features']['front']['operations']}

    def lay(self, told):
        """What Codegen's own job makes of the frozen rows: the files, and what stays open."""
        out = self.at / 'out'
        run = lambda *c: subprocess.run([sys.executable, *map(str, c)], capture_output=True, text=True, env=dict(os.environ, LEGIS=str(Path(english.__file__).parent)))
        run(Path(english.__file__).parent / 'contracts_gen.py', self.at / 'spec.md', out / 'web')
        (self.at / 'job.json').write_text(json.dumps(dict(emit='typescript', node='front', out=str(out), spec=str(self.at / 'spec.md'), rows=told['rows'])))
        said = json.loads(run(english.codegen() / 'engine.py', self.at / 'job.json').stdout.strip().split('\n')[-1])
        return sorted(said.get('files', ())), [o['spot'] for o in said.get('open', ()) if o['asks'] == 'rule']

    def test_what_draws_asks_for_rows_though_another_feature_draws_the_same_way(self):
        spots = {s['spot']: s['asks'] for s in holes.settle(SPEC)['spots']}
        self.assertEqual(spots['front/mount'], 'rule')

    def test_a_screen_and_a_rule_are_frozen_side_by_side_and_codegen_lays_both(self):
        told, went = self.drive(ROWS)
        self.assertEqual(went, [['sentences'], ['rules', 'cases', 'screens'], ['ask'], ['rows']])
        self.assertEqual((self.refused, self.by(told)['label']), ([], 'row'))
        text = Path(told['rows']).read_text()
        self.assertIn('| S001-front | Screen | - | mount |', text)
        self.assertEqual(self.lay(told), (['web/front/index.ts', 'web/front/screen.ts'], []))
        self.assertEqual({s['operation'] for s in told['left']}, {'mount', 'label'})   # tests of TypeScript are English

    def test_neither_half_hears_of_the_screen_nor_the_screen_of_them(self):
        self.drive(ROWS)
        for step in ('rules', 'cases'):
            self.assertNotIn(DRAWN[0]['text'], self.told[step])
            self.assertIn('3. ' + RULED[0]['text'], self.told[step])
        self.assertNotIn(RULED[0]['text'], self.told['screens'])
        for line in ('store.list(): Item[] | Refusal;', 'interface Item { id: string; name: string; }', 'Await     handler', '2. ' + DRAWN[1]['text']):
            self.assertIn(line, self.told['screens'])
        self.assertIn('acts there', self.told['sentences'])

    def test_a_screen_without_any_rule_asks_for_no_rule(self):
        told, went = self.drive(ROWS, sentences=[*DRAWN, dict(operation=None, text='A line has a button that says Remove.')])
        self.assertNotIn('Rules', Path(told['rows']).read_text())
        self.assertEqual(self.lay(told)[0], ['web/front/index.ts', 'web/front/screen.ts'])
        told, went = self.drive_again(sentences=DRAWN)
        self.assertEqual(went, [['sentences'], ['screens'], ['ask'], ['rows']])
        self.assertEqual(self.lay(told)[1], ['front/label'])

    def drive_again(self, **more):
        for path in (self.at / 'front').glob('*.json'):
            path.unlink()
        return self.drive(ROWS, **more)

    @unittest.skipUnless(os.environ.get('TYPESCRIPT'), 'no TypeScript')
    def test_every_fault_comes_back_with_its_row_and_the_second_reply_mends_them(self):
        bad = but(ROWS[4], ['Await', 'load', 'got', 'store.lists()', '-', 1])
        bad[9] = ['Text', 'alarms', '-', 'trouble', '-', 1]
        told, _ = self.drive(bad, ROWS)
        self.assertEqual(len(self.refused), 1)
        self.assertRegex(self.refused[0], r'- row 10 .*alarms')
        self.assertRegex(self.refused[0], r"- row 5 .*'lists' does not exist")
        self.assertIn('store.lists()', self.told['again'])
        self.assertEqual(self.lay(told)[1], [])

    def test_a_screen_that_stays_wrong_leaves_the_rule_rows_alone(self):
        bad = [r for r in ROWS if r[0] != 'Screen']
        told, _ = self.drive(bad, bad)
        self.assertEqual(self.by(told), dict(mount='open', label='row'))
        self.assertNotIn('## Screens', Path(told['rows']).read_text())
        self.assertIn('Screen row', next(s['why'] for s in told['left'] if s['operation'] == 'mount'))
        self.assertEqual(self.lay(told)[1], ['front/mount'])

    def test_a_sentence_no_row_serves_is_missed_and_one_under_none_leaves_the_screen_open(self):
        told, _ = self.drive([[*r[:5], 1] for r in ROWS], ROWS)
        self.assertIn('sentence 2 is served by no row', self.refused[0])
        for path in (self.at / 'front').glob('*.json'):
            path.unlink()
        told, _ = self.drive([], sentences=(*DRAWN, *RULED), none=[dict(sentence=1, why='a drawing'), dict(sentence=2, why='a drawing')])
        self.assertEqual((self.refused, self.lay(told)[1]), ([], ['front/mount']))

    def test_the_spec_s_own_rule_rows_stay_beside_rows_that_only_draw(self):
        ruled = SPEC + ('\nR01 • Label • front. `label(name)` answers the name without blanks around it.\n\n| Row | Operation | Kind | When | Declares | Positive '
                        '| Adverse twin | Invariant twin | Witness | Unresolved | Source |\n' + '|---' * 11 + "|\n| R01.1-front | `label(name)` | Calculation | - | "
                        "`result = name.strip()` | `label(' a') -> 'a'` | `label(' b') -> 'b'` | `label('a ') -> 'a'` | val | - | `label(name)` answers the name without blanks around it. |\n")
        self.spec(ruled)
        told, _ = self.drive(ROWS, sentences=DRAWN)
        self.assertEqual(self.lay(told)[1], [])

    def test_without_codegen_nobody_is_asked_to_draw(self):
        with mock.patch.object(english, 'codegen', lambda: None):
            folder = self.at / 'none'
            english.next('front', folder, self.at / 'spec.md')
            self.assertNotIn('acts there', english.tell('sentences', 'front', folder))
            english.take('sentences', 'front', folder, json.dumps(dict(sentences=[*DRAWN, *RULED], dropped=[])))
            self.assertEqual(english.next('front', folder), ['rules', 'cases'])


if __name__ == '__main__':
    unittest.main()
