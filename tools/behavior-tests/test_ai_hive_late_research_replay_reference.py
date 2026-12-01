"""Asset-free verification for the original TRACE750 Hive research replay."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_hive_late_research_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-hive-late-research-replay.json')


class HiveLateResearchReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}
        cls.years = [cls.points[f'MY{y}'] for y in cls.fixture['years']]

    def test_exact_fresh_original_load_and_source_seals(self):
        reference = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['replay_source'], self.fixture['save'])
        self.assertEqual(reference['primary_seals'], self.fixture['primary_seals'])
        contract.validate(self.output, self.fixture)

    def test_all_seven_factions_and_the_hive_lab_variation(self):
        self.assertTrue(all([row['owner_slot'] for row in point['research']] == list(range(1, 8))
                            for point in self.output['trace']))
        hive = [point['research'][1] for point in self.years]
        primary = [point['uninterrupted_research'][1] for point in self.years]
        self.assertEqual([row['accumulated'] for row in hive],
                         [1332, 631, 1579, 853, 131, 1071, 351, 1690, 909, 160, 1138])
        self.assertEqual([row['accumulated'] for row in primary],
                         [1332, 631, 1579, 855, 110, 1041, 298, 1690, 902, 146, 1120])
        inventory = hive[0]['owned_tech_ids']
        self.assertEqual(len(inventory), 86)
        self.assertIn(88, inventory)
        self.assertTrue(all(row['target_id'] == 88 and row['owned_tech_ids'] == inventory
                            for row in hive + primary))

    def test_real_gaian_hold_and_progenitor_psych_award(self):
        initial, pending, chooser, after, end = (self.points[key] for key in
            ('MY2851', 'progenitor-psych', 'research-chooser', 'after-research', 'MY2861'))
        self.assertEqual(initial['hold_commands'], [{'key': 'h', 'actor': {
            'native_slot': 91, 'owner_slot': 1, 'tile_xy': [4, 38], 'design_id': 64, 'home_base_slot': 45,
            'order': 0, 'movement_spent': 0}, 'new_order': 2}])
        self.assertEqual([(point['native_turn'], point['modal']) for point in (pending, chooser, after)],
                         [(758, 1), (758, 1), (758, 0)])
        self.assertEqual(pending['research_click'], {'control': 'ok', 'click_viewport_point': [512, 658]})
        self.assertEqual(chooser['research_click'], {'control': 'card-0-4', 'click_viewport_point': [879, 278]})
        labels = [element['label'] for element in chooser['locations']['elements'] if element['role'] == 'option']
        self.assertEqual(labels, ['SECRETS OF THE HUMAN BRAIN', 'ORBITAL SPACEFLIGHT', 'SILKSTEEL ALLOYS',
                                  'ADAPTIVE ECONOMICS', 'ORGANIC SUPERLUBRICANT'])
        self.assertEqual(set(end['research'][0]['owned_tech_ids']) - set(initial['research'][0]['owned_tech_ids']), {78})
        self.assertEqual([(point['research'][0]['target_id'], point['research'][0]['accumulated']) for point in
                          (pending, after, end)], [(-1, 110), (68, 0), (68, 18)])

    def test_headquarters_projects_and_actor_totals(self):
        last = self.years[-1]
        self.assertEqual(last['headquarters'], [
            {'native_slot': 0, 'owner_slot': 2, 'tile_xy': [1, 3], 'name': 'The Hive'},
            {'native_slot': 44, 'owner_slot': 1, 'tile_xy': [0, 38], 'name': 'Children of Earth'}])
        installation, = (project for project in last['installed_projects'] if project['registry_index'] == 12)
        self.assertEqual(installation, {'registry_index': 12, 'native_slot': 8, 'owner_slot': 2, 'tile_xy': [31, 1]})
        self.assertEqual(last['registry_locations'][12], 8)
        self.assertTrue(all(self.points[key]['uninterrupted_registry_matches']
                            for key in ('MY2851', 'progenitor-psych', 'MY2861')))
        self.assertTrue(all(sum(point['counts']['bases'].values()) == 46 for point in self.years))
        self.assertEqual(last['counts']['units'], {'1': 9, '2': 98, '3': 0, '4': 0, '5': 0, '6': 0, '7': 0})

    def test_wrong_hive_target_or_project_location_is_rejected(self):
        wrong = deepcopy(self.output)
        wrong['trace'][7]['research'][1]['target_id'] = 86
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][-1]['installed_projects'][0]['tile_xy'] = [0, 38]
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_original_location_index_includes_both_measured_modal_inputs(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        card, = (row for row in index if row['checkpoint'] == 'research-chooser'
                 and row.get('label') == 'ORGANIC SUPERLUBRICANT' and row.get('bounds', [None])[0] == 791)
        self.assertEqual(card['bounds'], [791, 206, 970, 587])
        self.assertEqual(card['viewport_size'], [1024, 768])
        for checkpoint, xy in (('progenitor-psych', [512, 658]), ('research-chooser', [879, 278]),
                               ('MY2860', [890, 584]), ('MY2861', [31, 1]), ('MY2861', [0, 38])):
            self.assertTrue(any(row['checkpoint'] == checkpoint and row.get('point') == xy for row in index))


if __name__ == '__main__':
    unittest.main()
