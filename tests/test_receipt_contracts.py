"""Every position has an instruction and a reply contract, and names only known contracts."""
import json
import unittest
from pathlib import Path

REFERENCES = Path(__file__).resolve().parents[1]/'skills/legis/references'
BOOK = json.loads((REFERENCES/'Legis.json').read_text())
FILE = json.loads((REFERENCES/'contracts.json').read_text())
KINDS = {'shape', 'spec', 'evidence', 'authority', 'independence', 'order', 'files', 'limits'}
GATES = ('megistus.test_gate', 'megistus.plan', 'megistus.code', 'megistus.wire_gate',
         'megistus.gates')


def named(entry):
    for part in (entry, entry.get('report', {}), entry.get('healing', {})):
        yield from part.get('contracts', ())
        yield from part.get('blank_contracts', ())


class ReceiptContracts(unittest.TestCase):
    def test_every_position_has_an_entry(self):
        self.assertEqual(set(FILE['positions']), set(BOOK['operators']) | {'megistus.gate_repair'})
        for name, entry in FILE['positions'].items():
            self.assertTrue(entry['instruction'].strip(), name)

    def test_named_contracts_exist(self):
        for entry in list(FILE['positions'].values()) + list(FILE['lovelace'].values()):
            for name in named(entry):
                self.assertIn(name, FILE['contracts'])

    def test_contracts_are_typed(self):
        for name, contract in FILE['contracts'].items():
            self.assertIn(contract['io'], ('in', 'out'), name)
            self.assertIn(contract['kind'], KINDS, name)

    def test_judges_write_nothing(self):
        for name in GATES:
            self.assertNotIn('files', FILE['positions'][name]['reply'])
            self.assertIn('G.readonly', FILE['positions'][name]['contracts'])


if __name__ == '__main__':
    unittest.main()
