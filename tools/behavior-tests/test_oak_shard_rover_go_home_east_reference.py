"""Asset-free checks for the original OAK080 east Go to Home Base route."""

from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json
from original_locations import campaign_locations
from state_trace.oak_production_milestones_contract import (
    contains, digest, physical_bounds, validate_world_locations,
)


DIRECTORY = Path(__file__).with_name('state_trace') / 'original-campaign-observations'
OBSERVATION = DIRECTORY / 'gaian-oak-original-shard-rover-go-home-east.json'
MOVEMENT = DIRECTORY / 'gaian-oak-original-shard-rover-workshop-east.json'
WEST = DIRECTORY / 'gaian-oak-original-shard-rover-go-home.json'


class OakShardRoverGoHomeEastTests(unittest.TestCase):
    def setUp(self):
        self.trace = read_json(OBSERVATION)
        self.stages = {row['stage']: row for row in self.trace['stages']}
        self.geometry = {
            frame['checkpoint']: {item['id']: item for item in frame['observed_elements']}
            for frame in self.trace['human_measured_geometry']
        }

    def test_exact_input_sources_and_original_world_repeat(self):
        source = self.trace['provenance']
        movement_source = read_json(MOVEMENT)['provenance']
        self.assertEqual(self.trace['repeat'], 2)
        self.assertEqual(sha256(OBSERVATION.read_bytes()).hexdigest(),
                         '1e15ed0d7cf8e04de97f91bca4dfd2546c4abc615fab644b7b0d27e27ba42afd')
        self.assertEqual(source['prior_movement_observation_sha256'], sha256(MOVEMENT.read_bytes()).hexdigest())
        self.assertEqual(source['west_command_observation_sha256'], sha256(WEST.read_bytes()).hexdigest())
        for field in ('actual_original_save_sha256', 'executable_sha256', 'engine_version', 'viewport'):
            self.assertEqual(source[field], movement_source[field])
        self.assertTrue(all(digest(v) for key, v in source.items() if key.endswith('_sha256')))
        self.assertEqual(self.trace['parents'], {
            'input_original_save_read_only': True,
            'original_turn_advance_actions': 0,
            'original_save_actions': 0,
        })
        comparison = self.trace['world_comparison']
        self.assertEqual(comparison['equal_native_checkpoint_count'], 9)
        self.assertEqual(comparison['changed_world_fields'], ['native'])
        self.assertEqual(comparison['same_fields_across_user_actions'], [
            'all_faction_diplomacy', 'queues', 'prototype_registry', 'world_tiles', 'entity_locations',
            'active_selection',
        ])
        change, = comparison['changed_unit_records']
        self.assertEqual(change['after'], change['before'] | {'order_code': 0, 'movement_spent': 6})
        command = comparison['original_command_only']
        self.assertEqual(command['changed_world_fields'], [
            'native', 'all_faction_diplomacy', 'entity_locations', 'active_selection',
        ])
        self.assertEqual(command['modal_sequence'], [1, 0])
        changed_unit, = command['changed_unit_records']
        self.assertEqual(changed_unit['after'], changed_unit['before'] | {'x': 4, 'movement_spent': 6})
        for stage in self.stages.values():
            for repeat in ('first', 'second'):
                self.assertTrue(all(digest(v) for v in stage[repeat].values()))

    def test_original_enabled_command_and_measured_screen_segment(self):
        command = self.geometry['live-06']['home-command']
        self.assertEqual((command['label'], command['tone'], command['bounds'], command['shortcut']),
                         ('GO TO HOME BASE', 'light', [140, 201, 418, 221], 'SHIFT+G'))
        action = self.trace['actual_inputs'][-1]
        self.assertEqual((action['bounds'], action['point']), (command['bounds'], [270, 211]))
        self.assertEqual(action['frame_sha256'], self.stages['live-06']['first']['frame_sha256'])
        self.assertEqual(len(self.geometry), 10)
        for frame in self.trace['human_measured_geometry']:
            self.assertTrue(digest(frame['viewport_frame_sha256']) and digest(frame['repeat_frame_sha256']))
            self.assertTrue(all(physical_bounds(item['bounds'], [1024, 768]) for item in frame['observed_elements']))
        for action in self.trace['actual_inputs']:
            if 'point' in action:
                self.assertTrue(contains(action['bounds'], action['point']))
        result = self.trace['command_result']
        self.assertEqual(len(result['screen_samples']), 2)
        for sample in result['screen_samples']:
            self.assertEqual(sample['viewport_field'], [816, 312])
            self.assertEqual(sample['viewport_assigned_home'], [720, 312])
            self.assertEqual(sample['frames_with_detected_green_route_arrow'], [])
            self.assertEqual(len(sample['screen_frames']), 11)
            self.assertTrue(all(digest(frame['frame_sha256']) for frame in sample['screen_frames']))

    def test_east_arrives_at_assigned_home_in_the_original_year(self):
        departure, arrival = (self.stages[key] for key in ('live-06', 'live-07'))
        before, after = departure['actor'][0], arrival['actor'][0]
        self.assertEqual((before['runtime_id'], before['owner'], before['prototype_id']), (1786, 1, 72))
        self.assertEqual((before['x'], before['y'], before['order_code'], before['movement_spent'],
                          before['home_base_id']), (6, 38, 0, 3, 36))
        self.assertEqual(after, before | {'x': 4, 'movement_spent': 6})
        self.assertEqual(arrival['selection'], {'mode': 0, 'selected_native_slot': -1})
        self.assertEqual(departure['support'], arrival['support'])
        result = self.trace['command_result']
        self.assertEqual((result['native_turn'], result['settled_order'], result['observed_ordinary_turn_advances']),
                         (1111, 0, 0))
        self.assertEqual(result['actual_arrival_city'], {'name': 'Resplendent Oak', 'slot': 36, 'tile': [4, 38]})
        self.assertEqual(result['actual_arrival_city'], result['assigned_home_city'])
        self.assertTrue(result['arrived_at_assigned_home'])
        self.assertEqual(result['sample_period_seconds'], 2)
        self.assertEqual(len(result['original_telemetry_receipts']), 2)
        self.assertEqual(len(set(result['original_telemetry_receipts'])), 1)
        self.assertTrue(all(digest(value) for value in result['original_telemetry_receipts']))
        self.assertEqual([(row['tile_xy'], row['order'], row['movement_spent'], row['home_base_id'])
                          for row in result['native_transition_common_samples']],
                         [([6, 38], 0, 3, 36), ([-2, -2], 24, 6, 36),
                          ([4, 38], 24, 6, 36), ([4, 38], 0, 6, 36)])
        self.assertEqual(self.geometry['live-07']['turn-complete-label']['bounds'], [839, 579, 957, 589])
        point, = self.trace['settled_turns']
        validate_world_locations(point)
        self.assertEqual((point['native_turn'], point['oak']['project'], point['oak']['minerals']), (1111, 72, 9))

    def test_separate_west_observation_and_location_index(self):
        west = self.trace['separate_west_observation']
        prior = read_json(WEST)['command_result']
        self.assertEqual(west, {key: prior[key] for key in west})
        self.assertEqual(west['assigned_home_city'], self.trace['command_result']['assigned_home_city'])
        self.assertEqual((west['departure_tile'], west['actual_arrival_city'], west['arrived_at_assigned_home']),
                         ([2, 38], {'name': 'Children of Earth', 'slot': 35, 'tile': [0, 38]}, False))
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            output = directory / 'state_trace' / 'original-campaign-observations' / OBSERVATION.name
            output.parent.mkdir(parents=True)
            copyfile(OBSERVATION, output)
            records = list(campaign_locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'MY3211' and row.get('point') == [4, 38] and
                            row.get('actor', {}).get('prototype_name') == 'Shard Rover' for row in records))
        self.assertTrue(any(row['checkpoint'] == 'live-06' and row.get('bounds') == [140, 201, 418, 221] and
                            row.get('viewport_size') == [1024, 768] for row in records))

        by_pointer = {entry['pointer']: entry for entry in records}
        clicks = [entry for entry in records if entry['kind'] == 'point'
                  and entry['pointer'].startswith('/actual_inputs/')]
        self.assertEqual(len(clicks), 6)
        city_pick, = [entry for entry in clicks if 'target_tile_pointer' in entry]
        self.assertEqual(by_pointer[city_pick['target_tile_pointer']]['point'], [4, 38])
        controls = [entry for entry in clicks if 'control_pointer' in entry]
        self.assertEqual(len(controls), 5)
        for entry in controls:
            control = by_pointer[entry['control_pointer']]
            self.assertEqual(control['viewport_sha256'], entry['viewport_sha256'])
            self.assertTrue(contains(control['bounds'], entry['point']))
        transit = [entry for entry in records if '/native_transition_common_samples/' in entry['pointer']]
        self.assertEqual([entry['point'] for entry in transit], [[6, 38], [-2, -2], [4, 38], [4, 38]])
        self.assertEqual([entry['order_code'] for entry in transit], [0, 24, 24, 0])
        self.assertEqual(transit[1]['space'], 'original-native-unqualified')
        anchors = [entry for entry in records if entry.get('role') == 'screen-sample-anchor']
        self.assertEqual([entry['point'] for entry in anchors], [[816, 312], [720, 312]] * 2)
        for i, sample in enumerate(self.trace['command_result']['screen_samples']):
            frame = sample['screen_frames'][0]['frame_sha256']
            for entry in anchors[i * 2:(i + 1) * 2]:
                self.assertEqual(entry['viewport_sha256'], frame)
                self.assertEqual(entry['frame_pointer'],
                                 f'/command_result/screen_samples/{i}/screen_frames/0/frame_sha256')
                self.assertNotIn('action', entry)
        for site in ('actual_arrival_city', 'assigned_home_city'):
            self.assertEqual(by_pointer[f'/command_result/{site}/tile']['point'], [4, 38])
