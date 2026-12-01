"""Asset-free original late Rover Formers Solar Collector checks."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_late_rover_solar_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-late-rover-solar.json')


class LateRoverSolarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_pinned_original_two_fresh_trace540_loads(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['primary_seal'], self.fixture['primary_seal'])
        contract.validate(self.output, self.fixture)

    def test_actual_selection_clears_order_and_moves_east(self):
        before, selected, moved = (self.points[key] for key in ('loaded', 'selected', 'moved-east'))
        self.assertEqual(before['input']['click_viewport_point'], [528, 311])
        self.assertEqual(before['camera']['target_tile_xy'], [21, 67])
        self.assertEqual(selected['key'], 'KP_Right')
        self.assertEqual([point['former']['active_selection'] for point in (before, selected, moved)], [False, True, True])
        self.assertEqual([point['former']['order'] for point in (before, selected, moved)], [2, 0, 0])
        self.assertEqual([point['former']['tile_xy'] for point in (before, selected, moved)], [[21, 67], [21, 67], [23, 67]])

    def test_enabled_solar_action_issues_order_with_no_tile_change(self):
        menu, issued = (self.points[key] for key in ('terraform-menu', 'issued'))
        command, = (element for element in menu['locations']['elements'] if element['id'] == 'terrain-2')
        self.assertEqual((command['label'], command['enabled'], command['bounds']),
                         ('CONSTRUCT SOLAR COLLECTOR (4 TURNS)', True, [140, 41, 491, 61]))
        self.assertEqual(menu['input']['click_viewport_point'], [230, 51])
        self.assertEqual(menu['target_tile'], issued['target_tile'])
        self.assertEqual((issued['former']['order'], issued['former']['work'], issued['former']['movement_spent']),
                         (7, 2, 6))

    def test_three_original_years_reach_terrain_completion(self):
        years = [self.points[f'MY{year}'] for year in range(2642, 2645)]
        self.assertEqual([point['native_turn'] for point in years], [542, 543, 544])
        self.assertEqual([point['former']['order'] for point in years], [7, 7, 0])
        self.assertEqual([point['former']['work'] for point in years], [4, 6, 0])
        before, after = (point['target_tile']['items'] for point in years[-2:])
        self.assertEqual(before ^ after, contract.SOLAR_MASK)

    def test_early_completion_and_missing_final_bit_are_rejected(self):
        for index, value in ((-2, 537953346), (-1, 537953282)):
            with self.subTest(stage=index):
                patched = deepcopy(self.output)
                patched['trace'][index]['target_tile']['items'] = value
                with self.assertRaises(ProtocolError):
                    contract.validate(patched, self.fixture)

    def test_index_preserves_menu_bounds_and_completion_tile(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        command, = (item for item in index if item['checkpoint'] == 'terraform-menu'
                    and item['label'] == 'CONSTRUCT SOLAR COLLECTOR (4 TURNS)' and item.get('bounds') == [140, 41, 491, 61])
        self.assertEqual(command['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'MY2644' and row.get('point') == [23, 67]
                            and row['space'] == 'original-map-tile' for row in index))


if __name__ == '__main__':
    unittest.main()
