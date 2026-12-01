"""Asset-free verification for the original road-first Mag Tube trace."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import gaian_road_mag_tube_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-gaian-road-mag-tube-replay.json')


class RoadMagTubeReplayTests(unittest.TestCase):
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
        load = contract.elements(self.output['load']['selector'])
        self.assertEqual(load['file-row']['bounds'], [359, 230, 664, 246])
        self.assertEqual(load['file-row']['label'], 'TRACE890.SAV')
        contract.validate(self.output, self.fixture)

    def test_full_menu_delta_shows_direct_and_route_to_tubes_separately(self):
        before, after = (self.points[key] for key in ('pre-road-menu', 'post-road-menu'))
        no_road = contract.menu(before, 34)
        roaded = contract.menu(after, 35)
        self.assertNotIn('BUILD MAG TUBE (3 TURNS)', no_road)
        self.assertEqual((no_road['CONSTRUCT TUBE TO']['bounds'], roaded['CONSTRUCT TUBE TO']['bounds']),
                         ([140, 521, 491, 541], [140, 541, 491, 561]))
        self.assertEqual((no_road['BUILD ROAD (1 TURNS)']['index'], roaded['BUILD MAG TUBE (3 TURNS)']['index']),
                         (6, 7))
        self.assertEqual([sum(row.get('separator', False) for row in point['menu']['child']['rows'])
                          for point in (before, after)], [6, 6])
        self.assertEqual(before['pointer_input']['click_viewport_point'], [315, 131])
        self.assertEqual(after['pointer_input']['click_viewport_point'], [315, 151])

    def test_actual_activation_and_second_menu_input_are_located(self):
        context, active, before, retry = (self.points[key] for key in (
            'context', 'active', 'road-ready', 'post-road-first-click'))
        self.assertEqual(contract.elements(context)['activate']['bounds'], [385, 205, 638, 225])
        self.assertEqual(context['pointer_input']['click_viewport_point'], [511, 215])
        self.assertEqual(active['actor']['order'], 0)
        self.assertEqual(active['selection']['selected_native_slot'], active['actor']['native_slot'])
        self.assertFalse(retry['menu_visible'])
        self.assertTrue(contract.elements(retry)['menu']['highlighted'])
        self.assertEqual((retry['actor'], retry['selection'], retry['site']),
                         (before['actor'], before['selection'], before['site']))
        self.assertEqual(before['pointer_input'], retry['pointer_input'])

    def test_same_tile_immediate_road_native_work_and_later_movement_reset(self):
        keys = ('site-located', 'active', 'road-applied', 'road-ready', 'tube-assigned', 'tube-upkeep',
                'tube-completed', 'movement-ready')
        points = [self.points[key] for key in keys]
        self.assertEqual([(point['native_turn'], point['actor']['order'], point['actor']['movement_spent'],
                           point['actor']['work'], point['site']['items']) for point in points],
                         [(891, 2, 0, 0, 0x20108402), (891, 0, 0, 0, 0x20108402), (891, 0, 6, 0, 0x20108406),
                          (892, 0, 0, 0, 0x20108406), (892, 10, 6, 2, 0x20108406), (893, 10, 6, 4, 0x20108406),
                          (894, 0, 6, 0, 0x2010840E), (895, 0, 0, 0, 0x2010840E)])
        self.assertTrue(all(point['actor']['tile_xy'] == [0, 32] and point['actor']['home_base_slot'] == 39 and
                            point['actor']['design_id'] == 70 and point['actor']['native_slot'] == 92 for point in points))
        self.assertEqual([point['native_counts']['actors'] for point in points], [246, 246, 246, 250, 250, 259, 264, 268])
        for point in points:
            self.assertEqual(point['site']['items'], point['uninterrupted_focus']['items'])
            self.assertEqual(point['actor']['work'], point['uninterrupted_focus']['work'])
        self.assertEqual([contract.elements(point)['moves']['label'] for point in points[-2:]],
                         ['ALREADY MOVED', 'MOVES:2'])
        self.assertEqual(contract.elements(points[-2])['terrain-improvements']['bounds'], [147, 667, 234, 678])

    def test_wrong_tile_or_premature_movement_and_missing_separator_fail(self):
        mutations = (
            ('movement-ready', lambda point: point['actor'].update(tile_xy=[2, 32])),
            ('tube-completed', lambda point: point['actor'].update(movement_spent=0)),
            ('pre-road-menu', lambda point: point['menu']['child']['rows'].pop()),
        )
        for key, mutate in mutations:
            with self.subTest(key=key):
                wrong = deepcopy(self.output)
                mutate(next(point for point in wrong['trace'] if point['id'] == key))
                with self.assertRaises(ProtocolError):
                    contract.validate(wrong, self.fixture)

    def test_location_index_includes_native_tile_and_both_late_menu_clicks(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'post-road-menu' and row.get('label') == 'BUILD MAG TUBE (3 TURNS)' and
                            row.get('bounds') == [140, 141, 491, 161] and row['viewport_size'] == [1024, 768]
                            for row in index))
        for phase, xy in (('site-located', [384, 144]), ('context', [511, 215]), ('pre-road-menu', [315, 131]),
                          ('post-road-menu', [315, 151]), ('tube-completed', [890, 584]), ('movement-ready', [0, 32])):
            self.assertTrue(any(row['checkpoint'] == phase and row.get('point') == xy for row in index))
        mouse = [row for row in index if row['pointer'].endswith(('/pointer_input/click_viewport_point',
                                                                 '/pointer_input/right_click_viewport_point'))]
        expected = {}
        for i, stage in enumerate(self.output['trace']):
            action = stage.get('pointer_input', {})
            for key in ('click_viewport_point', 'right_click_viewport_point'):
                if key in action:
                    expected[f'/observations/0/output/trace/{i}/pointer_input/{key}'] = (stage['id'], action[key])
        self.assertEqual(len(mouse), 14)
        self.assertEqual({row['pointer']: (row['checkpoint'], row['point']) for row in mouse}, expected)
        self.assertTrue(all(row['viewport_size'] == [1024, 768] for row in mouse))


if __name__ == '__main__':
    unittest.main()
