"""Asset-free checks for the original OAK080 Shard Rover home transfer."""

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
OBSERVATION = DIRECTORY / 'gaian-oak-original-shard-rover-rehome.json'
PREDECESSOR = DIRECTORY / 'gaian-oak-original-production-turn-080.json'


class OakShardRoverHomeTests(unittest.TestCase):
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
                         'ef224093163cfa460337516f649fa908a6f2b91006eeb9d4b6e0362151b6f3a8')
        source = self.trace['provenance']
        self.assertEqual(self.trace['repeat'],2)
        self.assertEqual(source['prior_batch_observation_sha256'],sha256(PREDECESSOR.read_bytes()).hexdigest())
        self.assertEqual(source['actual_original_save_sha256'],self.previous['saved_milestones'][-1]['sha256'])
        self.assertEqual(source['executable_sha256'],self.previous['provenance']['executable_sha256'])
        self.assertTrue(all(digest(v) for key,v in source.items() if key.endswith('_sha256')))
        self.assertEqual(self.trace['parents'],{'input_original_save_read_only':True,
                                               'original_turn_advance_actions':0,'original_save_actions':0})
        comparison = self.trace['world_comparison']
        self.assertEqual(comparison['equal_native_checkpoint_count'],21)
        self.assertEqual(comparison['changed_world_fields'],['native','entity_locations','active_selection'])
        self.assertEqual(comparison['same_fields_across_user_actions'],
                         ['all_faction_diplomacy','queues','prototype_registry','world_tiles'])
        self.assertEqual(len(comparison['changed_unit_records']),1)
        self.assertEqual(set(self.stages),{f'live-{index:02d}' for index in range(20)})
        for stage in self.stages.values():
            for repeat in ('first','second'):
                self.assertTrue(all(digest(v) for v in stage[repeat].values()))

    def test_original_field_and_stationed_actions_and_lifecycle(self):
        field = self.geometry['live-06']['home-command']
        city = self.geometry['live-16']['home-command']
        self.assertEqual((field['label'],field['tone'],field['bounds'],field['shortcut']),
                         ('GO TO HOME BASE','light',[140,201,418,221],'SHIFT+G'))
        self.assertEqual((city['label'],city['tone'],city['bounds'],city['shortcut']),
                         ('SET HOME BASE','light',[140,221,418,241],'CTRL+H'))
        self.assertEqual(self.geometry['live-13']['focused-icon']['bounds'],[211,244,261,282])
        self.assertFalse(self.geometry['live-12']['unit-row-1']['focused'])
        self.assertTrue(self.geometry['live-13']['unit-row-1']['focused'])
        action = next(row for row in self.trace['actual_inputs'] if row['stage']=='live-16')
        self.assertEqual((action['bounds'],action['point']),(city['bounds'],[275,231]))
        for frame in self.trace['human_measured_geometry']:
            self.assertTrue(digest(frame['viewport_frame_sha256']) and digest(frame['repeat_frame_sha256']))
            self.assertTrue(all(physical_bounds(item['bounds'],[1024,768]) for item in frame['observed_elements']))
        for action in self.trace['actual_inputs']:
            if 'point' in action:
                self.assertTrue(contains(action['bounds'],action['point']))

    def test_original_home_and_both_support_rosters(self):
        before,field,arrival,after = (self.stages[key] for key in ('live-00','live-04','live-16','live-17'))
        first,west,pending,new = (row['actor'][0] for row in (before,field,arrival,after))
        self.assertEqual((first['runtime_id'],first['owner'],first['prototype_id']),(1786,1,72))
        self.assertEqual(west,first | {'x':2,'order_code':0,'movement_spent':3})
        self.assertEqual(pending,west | {'x':0,'movement_spent':6})
        self.assertEqual(new,pending | {'home_base_id':35})
        self.assertEqual(after['selection'],{'mode':1,'selected_native_slot':1786})
        self.assertEqual((arrival['native_modal'],after['native_modal']),(1,0))
        self.assertEqual([row['supported'] for row in arrival['support']],
                         [[73,82,192],[29,40,148,1786]])
        self.assertEqual([row['supported'] for row in after['support']],
                         [[73,82,192,1786],[29,40,148]])
        self.assertEqual([row['mineral_fields'] for row in after['support']],
                         [row['mineral_fields'] for row in arrival['support']])
        self.assertEqual(self.geometry['live-17']['home']['label'],'CHILDREN OF EARTH')
        self.assertEqual(self.geometry['live-19']['city-title']['label'],'RESPLENDENT OAK')
        self.assertEqual(self.trace['support_paint']['measured_viewport_difference_bounds'],[806,640,983,722])
        point, = self.trace['settled_turns']
        validate_world_locations(point)
        self.assertEqual((point['native_turn'],point['oak']['project'],point['oak']['minerals']),(1111,72,9))
        self.assertEqual(point['world_counts'],self.previous['settled_turns'][-1]['world_counts'])

    def test_original_location_index_lists_native_actor_and_command(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            output = directory / 'state_trace' / 'original-campaign-observations' / OBSERVATION.name
            output.parent.mkdir(parents=True)
            copyfile(OBSERVATION,output)
            records = list(campaign_locations(directory,('rectangle','point')))
        self.assertTrue(any(row['checkpoint']=='MY3211' and row.get('point')==[0,38] and
                            row.get('actor',{}).get('prototype_name')=='Shard Rover' for row in records))
        self.assertTrue(any(row['checkpoint']=='live-16' and row.get('bounds')==[140,221,418,241] and
                            row.get('viewport_size')==[1024,768] for row in records))
        by_pointer = {r['pointer']: r for r in records}
        clicks = [r for r in records if r['kind'] == 'point' and r['pointer'].startswith('/actual_inputs/')]
        self.assertEqual(len(clicks), 17)
        sites = [r for r in clicks if 'target_tile_pointer' in r]
        self.assertEqual([by_pointer[r['target_tile_pointer']]['point'] for r in sites],
                         [[4, 38], [0, 38], [0, 38], [0, 38]])
        controls = [r for r in clicks if 'control_pointer' in r]
        self.assertEqual(len(controls), 12)
        for entry in controls:
            control = by_pointer[entry['control_pointer']]
            self.assertEqual(entry['viewport_sha256'], control['viewport_sha256'])
            self.assertTrue(contains(control['bounds'], entry['point']))
        icon, = [r for r in clicks if 'control_pointer' not in r and 'target_tile_pointer' not in r]
        self.assertEqual((icon['checkpoint'], icon['point']), ('live-12', [236, 263]))
        next_city, = [r for r in controls if r['checkpoint'] == 'live-18']
        self.assertEqual(by_pointer[next_city['control_pointer']]['bounds'], [737, 585, 755, 618])
        support = [r for r in records if '/support/' in r['pointer']]
        self.assertEqual(len(support), 40)
        self.assertEqual([r['original_mineral_fields']['mineral_surplus'] for r in support[-6:]], [0, 1, -1, 1, -1, 2])
