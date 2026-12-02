"""Check the asset-free original stock Classic waiting-slot Replace trace."""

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
CASE = UI / 'cases/classic-queue-replace.json'
OBSERVATION = UI / 'observations/smac-gog-classic-queue-replace.json'
LANDING = UI / 'observations/smac-gog-classic-landing-locations.json'
SIZE = [1024, 768]
BEFORE_REPLACE = [2, 0]
AFTER_REPLACE = [2, 1]
WAITING_GLYPH = [149, 615, 223, 626]
REPLACE_CONTROL = [409, 505, 509, 525]
CANCEL_CONTROL = [718, 505, 818, 525]


class ClassicQueueReplaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(OBSERVATION)
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.trace = cls.output['trace']
        cls.stages = {stage['id']: stage for stage in cls.trace}

    def test_painted_and_native_queue_replace_cancel_and_commit(self):
        expectations = (
            ('stock-city', [], None, None),
            ('scout-inserted', [2], 2, 0),
            ('two-wait-draft', BEFORE_REPLACE, 3, 1),
            ('two-wait-ok', BEFORE_REPLACE, None, None),
            ('second-slot-opened', BEFORE_REPLACE, 2, 1),
            ('replace-formers-focused', BEFORE_REPLACE, 2, 2),
            ('replace-result', AFTER_REPLACE, 2, 2),
            ('replace-canceled', BEFORE_REPLACE, None, None),
            ('second-slot-reopened', BEFORE_REPLACE, 2, 1),
            ('replace-formers-refocused', BEFORE_REPLACE, 2, 2),
            ('replacement-for-ok', AFTER_REPLACE, 2, 2),
            ('replace-confirmed', AFTER_REPLACE, None, None),
            ('reopened-city', AFTER_REPLACE, None, None),
        )
        design_names = ('Colony Pod', 'Formers', 'Scout Patrol')
        for stage, waiting, focus_slot, focus_card in expectations:
            with self.subTest(stage=stage):
                point = self.stages[stage]
                native = point['native_queue']
                geometry = point['geometry']
                rows = geometry['queue']
                self.assertEqual(native['size'], len(waiting))
                self.assertEqual(native['waiting_ids'], waiting)
                self.assertEqual(native['waiting_names'], [design_names[item] for item in waiting])
                self.assertEqual(rows['waiting'], [name.upper() for name in native['waiting_names']])
                self.assertEqual([row['item'] for row in rows['rows']], rows['waiting'] + [None] * (8 - len(waiting)))
                self.assertEqual(rows['focused_slot'], focus_slot)
                if focus_slot is not None:
                    self.assertTrue(physical_bounds(rows['rows'][focus_slot - 1]['focus_bounds'], SIZE))
                if focus_card is not None:
                    cards = geometry['picker']['cards']
                    self.assertEqual(geometry['picker']['focus'], focus_card)
                    self.assertEqual([card['index'] for card in cards if card['focus_outline']], [focus_card])
                    self.assertEqual([card['option']['label'] for card in cards if card['option']],
                                     ['SCOUT PATROL', 'COLONY POD', 'FORMERS', 'STOCKPILE ENERGY', 'THE WEATHER PARADIGM'])
        for point in self.trace:
            self.assertEqual((point['native_queue']['owner'], point['native_queue']['base_slot'],
                              point['native_queue']['current'], point['native_queue']['current_name'],
                              point['native_queue']['minerals']), (1, 0, 1, 'Formers', 12))
        self.assertEqual(self.stages['return-map']['native_queue']['waiting_ids'], AFTER_REPLACE)

    def test_actual_inputs_use_measured_source_geometry(self):
        for event, previous, following in zip(self.output['actual_inputs'], self.trace[:-1], self.trace[1:], strict=True):
            self.assertEqual((event['from'], event['to']), (previous['id'], following['id']))
            geometry = previous['geometry']
            if 'key' in event:
                self.assertEqual((event['key'], geometry['view']), ('Enter', 'map'))
                continue
            label = event['label']
            if label == 'CLOSE':
                bounds = geometry['guide']['buttons']['tour-close']['plate_bounds']
            elif label == 'City OK':
                bounds = geometry['ok_bounds']
            elif label == 'QUEUE':
                bounds = geometry['queue']['button']['bounds']
            elif label.startswith('waiting-row-2'):
                bounds = geometry['queue']['rows'][1]['label']['bounds']
                self.assertEqual(bounds, WAITING_GLYPH)
            elif label in ('REPLACE', 'CANCEL', 'INSERT', 'OK'):
                bounds = geometry['picker']['buttons'][label.lower()]['bounds']
            else:
                row, = (card for card in geometry['picker']['cards']
                        if card['option'] and card['option']['label'] == label)
                bounds = row['bounds']
            self.assertEqual(event['bounds'], bounds)
            self.assertTrue(physical_bounds(bounds, SIZE) and contains(bounds, event['input_viewport_point']))
        for label, bounds, point, expected_targets in (
            ('REPLACE', REPLACE_CONTROL, [459, 515], ['replace-result', 'replacement-for-ok']),
            ('CANCEL', CANCEL_CONTROL, [768, 515], ['replace-canceled']),
        ):
            actions = [item for item in self.output['actual_inputs'] if item.get('label') == label]
            self.assertEqual([item['to'] for item in actions], expected_targets)
            self.assertTrue(all(item['bounds'] == bounds and item['input_viewport_point'] == point for item in actions))

    def test_original_provenance_and_independent_world_guards(self):
        ref = self.record['reference']
        self.assertEqual((self.record['repeat'], ref['executable_sha256'], ref['engine_version']),
                         (2, CLASSIC_SHA256, 'wine-11.20'))
        self.assertEqual(self.output['source_landing_sha256'], sha256(LANDING.read_bytes()).hexdigest())
        self.assertEqual((len(self.trace), self.output['ordinary_turn_inputs'], self.output['save_inputs']), (19, 0, 0))
        self.assertTrue(all(digest(value) for key, value in ref.items() if key.endswith('_sha256')))
        self.assertEqual(self.output['world_guard'], {
            'covered_faction_slots': list(range(1, 8)), 'bases': 7, 'units': 7, 'map_dimensions': [80, 80],
            'sampled_tile_count': 3200, 'unrelated_world_matches_own_original_before': True,
        })
        first, second = ref['independent_capture_receipts']
        self.assertFalse(ref['exact_cross_run_world_match'])
        self.assertNotEqual(first['initial_world_sha256'], second['initial_world_sha256'])
        self.assertNotEqual(first['sampled_tile_sha256'], second['sampled_tile_sha256'])
        for capture, local_tile in ((first, [56, 30]), (second, [31, 47])):
            self.assertTrue(all(digest(value) for key, value in capture.items() if key.endswith('_sha256')))
            sites = capture['all_faction_native_sites']
            self.assertEqual([site['owner_slot'] for site in sites], list(range(1, 8)))
            self.assertEqual(sites[0]['base_tile_xy'], local_tile)
            for site in sites:
                self.assertEqual(site['base_tile_xy'], site['unit_tile_xy'])
                x, y = site['base_tile_xy']
                self.assertTrue(0 <= x < 80 and 0 <= y < 80 and (x + y) % 2 == 0)
            for field in ('world_sha256_by_stage', 'frame_sha256_by_stage'):
                self.assertEqual(set(capture[field]), set(self.stages))
                self.assertTrue(all(digest(value) for value in capture[field].values()))
            world = capture['world_sha256_by_stage']
            self.assertEqual(world['two-wait-ok'], world['replace-canceled'])
            self.assertEqual(world['replace-confirmed'], world['reopened-city'])

    def test_original_location_index_links_replace_control_and_row(self):
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            file = root / 'ui' / 'observations' / OBSERVATION.name
            file.parent.mkdir(parents=True)
            copyfile(OBSERVATION, file)
            found = list(locations(root, ('rectangle', 'point')))
        self.assertEqual(sha256(OBSERVATION.read_bytes()).hexdigest(),
                         'e2bfe5d4526b9cea9fb4a3d762987aba4bf0405c9a837cce5abcb96b222658e1')
        viewport = [row for row in found if row['space'] == VIEWPORT_SPACE]
        native = [row for row in found if row['space'] == MAP_TILE]
        self.assertTrue(all(row['viewport_size'] == SIZE for row in viewport))
        self.assertEqual(len(native), 28)
        actors = {row['checkpoint']: row['point'] for row in native
                  if row['actor'] == {'kind': 'base', 'owner_slot': 1, 'native_slot': 0}}
        self.assertEqual(actors, {'initial-map-run-1': [56, 30], 'initial-map-run-2': [31, 47]})
        by_pointer = {row['pointer']: row for row in viewport}
        clicks = [row for row in viewport if row['kind'] == 'point']
        self.assertEqual(len(clicks), 16)
        actions = {i: action for i, action in enumerate(self.output['actual_inputs']) if 'input_viewport_point' in action}
        refs = self.record['reference']['independent_capture_receipts']
        for row in clicks:
            index = int(row['pointer'].split('/')[-2])
            action = actions[index]
            control = by_pointer[row['control_pointer']]
            self.assertEqual((row['checkpoint'], row['point'], control['bounds']),
                             (action['from'], action['input_viewport_point'], action['bounds']))
            self.assertEqual(row['viewport_sha256'], refs[0]['frame_sha256_by_stage'][action['from']])
            self.assertEqual(row['repeat_viewport_sha256'], refs[1]['frame_sha256_by_stage'][action['from']])
            self.assertEqual(row['viewport_sha256'], control['viewport_sha256'])
            self.assertEqual(row['repeat_viewport_sha256'], control['repeat_viewport_sha256'])
        self.assertTrue(any(row['checkpoint'] == 'second-slot-opened' and row.get('bounds') == WAITING_GLYPH
                            and row['label'] == '2. COLONY POD' for row in found))
        self.assertTrue(any(row.get('bounds') == REPLACE_CONTROL and row['label'] == 'REPLACE' for row in found))
        self.assertTrue(any(row.get('point') == [459, 515] and row['label'] == 'REPLACE' for row in found))
