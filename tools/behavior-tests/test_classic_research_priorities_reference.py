"""Asset-free verification for the stock original Classic Research Priorities trace."""

from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, locations
from state_trace.oak_production_milestones_contract import contains, digest, physical_bounds
from ui.classic_menu_locations_original import CLASSIC_SHA256


UI = Path(__file__).with_name('ui')
CASE = UI / 'cases/classic-research-priorities.json'
OBSERVATION = UI / 'observations/smac-gog-classic-research-priorities.json'
LANDING = UI / 'observations/smac-gog-classic-landing-locations.json'
SIZE = [1024, 768]
DISCOVER = 'DISCOVER: ADVANCE OF PURE KNOWLEDGE'
DISCOVER_CHECKBOX = [185, 362, 203, 380]
OK = [182, 436, 839, 456]


class ClassicResearchPrioritiesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(OBSERVATION)
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.trace = cls.output['trace']
        cls.stages = {stage['id']: stage['geometry'] for stage in cls.trace}

    def test_painted_choices_and_confirmation_round_trip(self):
        labels = [
            'EXPLORE: COLONIZATION & POPULATION GROWTH', DISCOVER,
            'BUILD: WEALTH AND INFRASTRUCTURE', 'CONQUER: DIRECT MILITARY APPLICATIONS',
        ]
        for stage, discover in (('initial-priorities', False), ('discover-checked', True),
                                ('reopened-confirmed', True), ('discover-unchecked', False),
                                ('reopened-restored', False)):
            with self.subTest(stage=stage):
                point = self.stages[stage]
                self.assertEqual(point['title']['label'], 'CONFIRM RESEARCH PRIORITIES')
                self.assertEqual(point['bounds'], [176, 259, 847, 430])
                self.assertEqual([row['label'] for row in point['choices']], labels)
                self.assertEqual([row['checked'] for row in point['choices']], [True, discover, False, False])
                self.assertEqual(point['choices'][1]['checkbox_bounds'], DISCOVER_CHECKBOX)
                self.assertEqual([row['label'] for row in point['controls']], ['OK'])
                self.assertEqual(point['controls'][0]['bounds'], OK)
                for row in point['choices']:
                    self.assertEqual(row['checked'], row['highlighted'])
                    if row['checked']:
                        self.assertTrue(physical_bounds(row['checkmark_bounds'], SIZE))
                    else:
                        self.assertIsNone(row['checkmark_bounds'])
        self.assertEqual(self.stages['discover-checked'], self.stages['reopened-confirmed'])
        self.assertEqual(self.stages['initial-priorities'], self.stages['reopened-restored'])

    def test_ok_reveals_map_and_retains_top_level_menu(self):
        for stage in ('confirmed-map', 'restored-map', 'final-ok-map'):
            geometry = self.stages[stage]
            self.assertEqual(geometry['view'], 'map')
            self.assertEqual(len(geometry['root_menu']['headers']), 9)
            self.assertIsNone(geometry['root_menu']['child'])
        self.assertEqual(self.stages['final-map'], self.stages['initial-map'])
        self.assertEqual(self.stages['final-map']['root_menu']['headers'], [])

    def test_every_pointer_is_on_its_measured_original_control(self):
        for action, old, new in zip(self.output['actual_inputs'], self.trace[:-1], self.trace[1:], strict=True):
            self.assertEqual((action['from'], action['to']), (old['id'], new['id']))
            geometry = old['geometry']
            label = action['label']
            if label == 'MENU':
                expected = geometry['buttons'][label]['plate_bounds']
            elif label == 'HQ':
                expected = geometry.get('root_menu', geometry)['headers'][1]['bounds']
            elif label == 'SET RESEARCH PRIORITIES...':
                expected, = [row['bounds'] for row in geometry['child']['rows'] if row.get('label') == label]
                self.assertEqual(expected, [140, 400, 423, 420])
            elif label == DISCOVER:
                expected = geometry['choices'][1]['checkbox_bounds']
                self.assertEqual(action['input_viewport_point'], [194, 371])
            else:
                self.assertEqual(label, 'OK')
                expected = geometry['controls'][0]['bounds']
            self.assertEqual(action['bounds'], expected)
            self.assertTrue(physical_bounds(expected, SIZE) and contains(expected, action['input_viewport_point']))

    def test_source_pins_separate_worlds_and_sampled_integrity(self):
        reference = self.record['reference']
        self.assertEqual((self.record['repeat'], reference['executable_sha256'], reference['engine_version']),
                         (2, CLASSIC_SHA256, 'wine-11.20'))
        self.assertEqual(self.output['source_landing_sha256'], sha256(LANDING.read_bytes()).hexdigest())
        self.assertEqual((len(self.trace), self.output['ordinary_turn_inputs'], self.output['save_inputs']), (14, 0, 0))
        self.assertEqual(self.output['world_guard'], {
            'covered_faction_slots': list(range(1, 8)), 'bases': 7, 'units': 7, 'map_dimensions': [80, 80],
            'sampled_tile_count': 3200, 'within_run_native_world_matches': True,
        })
        self.assertTrue(all(digest(value) for key, value in reference.items() if key.endswith('_sha256')))
        first, second = reference['independent_capture_receipts']
        self.assertFalse(reference['exact_cross_run_world_match'])
        self.assertNotEqual(first['initial_world_sha256'], second['initial_world_sha256'])
        self.assertNotEqual(first['sampled_tile_sha256'], second['sampled_tile_sha256'])
        panel_stages = {name for name, row in self.stages.items() if row['view'] == 'research-priorities'}
        for receipt, backdrop_top in ((first, 252), (second, 245)):
            self.assertEqual(receipt['frame_search_with_backdrop_bounds_by_stage'],
                             dict.fromkeys(panel_stages, [176, backdrop_top, 847, 430]))
            self.assertTrue(all(digest(value) for key, value in receipt.items() if key.endswith('_sha256')))
            self.assertEqual(set(receipt['frame_sha256_by_stage']), set(self.stages))
            self.assertTrue(all(digest(value) for value in receipt['frame_sha256_by_stage'].values()))
            sites = receipt['all_faction_native_sites']
            self.assertEqual([site['owner_slot'] for site in sites], list(range(1, 8)))
            for site in sites:
                self.assertEqual(site['base_tile_xy'], site['unit_tile_xy'])
                x, y = site['base_tile_xy']
                self.assertTrue(0 <= x < 80 and 0 <= y < 80 and (x + y) % 2 == 0)

    def test_original_location_index_keeps_checkbox_state_and_pointer(self):
        with TemporaryDirectory() as scratch:
            destination = Path(scratch) / 'ui' / 'observations' / OBSERVATION.name
            destination.parent.mkdir(parents=True)
            copyfile(OBSERVATION, destination)
            found = list(locations(Path(scratch), ('rectangle', 'point')))
        self.assertEqual(sha256(OBSERVATION.read_bytes()).hexdigest(),
                         '274cd91819d6756d9398fd02ba6dbd17e6a14c87759130b7c4b5b8fc0ed0f2e6')
        viewport = [row for row in found if row['space'] == VIEWPORT_SPACE]
        native = [row for row in found if row['pointer'].startswith('/reference/independent_capture_receipts/')]
        self.assertTrue(all(row['viewport_size'] == SIZE for row in viewport))
        self.assertEqual(len(native), 28)
        self.assertTrue(all(row['space'] == MAP_TILE for row in native))
        self.assertEqual({row['checkpoint']: row['point'] for row in native
                          if row['actor'] == {'kind': 'base', 'owner_slot': 1, 'native_slot': 0}},
                         {'initial-map-run-1': [36, 30], 'initial-map-run-2': [26, 58]})
        clicks = [row for row in viewport if row['pointer'].endswith('/input_viewport_point')]
        self.assertEqual(len(clicks), 13)
        by_pointer = {row['pointer']: row for row in viewport}
        original, repeat = self.record['reference']['independent_capture_receipts']
        for row in clicks:
            index = int(row['pointer'].split('/')[-2])
            action = self.output['actual_inputs'][index]
            control = by_pointer[row['control_pointer']]
            self.assertEqual((row['checkpoint'], row['point'], control['bounds']),
                             (action['from'], action['input_viewport_point'], action['bounds']))
            self.assertEqual(row['viewport_sha256'], original['frame_sha256_by_stage'][action['from']])
            self.assertEqual(row['repeat_viewport_sha256'], repeat['frame_sha256_by_stage'][action['from']])
            self.assertEqual(row['viewport_sha256'], control['viewport_sha256'])
            self.assertEqual(row['repeat_viewport_sha256'], control['repeat_viewport_sha256'])
        self.assertTrue(any(row['checkpoint'] == 'discover-checked' and row.get('bounds') == DISCOVER_CHECKBOX
                            and row['label'] == DISCOVER and row['element_state']['checked'] for row in found))
        self.assertTrue(any(row.get('point') == [194, 371] and row['label'] == DISCOVER for row in found))
