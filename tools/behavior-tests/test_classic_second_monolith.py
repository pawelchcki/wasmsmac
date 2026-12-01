import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry
from ui.classic_second_monolith_original import CASES, fingerprint


RECORD = CASES.parent.parent / 'observations/smac-gog-classic-second-monolith.json'
EXECUTABLE = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'


def controls(step):
    return {element['id']: element for element in step['locations']['elements']}


def rover(step, slot):
    return next(unit for unit in step['world']['units'] if unit['slot'] == slot)


class ClassicSecondMonolithTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = read_json(RECORD)
        cls.cases = validate_observations(cls.archive, read_json(CASES))
        cls.stages = {case['choice']: {step['id']: step for step in case['trace']} for case in cls.cases.values()}

    def test_exact_original_source_and_all_faction_locations(self):
        self.assertEqual(self.archive['repeat'], 2)
        reference = self.archive['reference']
        self.assertEqual((reference['kind'], reference['engine_version'], reference['executable_sha256']),
                         ('original-executable', 'wine-11.20', EXECUTABLE))
        self.assertEqual(reference['adapter_sha256'], fingerprint())
        for case in self.cases.values():
            automated = case['choice'] == 'always'
            self.assertEqual((case['space'], case['size']), (VIEWPORT_SPACE, [800, 600]))
            self.assertEqual(case['source']['matched_movement_checkpoints'], 12)
            self.assertEqual(case['source']['matched_editor_checkpoints'], 14)
            self.assertEqual(case['source']['matched_automation_checkpoints'], 12 if automated else 13)
            self.assertEqual(case['rng_fixture']['seed'], 1)
            expected_seeds = {'entry': {'crt': 1, 'game': 1}}
            if not automated:
                expected_seeds['confirmation'] = expected_seeds['entry']
            self.assertEqual(case['rng_fixture']['readback'], expected_seeds)
            for step in case['trace']:
                self.assertEqual([player['slot'] for player in step['world']['players']], list(range(1, 8)))
                self.assertEqual((len(step['world']['bases']), len(step['world']['units'])), (6, 9))
                first = rover(step, 6)
                self.assertEqual((first['x'], first['y'], first['damage'], first['moves_spent']), (28, 18, 0, 6))

    def test_measured_second_rover_selection_and_movement(self):
        for stages in self.stages.values():
            selected = stages['second-rover-selected']
            south = stages['second-rover-south']
            self.assertEqual(selected['input_viewport_point'], [432, 254])
            self.assertEqual(controls(selected)['home']['label'], 'BUNKER 118')
            self.assertEqual(controls(selected)['movement']['label'], 'MOVES: 2')
            self.assertTrue(controls(selected)['rover-card']['selected'])
            self.assertEqual(controls(south)['movement']['label'], 'MOVES: 1')
            self.assertEqual((rover(selected, 2)['y'], rover(south, 2)['y']), (22, 20))
            self.assertEqual((rover(selected, 2)['moves_spent'], rover(south, 2)['moves_spent']), (0, 3))
            self.assertEqual(south['second_rover_fields']['byte_at_36'], 2)

    def test_manual_waits_for_confirmation_and_both_have_same_promotion(self):
        manual = self.stages['investigate']
        default = manual['second-manual-choice']
        focused = manual['second-investigate-focused']
        self.assertTrue(controls(default)['leave']['selected'])
        self.assertTrue(controls(focused)['investigate']['selected'])
        self.assertEqual(default['second_rover_fields'], focused['second_rover_fields'])
        self.assertEqual((default['second_rover_fields']['byte_at_5'], default['second_rover_fields']['byte_at_36']), (0, 2))
        result = manual['second-manual-result']
        self.assertEqual(result['locations']['announced_morale'], 'Veteran (+)')
        manual_map = manual['second-manual-map']
        auto_map = self.stages['always']['second-automatic-map']
        self.assertEqual(auto_map['control'], 'KP_Up')
        for final in (result, manual_map, auto_map):
            self.assertEqual((final['second_rover_fields']['byte_at_5'], final['second_rover_fields']['byte_at_36']), (1, 3))
            actor = rover(final, 2)
            self.assertEqual((actor['x'], actor['y'], actor['damage'], actor['moves_spent']), (28, 18, 0, 6))
        self.assertEqual(manual_map['world'], auto_map['world'])
        self.assertEqual(controls(manual_map)['menu']['bounds'], [10, 363, 116, 377])
        self.assertEqual(controls(auto_map)['commlink']['bounds'], [684, 365, 790, 379])

    def test_original_locations_index_map_and_manual_choice(self):
        for case in self.cases.values():
            geometry = [(kind, phase, space, value) for kind, _, _, phase, space, value in
                        walk_geometry(case, ('rectangle', 'point'))]
            self.assertIn(('point', 'second-rover-selected', VIEWPORT_SPACE, [432, 254]), geometry)
            self.assertIn(('point', case['trace'][-1]['id'], MAP_TILE, [28, 18]), geometry)
            if case['choice'] == 'investigate':
                self.assertIn(('rectangle', 'second-manual-choice', VIEWPORT_SPACE, [153, 272, 644, 291]), geometry)
