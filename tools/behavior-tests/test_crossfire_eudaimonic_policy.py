"""Asset-free checks for the original Eudaimonic selection and city yield."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations


UI = Path(__file__).with_name('ui')
OBSERVATION = UI / 'observations/smacx-gog-2.0-crossfire-eudaimonic-policy.json'
OLD = UI / 'observations/smacx-gog-2.0-crossfire-paid-upheaval.json'
EFFECT_FIELDS = ('energy_intake', 'energy_intake_2', 'energy_surplus', 'labs_total')


def policy(state):
    own = state['factions']['1']
    return own['energy'], own['upheaval_cost_paid'], own['models'][3], own['pending_models'][3]


def city_values(state):
    base = state['city_economies'][0]
    return base['energy_intake'], base['economy_total'], base['labs_total']


class CrossfireEudaimonicPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = read_json(UI / 'cases/crossfire-eudaimonic-policy.json')
        cls.cases = fixture['cases']
        cls.record = read_json(OBSERVATION)
        verified = validate_observations(cls.record, fixture)
        cls.control, cls.paid = ({point['id']: point for point in verified[case['id']]['trace']} for case in cls.cases)
        cls.models = [verified[case['id']]['model'] for case in cls.cases]

    def test_native_model_prerequisite_exact_reference_and_all_actor_guards(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['paid_reference_sha256'], sha256(OLD.read_bytes()).hexdigest())
        self.assertRegex(metadata['sources']['stock_rules_sha256'], r'^[0-9a-f]{64}$')
        model = {'category': 'Future Society', 'initial_name': 'None', 'selected_name': 'Eudaimonic',
                 'model': 2, 'prerequisite_id': 54, 'prerequisite_name': 'Eudaimonia'}
        self.assertEqual(self.models, [model, model])
        self.assertEqual(list(self.control.values())[:4], list(self.paid.values())[:4])
        for branch in (self.control, self.paid):
            self.assertEqual(len(branch), 9)
            for point in branch.values():
                state = point['state']
                world = state['world']
                self.assertEqual(state['difficulty'], 5)
                self.assertEqual(world['players'][0]['owned_tech_ids'], [43, 54])
                self.assertEqual(len(world['players']), 7)
                self.assertEqual(len(world['units']), 14)
                self.assertEqual(len(world['bases']), 7)
                self.assertEqual(len(state['city_economies']), 7)
                self.assertEqual(len(state['factions']), 7)

    def test_draft_recomputes_original_city_then_cancel_restores_previous_output(self):
        opened, drafted, declined, cancelled = (self.control[phase]['state'] for phase in
                                                ('opened', 'eudaimonic-draft', 'declined-draft', 'cancelled-map'))
        self.assertEqual([city_values(point) for point in (opened, drafted, declined, cancelled)],
                         [(2, 1, 1), (3, 1, 2), (3, 1, 2), (2, 1, 1)])
        self.assertEqual([policy(point) for point in (opened, drafted, declined, cancelled)], [(111, 0, 0, 0)] * 4)
        self.assertEqual(drafted['draft']['models'], [0, 0, 0, 2])
        self.assertEqual(drafted['draft']['ratings'], [2, 2, 0, 0, -3, -1, 2, 1, 0, 2, 0])
        self.assertEqual(self.control['quote-default']['paint']['quoted_cost'], 40)
        self.assertEqual(self.control['opened']['paint']['breakthrough_turns'], 10)
        self.assertEqual(self.control['eudaimonic-draft']['paint']['breakthrough_turns'], 5)

    def test_payment_activation_and_actual_extra_lab_through_ordinary_year(self):
        immediate = self.paid['paid-map']['state']
        active, baseline = (route['new-year']['state'] for route in (self.paid, self.control))
        self.assertEqual(policy(immediate), (71, 40, 0, 2))
        self.assertEqual(policy(active), (72, 0, 2, 2))
        self.assertEqual(policy(baseline), (112, 0, 0, 0))
        self.assertEqual(active['world']['turn'], 2)
        self.assertEqual(active['factions']['1']['ratings'], immediate['factions']['1']['pending_ratings'])
        world = deepcopy(baseline['world'])
        self.assertEqual(world['players'][0]['research_target'], 6)
        self.assertEqual(world['players'][0]['research_accumulated'], 1)
        world['players'][0]['research_accumulated'] = 2
        self.assertEqual(active['world'], world)
        self.assertEqual(city_values(active), (3, 1, 2))
        self.assertEqual(city_values(baseline), (2, 1, 1))
        cities = deepcopy(baseline['city_economies'])
        for field in EFFECT_FIELDS:
            cities[0][field] += 1
        self.assertEqual(active['city_economies'], cities)
        for owner in ('2', '3', '4', '5', '6', '7'):
            self.assertEqual(active['factions'][owner], baseline['factions'][owner])

    def test_actual_future_society_choices_and_native_positions_are_indexed(self):
        rows = [item for item in self.paid['eudaimonic-draft']['paint']['elements'] if item.get('parent') == 'future-society'
                and 'index' in item]
        self.assertEqual([(row['index'], row['available'], row['selected']) for row in rows],
                         [(0, True, False), (1, False, False), (2, True, True), (3, False, False)])
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            copied = directory / 'ui/observations' / OBSERVATION.name
            copied.parent.mkdir(parents=True)
            copyfile(OBSERVATION, copied)
            indexed = [entry for entry in locations(directory, ('rectangle', 'point')) if entry['case'] == self.cases[1]['id']]
        selected, = [entry for entry in indexed if entry['checkpoint'] == 'reopened' and entry['label'] == 'EUDAIMONIC'
                     and entry.get('element_state', {}).get('selected')]
        self.assertEqual(selected['viewport_size'], [1024, 768])
        self.assertEqual(selected['bounds'], [436, 449, 582, 469])
        self.assertEqual(selected['space'], 'viewport-pixels-top-left')
        capital, = [entry for entry in indexed if entry['checkpoint'] == 'new-year'
                    and entry.get('actor', {}).get('kind') == 'base' and entry['actor']['owner_slot'] == 1]
        self.assertEqual(capital['point'], [38, 70])


if __name__ == '__main__':
    unittest.main()
