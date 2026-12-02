"""Asset-free checks for the original Oak Viper Hold and Sentry field route."""

from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json
from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import (
    contains, digest, physical_bounds, validate_world_locations,
)


DIRECTORY = Path(__file__).with_name('state_trace') / 'original-campaign-observations'
OBSERVATION = DIRECTORY / 'gaian-oak-original-viper-field-orders.json'
PARENT = DIRECTORY / 'gaian-oak-original-shard-rover-rename-save.json'


class OakViperFieldOrdersTests(unittest.TestCase):
    def setUp(self):
        self.trace = read_json(OBSERVATION)
        self.prior = read_json(PARENT)
        self.samples = {sample['phase']: sample for sample in self.trace['samples']}
        self.geometry = {row['checkpoint']: row for row in self.trace['human_measured_geometry']}
        self.actions = {action['stage']: action for action in self.trace['actual_inputs']}
        self.viewport = self.trace['provenance']['viewport']

    def test_exact_fresh_original_sources_and_unchanged_world(self):
        source = self.trace['provenance']
        self.assertEqual(source['previous_cold_rename_observation_sha256'], sha256(PARENT.read_bytes()).hexdigest())
        expected = self.prior['pairs'][0]
        self.assertEqual(source['original_save_sha256'], expected['source']['new_original_save']['sha256'])
        self.assertEqual(self.trace['repeat'], 2)
        self.assertEqual(sha256(OBSERVATION.read_bytes()).hexdigest(),
                         '9a3851467f69031adf3e5023baf8906ae99b9c6a563afeda80f31d5b7c8dc8fe')
        self.assertEqual(len(self.trace['private_replay_receipts']), 2)
        for entry in self.trace['private_replay_receipts']:
            self.assertTrue(entry['source_read_only'] and entry['primary_hidden'] and entry['old_parked_hidden'])
            self.assertEqual(entry['same_protected_guest_inode'], expected['isolation']['read_only_guest_inode'])
            self.assertTrue(all(digest(value) for key, value in entry.items() if key.endswith('_sha256')))
        world = self.trace['world_comparison']
        self.assertTrue(world['initial_end_turn_pause_confirmed'])
        self.assertEqual(world['ordinary_turn_advances_per_run'], 0)
        self.assertEqual(world['save_actions_per_run'], 0)
        self.assertEqual((world['independent_native_matches'], len(self.samples), len(self.actions)), (19, 19, 18))
        self.assertEqual((world['unchanged_other_unit_records'], world['preserved_base_records'],
                          world['preserved_faction_slots']), (1915, 37, 7))
        credits = {f"player:{p['owner_slot']}": p['credits'] for p in self.prior['settled_turns'][0]['all_factions']}
        for point in self.samples.values():
            self.assertEqual(point['native_turn'], 1111)
            self.assertEqual(point['faction_credits'], credits)
            self.assertEqual(point['oak'], {'native_slot': 36, 'name': 'Resplendent Oak', 'tile_xy': [4, 38],
                                           'project': 72, 'project_name': 'oak-viper', 'waiting': [], 'minerals': 9})
            self.assertTrue(all(digest(point[field]) for field in ('original_ground_sha256', 'repeat_ground_sha256')))
            actor = point['actor']
            self.assertEqual((actor['runtime_id'], actor['owner'], actor['home_base_id'], actor['prototype_id'],
                              actor['prototype_name'], actor['damage'], actor['work']), (1786, 1, 36, 72, 'Oak Viper', 0, 0))
        settled, = self.trace['settled_turns']
        validate_world_locations(settled)

    def test_hold_sentry_and_actual_context_activation(self):
        expected = (
            ('start', [4, 38], 2, 0, -1),
            ('city-ready', [4, 38], 0, 0, 1786),
            ('field-ready', [2, 38], 0, 3, 1786),
            ('hold-applied', [2, 38], 2, 3, -1),
            ('awake-from-hold', [2, 38], 0, 3, 1786),
            ('sentry-applied', [2, 38], 1, 3, -1),
            ('awake-from-sentry', [2, 38], 0, 3, 1786),
        )
        for stage, tile, order, spent, selected in expected:
            point = self.samples[stage]
            self.assertEqual((point['tile'], point['actor']['order_code'], point['actor']['movement_spent'],
                              point['selection']['selected_native_slot']), (tile, order, spent, selected))
        for stage, phrase in (('hold-action', 'HOLD THIS POSITION'),
                              ('sentry-action', 'SENTRY/BOARD TRANSPORT'),
                              ('held-activate-context', 'ACTIVATE UNITS HERE'),
                              ('sentry-activate-context', 'ACTIVATE UNITS HERE')):
            action = self.actions[stage]
            self.assertEqual(action['label'], phrase)
            entry, = [item for item in self.geometry[stage]['observed_elements'] if item['id'] == action['element']]
            self.assertEqual(entry['tone'], 'light')
            self.assertEqual(action['bounds'], entry['bounds'])
        peer = self.trace['field_stack_unchanged_peer']
        self.assertEqual((peer['runtime_id'], peer['prototype_name'], peer['owner'], peer['x'], peer['y'],
                          peer['order_code']), (192, 'Recon Tank', 1, 2, 38, 2))
        for stage in ('held-activate-picker', 'sentry-activate-picker'):
            rows = {item['id']: item for item in self.geometry[stage]['observed_elements']}
            self.assertEqual(rows['activation-row-0']['label'], 'GREEN OAK VIPER')
            self.assertTrue(rows['activation-row-0']['selected'])
            self.assertEqual(rows['activation-row-1']['label'], 'GREEN (-) RECON TANK')
            self.assertFalse(rows['activation-row-1']['selected'])
            self.assertEqual(self.actions[stage]['bounds'], [211, 439, 508, 459])
        self.assertFalse(any(row.get('label') == 'WAKE' for frame in self.geometry.values()
                             for row in frame['observed_elements']))

    def test_measured_pointer_controls_and_native_targets(self):
        for stage, frame in self.geometry.items():
            self.assertTrue(digest(frame['viewport_frame_sha256']) and digest(frame['repeat_frame_sha256']))
            self.assertTrue(all(physical_bounds(item['bounds'], self.viewport)
                                for item in frame['observed_elements'] if 'bounds' in item))
            if stage in self.actions:
                action = self.actions[stage]
                self.assertEqual(action['frame_sha256'], frame['viewport_frame_sha256'])
                if action['kind'] == 'click':
                    self.assertTrue(contains(action['bounds'], action['point']))
                if action['kind'] == 'right-click':
                    anchor, = [item for item in frame['observed_elements'] if item['id'] == 'actor-tile']
                    self.assertEqual((action['map_tile_xy'], action['point']),
                                     (self.samples[stage]['tile'], anchor['actor_viewport_point']))
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            output = directory / 'state_trace' / 'original-campaign-observations' / OBSERVATION.name
            output.parent.mkdir(parents=True)
            copyfile(OBSERVATION, output)
            rows = list(campaign_locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'sentry-action' and row.get('viewport_size') == self.viewport
                            and row.get('label') == 'SENTRY/BOARD TRANSPORT' for row in rows))
        self.assertTrue(any(row.get('actor', {}).get('native_slot') == 1786 and row.get('point') == [2, 38]
                            and row['label'] == 'Oak Viper' for row in rows))

        by_pointer = {row['pointer']: row for row in rows}
        clicks = [row for row in rows if row['pointer'].startswith('/actual_inputs/')]
        self.assertEqual(len(clicks), 17)
        for row in clicks:
            action = self.actions[row['checkpoint']]
            self.assertEqual((row['space'], row['point'], row['viewport_sha256']),
                             (VIEWPORT_SPACE, action['point'], action['frame_sha256']))
            if row['action'] == 'right-click':
                target = by_pointer[row['target_tile_pointer']]
                self.assertEqual((target['space'], target['point']), (MAP_TILE, action['map_tile_xy']))
                self.assertEqual(target['source_receipt_sha256'], self.samples[row['checkpoint']]['original_ground_sha256'])
            else:
                control = by_pointer[row['control_pointer']]
                self.assertEqual(control['viewport_sha256'], action['frame_sha256'])
                self.assertEqual(control['bounds'], action['bounds'])
        self.assertEqual(sum(row['action'] == 'right-click' for row in clicks), 3)
        native = [row for row in rows if row['pointer'].startswith('/samples/')]
        self.assertEqual(len(native), 38)
        for row in native:
            sample = self.samples[row['checkpoint']]
            self.assertEqual((row['space'], row['source_receipt_sha256']), (MAP_TILE, sample['original_ground_sha256']))
            if row['actor']['native_slot'] == 1786:
                self.assertEqual((row['point'], row['native_order_code']), (sample['tile'], sample['actor']['order_code']))
            else:
                self.assertEqual((row['actor']['native_slot'], row['point']), (36, [4, 38]))
