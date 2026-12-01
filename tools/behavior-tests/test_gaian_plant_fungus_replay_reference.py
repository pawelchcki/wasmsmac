"""Asset-free verification for the original TRACE790 Plant Fungus lifecycle."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import gaian_plant_fungus_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-gaian-plant-fungus-replay.json')


class GaianPlantFungusReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_fresh_original_load_and_source_seals(self):
        reference = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['replay_source'], self.fixture['save'])
        self.assertEqual(reference['primary_seals'], self.fixture['primary_seals'])
        contract.validate(self.output, self.fixture)

    def test_icon_focus_clears_hold_before_ok_selects_formers(self):
        picker, focused, active = (self.points[key] for key in ('unit-picker', 'former-focused', 'active'))
        self.assertEqual((picker['modal'], focused['modal'], active['modal']), (1, 1, 0))
        self.assertEqual([point['actor']['order'] for point in (picker, focused, active)], [2, 0, 0])
        self.assertEqual((focused['selection'], active['selection']),
                         ({'mode': 0, 'selected_native_slot': -1}, {'mode': 1, 'selected_native_slot': 140}))
        by_id = lambda point: {element['id']: element for element in point['locations']['elements']}
        self.assertEqual(by_id(picker)['former-icon']['bounds'], [220, 465, 255, 495])
        self.assertEqual(by_id(picker)['icon-focus']['bounds'], [211, 224, 261, 262])
        self.assertEqual(by_id(focused)['icon-focus']['bounds'], [211, 464, 261, 502])
        self.assertEqual(by_id(focused)['ok']['bounds'], [211, 559, 508, 579])

    def test_three_original_north_steps_across_turn_boundary(self):
        route = ('active', 'north-1', 'north-2', 'MY2892', 'site')
        actors = [self.points[key]['actor'] for key in route]
        self.assertEqual([(actor['tile_xy'], actor['movement_spent']) for actor in actors],
                         [([0, 38], 0), ([0, 36], 3), ([0, 34], 6), ([0, 34], 0), ([0, 32], 3)])
        for point in (self.points[key] for key in ('active', 'north-1', 'MY2892')):
            self.assertEqual(point['key_input']['key'], 'KP_Up')
            self.assertEqual(point['key_input']['actor'], point['actor']['native_slot'])
        self.assertTrue(all(actor['home_base_slot'] == 44 for actor in actors))

    def test_actual_plant_fungus_confirmation_and_finished_terrain(self):
        menu, warning, focused = (self.points[key] for key in ('terraform-menu', 'replace-farm', 'replace-farm-focused'))
        plant, = (element for element in menu['locations']['elements'] if element['id'] == 'plant-fungus')
        self.assertEqual((plant['label'], plant['bounds'], plant['enabled']),
                         ('PLANT FUNGUS (6 TURNS)', [140, 221, 491, 241], True))
        for point, expected in ((warning, 'cancel-action'), (focused, 'continue')):
            selected, = (item for item in point['locations']['elements'] if item.get('selected'))
            self.assertEqual(selected['id'], expected)
        self.assertEqual(focused['pointer_input'], {'control': 'ok', 'click_viewport_point': [510, 402]})
        action = self.output['trace'][14:]
        self.assertEqual([point['actor']['work'] for point in action], [2, 4, 6, 8, 10, 0])
        before, after = (point['route_tiles'][-1]['items'] for point in (action[0], action[-1]))
        self.assertEqual((before, after), (0x20108402, 0x20100422))
        self.assertEqual(before ^ after, contract.FARM | contract.FUNGUS)
        self.assertEqual(action[-1]['actor']['order'], 0)
        self.assertEqual(sum('uninterrupted_focus' in point for point in self.points.values()), 8)
        self.assertNotIn('pointer_input', action[-1])

    def test_wrong_home_or_premature_fungus_is_rejected(self):
        wrong = deepcopy(self.output)
        wrong['trace'][7]['actor']['home_base_slot'] = 45
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][16]['route_tiles'][-1]['items'] = 0x20100422
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_original_location_index_includes_plant_and_completion(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        fungus, = (row for row in index if row['checkpoint'] == 'MY2897' and row.get('label') == 'XENOFUNGUS')
        self.assertEqual(fungus['bounds'], [147, 653, 211, 664])
        self.assertEqual(fungus['viewport_size'], [1024, 768])
        for checkpoint, xy in (('capital-located', [384, 288]), ('unit-picker', [237, 484]),
                               ('terraform-menu', [315, 231]), ('replace-farm-focused', [510, 402]),
                               ('MY2897', [0, 32])):
            self.assertTrue(any(row['checkpoint'] == checkpoint and row.get('point') == xy for row in index))


if __name__ == '__main__':
    unittest.main()
