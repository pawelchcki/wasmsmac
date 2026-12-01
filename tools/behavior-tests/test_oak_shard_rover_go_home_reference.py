"""Asset-free checks for the original OAK080 Go to Home Base command."""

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
OBSERVATION = DIRECTORY / 'gaian-oak-original-shard-rover-go-home.json'
PREDECESSOR = DIRECTORY / 'gaian-oak-original-shard-rover-rehome.json'


class OakShardRoverGoHomeTests(unittest.TestCase):
    def setUp(self):
        self.trace = read_json(OBSERVATION)
        self.previous = read_json(PREDECESSOR)
        self.stages = {row['stage']: row for row in self.trace['stages']}
        self.geometry = {
            frame['checkpoint']: {item['id']:item for item in frame['observed_elements']}
            for frame in self.trace['human_measured_geometry']
        }

    def test_exact_read_only_source_and_native_repeat(self):
        self.assertEqual(sha256(OBSERVATION.read_bytes()).hexdigest(),
                         '13a28e5400a79cf7b58528729839801f3c0e1ef02ee7aa71b4edbe5ef00af0ec')
        source = self.trace['provenance']
        self.assertEqual(self.trace['repeat'],2)
        self.assertEqual(source['prior_movement_observation_sha256'],sha256(PREDECESSOR.read_bytes()).hexdigest())
        self.assertEqual(source['actual_original_save_sha256'],self.previous['provenance']['actual_original_save_sha256'])
        self.assertEqual(source['executable_sha256'],self.previous['provenance']['executable_sha256'])
        self.assertTrue(all(digest(v) for key,v in source.items() if key.endswith('_sha256')))
        self.assertEqual(self.trace['parents'],{'input_original_save_read_only':True,
                                               'original_turn_advance_actions':0,'original_save_actions':0})
        comparison = self.trace['world_comparison']
        self.assertEqual(comparison['equal_native_checkpoint_count'],9)
        self.assertEqual(comparison['changed_world_fields'],['native','entity_locations'])
        self.assertEqual(comparison['same_fields_across_user_actions'],
                         ['all_faction_diplomacy','queues','prototype_registry','world_tiles','active_selection'])
        self.assertEqual(len(comparison['changed_unit_records']),1)
        for stage in self.stages.values():
            for repeat in ('first','second'):
                self.assertTrue(all(digest(v) for v in stage[repeat].values()))

    def test_enabled_original_command_and_measured_path_screen_scope(self):
        command = self.geometry['live-06']['home-command']
        self.assertEqual((command['label'],command['tone'],command['bounds'],command['shortcut']),
                         ('GO TO HOME BASE','light',[140,201,418,221],'SHIFT+G'))
        action = self.trace['actual_inputs'][-1]
        self.assertEqual((action['bounds'],action['point']),(command['bounds'],[270,211]))
        self.assertEqual(action['frame_sha256'],self.stages['live-06']['first']['frame_sha256'])
        for frame in self.trace['human_measured_geometry']:
            self.assertTrue(digest(frame['viewport_frame_sha256']) and digest(frame['repeat_frame_sha256']))
            self.assertTrue(all(physical_bounds(item['bounds'],[1024,768]) for item in frame['observed_elements']))
        for action in self.trace['actual_inputs']:
            if 'point' in action:
                self.assertTrue(contains(action['bounds'],action['point']))
        screen = self.trace['command_result']['screen_samples']
        self.assertEqual(len(screen),2)
        for sample in screen:
            self.assertEqual(sample['viewport_field'],[624,312])
            self.assertEqual(sample['viewport_city_centers'],[[528,312],[720,312]])
            self.assertEqual(sample['frames_with_detected_green_route_arrow'],[])
            self.assertEqual(len(sample['screen_frames']),11)
            self.assertTrue(all(digest(frame['frame_sha256']) for frame in sample['screen_frames']))

    def test_original_moves_to_children_of_earth_and_clears_order(self):
        field,arrival = (self.stages[key] for key in ('live-06','live-07'))
        before,after = field['actor'][0],arrival['actor'][0]
        self.assertEqual((before['runtime_id'],before['owner'],before['prototype_id']),(1786,1,72))
        self.assertEqual((before['x'],before['y'],before['order_code'],before['movement_spent'],before['home_base_id']),
                         (2,38,0,3,36))
        self.assertEqual(after,before | {'x':0,'movement_spent':6})
        self.assertEqual(arrival['selection'],{'mode':0,'selected_native_slot':-1})
        self.assertEqual(field['support'],arrival['support'])
        result = self.trace['command_result']
        self.assertEqual((result['native_turn'],result['settled_order'],result['observed_ordinary_turn_advances']),
                         (1111,0,0))
        self.assertEqual(result['actual_arrival_city'],{'name':'Children of Earth','slot':35,'tile':[0,38]})
        self.assertEqual(result['assigned_home_city'],{'name':'Resplendent Oak','slot':36,'tile':[4,38]})
        self.assertFalse(result['arrived_at_assigned_home'])
        self.assertEqual([(row['tile_xy'],row['order'],row['movement_spent'],row['home_base_id'])
                          for row in result['native_transition_common_samples']],
                         [([2,38],0,3,36),([-2,-2],24,6,36),([0,38],24,6,36),([0,38],0,6,36)])
        self.assertEqual(self.geometry['live-07']['turn-complete-label']['label'],'TURN COMPLETE')
        point, = self.trace['settled_turns']
        validate_world_locations(point)
        self.assertEqual((point['native_turn'],point['oak']['project'],point['oak']['minerals']),(1111,72,9))

    def test_original_location_index_lists_actual_city_and_order_row(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            output = directory / 'state_trace' / 'original-campaign-observations' / OBSERVATION.name
            output.parent.mkdir(parents=True)
            copyfile(OBSERVATION,output)
            records = list(campaign_locations(directory,('rectangle','point')))
        self.assertTrue(any(row['checkpoint']=='MY3211' and row.get('point')==[0,38] and
                            row.get('actor',{}).get('prototype_name')=='Shard Rover' for row in records))
        self.assertTrue(any(row['checkpoint']=='live-06' and row.get('bounds')==[140,201,418,221] and
                            row.get('viewport_size')==[1024,768] for row in records))
        by_pointer = {r['pointer']: r for r in records}
        clicks = [r for r in records if r['kind'] == 'point' and r['pointer'].startswith('/actual_inputs/')]
        self.assertEqual(len(clicks), 6)
        city_pick, = [r for r in clicks if 'target_tile_pointer' in r]
        self.assertEqual(by_pointer[city_pick['target_tile_pointer']]['point'], [4, 38])
        controls = [r for r in clicks if 'control_pointer' in r]
        self.assertEqual(len(controls), 5)
        for entry in controls:
            control = by_pointer[entry['control_pointer']]
            self.assertEqual(control['viewport_sha256'], entry['viewport_sha256'])
            self.assertTrue(contains(control['bounds'], entry['point']))
        transit = [r for r in records if '/native_transition_common_samples/' in r['pointer']]
        self.assertEqual([r['point'] for r in transit], [[2, 38], [-2, -2], [0, 38], [0, 38]])
        self.assertEqual([r['order_code'] for r in transit], [0, 24, 24, 0])
        self.assertEqual(transit[1]['space'], 'original-native-unqualified')
        anchors = [entry for entry in records if entry.get('role') == 'screen-sample-anchor']
        self.assertEqual([entry['point'] for entry in anchors], [[624, 312], [528, 312], [720, 312]] * 2)
        for i, sample in enumerate(self.trace['command_result']['screen_samples']):
            frame = sample['screen_frames'][0]['frame_sha256']
            for entry in anchors[i * 3:(i + 1) * 3]:
                self.assertEqual(entry['viewport_sha256'], frame)
                self.assertEqual(entry['frame_pointer'],
                                 f'/command_result/screen_samples/{i}/screen_frames/0/frame_sha256')
                self.assertNotIn('action', entry)
        self.assertEqual(by_pointer['/command_result/actual_arrival_city/tile']['point'], [0, 38])
        self.assertEqual(by_pointer['/command_result/assigned_home_city/tile']['point'], [4, 38])
