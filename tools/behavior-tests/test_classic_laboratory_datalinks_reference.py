"""Asset-free verification for the original Classic Laboratory help route."""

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
CASE = UI / 'cases/classic-laboratory-datalinks.json'
OBSERVATION = UI / 'observations/smac-gog-classic-laboratory-datalinks.json'
LANDING = UI / 'observations/smac-gog-classic-landing-locations.json'
SIZE = [1024, 768]
ECOLOGY = 'CENTAURI ECOLOGY'
EMPATHY = 'CENTAURI EMPATHY'


class ClassicLaboratoryDatalinksTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(OBSERVATION)
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.trace = cls.output['trace']
        cls.stages = {stage['id']: stage['geometry'] for stage in cls.trace}

    def test_owned_technology_row_changes_graph_without_laboratory_progress(self):
        for stage, card, tab, row in (
            ('laboratory-open', 'BIOGENETICS', 'technology', ECOLOGY),
            ('owned-technology-row-click', ECOLOGY, 'technology', ECOLOGY),
            ('laboratory-bases', ECOLOGY, 'bases', "GAIA'S LANDING"),
        ):
            with self.subTest(stage=stage):
                point = self.stages[stage]
                self.assertEqual((point['technology_card'], point['tab'], point['list_row']['label']), (card, tab, row))
                self.assertEqual(point['graph']['card']['title']['label'], card)
                self.assertEqual([name for name, value in point['tabs'].items() if value['selected']], [tab])
                self.assertEqual(point['breakthrough'], {'tech_cost': 13, 'accumulated': 0})

    def test_context_article_link_history_and_report_lifecycle(self):
        for stage, title in (('context-datalinks', ECOLOGY), ('followed-technology-link', EMPATHY),
                             ('context-back', ECOLOGY)):
            with self.subTest(stage=stage):
                point = self.stages[stage]
                self.assertEqual(point['article']['title'], title)
                self.assertEqual([entry['label'] for entry in point['category_controls'] if entry['selected']],
                                 ['TECH ADVANCES'])
                self.assertEqual([entry['label'] for entry in point['library']['selected_labels']], [title])
                self.assertEqual(set(point['footer']), {'back', 'exit'})
        self.assertEqual(self.stages['context-back']['library']['selected_rows'], [[145, 270, 319, 286]])
        for stage in ('context-exit', 'laboratory-reopened'):
            restored = self.stages[stage]
            self.assertEqual((restored['view'], restored['tab'], restored['technology_card']),
                             ('laboratory', 'technology', 'BIOGENETICS'))
            self.assertEqual(restored, self.stages['laboratory-open'])
        self.assertEqual(self.stages['final-map'], self.stages['initial-map'])

    def test_every_actual_pointer_matches_its_source_measurement(self):
        for action, old, new in zip(self.output['actual_inputs'], self.trace[:-1], self.trace[1:], strict=True):
            self.assertEqual((action['from'], action['to']), (old['id'], new['id']))
            geometry = old['geometry']
            label = action['label']
            if label == 'MENU':
                expected = geometry['buttons'][label]['plate_bounds']
            elif label == 'HQ':
                expected = geometry['headers'][1]['bounds']
            elif label == 'LABORATORIES STATUS...':
                expected, = [row['bounds'] for row in geometry['child']['rows'] if row.get('label') == label]
            elif label == ECOLOGY:
                expected = geometry['list_row']['bounds']
            elif label == 'BASES':
                expected = geometry['tabs']['bases']['bounds']
            elif label in ('DATALINKS', 'CLOSE'):
                choice, = [row for row in geometry['footer'] if row['labels'][0]['label'] == label]
                expected = choice['bounds']
            elif label == EMPATHY:
                expected = geometry['article']['graph']['right_controls'][0]
            else:
                self.assertIn(label, ('BACK', 'EXIT'))
                expected = geometry['footer'][label.lower()]['bounds']
            self.assertEqual(action['bounds'], expected)
            self.assertTrue(physical_bounds(expected, SIZE) and contains(expected, action['input_viewport_point']))

    def test_separate_native_world_and_research_paint_receipts(self):
        reference = self.record['reference']
        self.assertEqual((self.record['repeat'], reference['executable_sha256'], reference['engine_version']),
                         (2, CLASSIC_SHA256, 'wine-11.20'))
        self.assertEqual(self.output['source_landing_sha256'], sha256(LANDING.read_bytes()).hexdigest())
        self.assertEqual((len(self.trace), self.output['ordinary_turn_inputs'], self.output['save_inputs']), (15, 0, 0))
        self.assertEqual(self.output['world_guard'], {
            'covered_faction_slots': list(range(1, 8)), 'bases': 7, 'units': 7, 'map_dimensions': [80, 80],
            'sampled_tile_count': 3200, 'within_run_native_world_matches': True,
        })
        self.assertTrue(all(digest(value) for key, value in reference.items() if key.endswith('_sha256')))
        first, second = reference['independent_capture_receipts']
        self.assertFalse(reference['exact_cross_run_world_match'])
        self.assertNotEqual(first['initial_world_sha256'], second['initial_world_sha256'])
        self.assertNotEqual(first['sampled_tile_sha256'], second['sampled_tile_sha256'])
        lab_phases = {name for name, row in self.stages.items() if row['view'] == 'laboratory'}
        for receipt in (first, second):
            self.assertTrue(all(digest(value) for key, value in receipt.items() if key.endswith('_sha256')))
            self.assertEqual(set(receipt['frame_sha256_by_stage']), set(self.stages))
            self.assertTrue(all(digest(value) for value in receipt['frame_sha256_by_stage'].values()))
            forecasts = receipt['original_forecast_receipts']
            self.assertEqual(set(forecasts), lab_phases)
            self.assertEqual(len({(row['per_turn'], tuple(row['variable_region_sha256'])) for row in forecasts.values()}), 1)
            sites = receipt['all_faction_native_sites']
            self.assertEqual([site['owner_slot'] for site in sites], list(range(1, 8)))
            for site in sites:
                self.assertEqual(site['base_tile_xy'], site['unit_tile_xy'])
                x, y = site['base_tile_xy']
                self.assertTrue(0 <= x < 80 and 0 <= y < 80 and (x + y) % 2 == 0)

    def test_measured_context_control_and_onward_link_in_location_index(self):
        with TemporaryDirectory() as scratch:
            destination = Path(scratch) / 'ui' / 'observations' / OBSERVATION.name
            destination.parent.mkdir(parents=True)
            copyfile(OBSERVATION, destination)
            found = list(locations(Path(scratch), ('rectangle', 'point')))
        self.assertEqual(sha256(OBSERVATION.read_bytes()).hexdigest(),
                         '35082f69c9c982c68ea447250eb315f582d16b013f40f2751e4a1650a79662ec')
        viewport = [row for row in found if row['space'] == VIEWPORT_SPACE]
        native = [row for row in found if row['pointer'].startswith('/reference/independent_capture_receipts/')]
        self.assertTrue(all(row['viewport_size'] == SIZE for row in viewport))
        self.assertEqual(len(native), 28)
        self.assertTrue(all(row['space'] == MAP_TILE for row in native))
        clicks = [row for row in viewport if row['pointer'].endswith('/input_viewport_point')]
        self.assertEqual(len(clicks), 14)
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
        self.assertTrue(any(row['checkpoint'] == 'laboratory-bases' and row.get('bounds') == [265, 510, 511, 530]
                            for row in found))
        self.assertTrue(any(row.get('point') == [799, 181] and row['label'] == EMPATHY for row in found))
