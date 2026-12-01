"""Asset-free verification of the original paid and declined Transcend cases."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/crossfire-paid-upheaval.json'
OBSERVATION = UI / 'observations/smacx-gog-2.0-crossfire-paid-upheaval.json'
CITIZEN = UI / 'observations/smacx-gog-2.0-social-engineering-politics.json'
DECLINED = 'gaian-transcend-police-state-upheaval-declined'
PAID = 'gaian-transcend-police-state-upheaval-paid'
ROSTER = {str(owner) for owner in range(1, 8)}


class CrossfirePaidUpheavalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = read_json(CASES)
        cls.record = read_json(OBSERVATION)
        cls.outputs = validate_observations(cls.record, fixture)
        cls.declined = {row['id']: row for row in cls.outputs[DECLINED]['trace']}
        cls.paid = {row['id']: row for row in cls.outputs[PAID]['trace']}

    def test_exact_fresh_fixture_and_all_player_guards(self):
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.record['reference']['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(self.record['reference']['engine_version'], 'wine-11.20')
        self.assertRegex(self.record['reference']['adapter_sha256'], r'^[0-9a-f]{64}$')
        earlier = read_json(CITIZEN)['reference']['sources']['doctrine-loyalty']
        self.assertEqual(self.record['reference']['sources'], earlier)
        self.assertEqual(list(self.declined.values())[:4], list(self.paid.values())[:4])
        for path in (self.declined, self.paid):
            self.assertEqual(len(path), 9)
            human = path['initial-map']['state']['world']['players'][0]
            self.assertEqual(human['owned_tech_ids'], [43])
            for point in path.values():
                state = point['state']
                self.assertEqual(state['difficulty'], 5)
                self.assertEqual(set(state['factions']), ROSTER)
                self.assertEqual({row['owner'] for row in state['world']['bases']}, set(range(1, 8)))
                self.assertEqual({row['owner'] for row in state['world']['units']}, set(range(1, 8)))
                self.assertEqual(len(state['world']['units']), 14)
                self.assertEqual(len(state['world']['bases']), 7)
        for phase in ('held', 'new-year', 'reopened'):
            control, treated = (path[phase]['state'] for path in (self.declined, self.paid))
            self.assertEqual(control['world'], treated['world'])
            self.assertEqual(treated['world']['turn'], 1 if phase == 'held' else 2)
            for owner in ROSTER - {'1'}:
                self.assertEqual(control['factions'][owner], treated['factions'][owner])

    def test_quote_replies_debit_before_activation_and_ledger_clears(self):
        for phase, selection in (('quote-default', 0), ('quote-pay-selected', 1)):
            quote = self.paid[phase]
            self.assertEqual((quote['paint']['quoted_cost'], quote['paint']['quoted_reserves'], quote['paint']['selected']),
                             (40, 111, selection))
            self.assertEqual(quote['state']['factions']['1']['energy'], 111)
            self.assertEqual(quote['state']['factions']['1']['upheaval_cost_paid'], 0)
        self.assertEqual(self.declined['declined-draft']['state']['draft']['models'][0], 1)
        self.assertIsNone(self.declined['cancelled-map']['state']['draft'])
        for path, phase, expected in (
            (self.declined, 'cancelled-map', (111, 0, 0, 0)),
            (self.declined, 'reopened', (112, 0, 0, 0)),
            (self.paid, 'paid-map', (71, 40, 0, 1)),
            (self.paid, 'held', (71, 40, 0, 1)),
            (self.paid, 'reopened', (72, 0, 1, 1)),
        ):
            with self.subTest(checkpoint=phase, treasury=expected[0]):
                social = path[phase]['state']['factions']['1']
                actual = social['energy'], social['upheaval_cost_paid'], social['models'][0], social['pending_models'][0]
                self.assertEqual(actual, expected)
        pending = self.paid['paid-map']['state']['factions']['1']
        active = self.paid['reopened']['state']['factions']['1']
        indexes = (1, 2, 5)
        self.assertEqual([pending['ratings'][i] for i in indexes], [2, 0, -1])
        self.assertEqual([pending['pending_ratings'][i] for i in indexes], [0, 2, 1])
        self.assertEqual(active['ratings'], pending['pending_ratings'])

    def test_actual_quote_focus_controls_and_map_locations_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            copied = directory / 'ui/observations' / OBSERVATION.name
            copied.parent.mkdir(parents=True)
            copyfile(OBSERVATION, copied)
            indexed = [entry for entry in locations(directory, ('rectangle', 'point')) if entry['case'] == PAID]
        for phase, choice in (('quote-default', 'NEVER MIND.'), ('quote-pay-selected', 'PAY 40 ENERGY CREDITS.')):
            selected, = [entry for entry in indexed if entry['checkpoint'] == phase and
                         entry.get('element_state', {}).get('selected')]
            self.assertEqual(selected['label'], choice)
            self.assertEqual(selected['viewport_size'], [1024, 768])
        capital, = [entry for entry in indexed if entry['checkpoint'] == 'paid-map' and
                    entry.get('actor', {}).get('kind') == 'base' and entry['actor']['owner_slot'] == 1]
        self.assertEqual(capital['point'], [38, 70])
        self.assertTrue(any(entry['checkpoint'] == 'police-draft' and entry['label'] == 'UPHEAVAL COST: 40 CREDITS'
                            and entry['space'] == 'viewport-pixels-top-left' for entry in indexed))


if __name__ == '__main__':
    unittest.main()
