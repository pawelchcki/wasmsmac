"""Asset-free verification for the original TRACE680 two-turn Colony Pod trip."""

from collections import Counter
from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import children_of_earth_second_city_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-children-of-earth-second-city.json')


class ChildrenOfEarthSecondCityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_fresh_original_load_source_and_route(self):
        meta = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(meta['engine_version'], 'wine-11.20')
        self.assertEqual(meta['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(meta['replay_source'], self.fixture['save'])
        self.assertEqual(meta['primary_seal'], self.fixture['primary_seal'])
        contract.validate(self.output, self.fixture)

    def test_actual_world_map_and_native_city_context_route(self):
        load, located, returned, menu = (self.points[key] for key in ('loaded', 'located', 'recentered', 'context'))
        self.assertEqual(load['camera']['target_tile_xy'], [16, 60])
        self.assertEqual(load['input'], {'control': 'world-map', 'click_viewport_point': [800, 657]})
        world_map, = (item for item in load['locations']['elements'] if item['id'] == 'world-map')
        self.assertEqual(world_map['bounds'], [780, 599, 1019, 718])
        self.assertEqual(located['camera']['target_tile_xy'], [3, 39])
        self.assertEqual(located['map_input'], {'target_tile_xy': [0, 38], 'click_viewport_point': [384, 288]})
        self.assertEqual(returned['camera']['target_tile_xy'], [0, 38])
        self.assertEqual(returned['map_input'], {'target_tile_xy': [0, 38], 'right_click_viewport_point': [528, 312]})
        activate, = (item for item in menu['locations']['elements'] if item['id'] == 'activate-units-here')
        self.assertEqual((activate['label'], activate['bounds']), ('ACTIVATE UNITS HERE', [529, 333, 782, 353]))
        self.assertEqual(menu['input'], {'control': 'activate-units-here', 'click_viewport_point': [620, 343]})

    def test_original_first_stack_row_selects_the_unhoused_pod(self):
        focused = self.points['pod-highlight']
        rows = [item for item in focused['locations']['elements'] if item['role'] == 'option']
        self.assertEqual(len(rows), 8)
        row, = (item for item in rows if item['selected'])
        self.assertEqual((row['id'], row['label'], row['bounds']), ('row-0', 'VERY GREEN COLONY POD', [265, 236, 429, 251]))
        self.assertEqual(focused['input'], {'control': 'ok', 'click_viewport_point': [360, 569]})
        active = contract.pod_at(self.points['pod-active'], [0, 38], 0, True)
        self.assertEqual((active['native_slot'], active['home_base_slot']), (85, -1))

    def test_spent_movement_deselects_and_each_turn_readies_the_pod(self):
        for step, settled, tile, target, slot in (('first-east', 'ready-MY2782', [2, 38], 682, 84),
                                                   ('second-east', 'ready-MY2783', [4, 38], 683, 82)):
            self.assertEqual(self.points[step]['turn_input'], {'control': 'turn-complete-label', 'click_viewport_point': [890, 584],
                                                               'toward_native_turn': target})
            spent = contract.pod_at(self.points[step], tile, 3, False)
            ready = contract.pod_at(self.points[settled], tile, 0, True)
            self.assertEqual((spent['order'], ready['order'], ready['native_slot']), (0, 0, slot))
        self.assertEqual(self.points['ready-MY2783']['input'], {'key': 'b', 'actor': 82})

    def test_named_second_city_and_consumed_pod(self):
        naming, founded, opened, returned = (self.points[k] for k in ('naming', 'founded', 'new-city', 'map-return'))
        self.assertEqual(naming['name_draft_ocr'], 'RESPLENDENT OAL')
        self.assertEqual([point['modal'] for point in (naming, founded, opened, returned)], [1, 1, 0, 0])
        self.assertEqual(founded['input'], {'control': 'ok', 'click_viewport_point': [511, 432]})
        for point in (founded, opened, returned):
            self.assertEqual([base['name'] for base in point['gaian_bases']], ['Children of Earth', 'Resplendent Oak'])
            base = point['gaian_bases'][1]
            self.assertEqual((base['tile_xy'], base['native_slot'], base['population'], base['workers'], base['project']),
                             ([4, 38], 46, 1, 1, 65))
            self.assertEqual(Counter(unit['design_id'] for unit in point['gaian_units']), {0: 1, 1: 1, 65: 5})

    def test_wrong_movement_or_new_city_site_is_rejected(self):
        wrong = deepcopy(self.output)
        arrival = next(unit for unit in wrong['trace'][10]['gaian_units'] if unit['tile_xy'] == [4, 38])
        arrival['movement_spent'] = 1
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][-1]['gaian_bases'][-1]['tile_xy'] = [6, 38]
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_location_index_includes_native_city_context_and_camera(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        activate, = (row for row in index if row['checkpoint'] == 'context' and row.get('bounds') == [529, 333, 782, 353])
        self.assertEqual(activate['label'], 'ACTIVATE UNITS HERE')
        self.assertEqual(activate['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'new-city' and row.get('bounds') == [377, 590, 648, 614] for row in index))
        self.assertTrue(any(row['checkpoint'] == 'map-return' and row.get('point') == [4, 38] for row in index))


if __name__ == '__main__':
    unittest.main()
