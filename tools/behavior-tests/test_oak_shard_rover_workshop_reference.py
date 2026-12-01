"""Asset-free checks for the original OAK080 Shard Rover follow-up."""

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
OBSERVATION = DIRECTORY / 'gaian-oak-original-shard-rover-workshop-east.json'
PREDECESSOR = DIRECTORY / 'gaian-oak-original-production-turn-080.json'


class OakShardRoverWorkshopTests(unittest.TestCase):
    def setUp(self):
        self.trace = read_json(OBSERVATION)
        self.previous = read_json(PREDECESSOR)
        self.geometry = {
            frame['checkpoint']: {item['id']:item for item in frame['observed_elements']}
            for frame in self.trace['human_measured_geometry']
        }

    def test_exact_read_only_source_and_native_repeat(self):
        self.assertEqual(sha256(OBSERVATION.read_bytes()).hexdigest(),
                         'c4af7f0da443c46c59e87400ac54e9d0918c92dfb4a684e5233cc7fb97fcec89')
        source = self.trace['provenance']
        self.assertEqual(self.trace['repeat'],2)
        self.assertEqual(source['prior_batch_observation_sha256'],sha256(PREDECESSOR.read_bytes()).hexdigest())
        self.assertEqual(source['actual_original_save_sha256'],self.previous['saved_milestones'][-1]['sha256'])
        self.assertEqual(source['executable_sha256'],self.previous['provenance']['executable_sha256'])
        self.assertTrue(all(digest(v) for key,v in source.items() if key.endswith('_sha256')))
        self.assertEqual(self.trace['parents'],{'input_original_save_read_only':True,
                                               'original_turn_advance_actions':0,'original_save_actions':0})
        comparison = self.trace['world_comparison']
        self.assertEqual(comparison['equal_native_checkpoint_count'],8)
        self.assertEqual(comparison['changed_world_fields'],['native','entity_locations','active_selection'])
        self.assertEqual(comparison['same_fields_across_user_actions'],
                         ['all_faction_diplomacy','queues','prototype_registry','world_tiles'])
        for stage in self.trace['stages']:
            for repeat in ('first','second'):
                self.assertTrue(all(digest(v) for v in stage[repeat].values()))

    def test_selected_original_workshop_paint_and_controls(self):
        initial,focused,*_ = self.trace['stages']
        self.assertEqual([initial['workshop_draft']['slot'],focused['workshop_draft']['slot']],[73,72])
        design = self.previous['settled_turns'][-1]['design']
        self.assertEqual([focused['workshop_draft'][key] for key in ('chassis_id','weapon_id','armor_id','reactor_id')],
                         [design[key] for key in ('chassis','weapon','armor','reactor')])
        self.assertTrue(design['prototyped'])
        selected = self.geometry['live-01']
        self.assertEqual((selected['preview-name']['label'],selected['preview-name']['bounds']),
                         ('SHARD ROVER',[452,209,570,221]))
        self.assertEqual((selected['original-prototype-status']['label'],selected['original-prototype-status']['bounds']),
                         ('PROTOTYPE COMPLETE',[441,244,576,253]))
        self.assertEqual((selected['original-material-quote']['label'],selected['original-material-quote']['bounds']),
                         ('COST: 144!',[477,229,544,238]))
        self.assertFalse(self.geometry['live-00']['roster-4']['focused'])
        self.assertTrue(selected['roster-4']['focused'])
        self.assertEqual(selected['roster-4']['bounds'],[315,706,385,756])
        self.assertEqual([self.geometry['live-04'][f'unit-row-{i}']['label'] for i in range(3)],
                         ['GREEN SHARD ROVER','VERY GREEN (+) RECON SPEEDER','HARDENED FUSION SPEEDER PROBE TEAM'])
        for frame in self.trace['human_measured_geometry']:
            self.assertTrue(digest(frame['viewport_frame_sha256']) and digest(frame['repeat_frame_sha256']))
            self.assertTrue(all(physical_bounds(item['bounds'],[1024,768]) for item in frame['observed_elements']))
        for action in self.trace['actual_inputs']:
            if 'point' in action:
                self.assertTrue(contains(action['bounds'],action['point']))

    def test_original_activation_and_move_preserve_design_and_home(self):
        stages = self.trace['stages']
        self.assertEqual([row['native_modal'] for row in stages],[1,1,0,1,1,0,0])
        self.assertEqual([row['actor'][0]['order_code'] for row in stages],[2,2,2,2,2,0,0])
        start,active,end = (stages[i]['actor'][0] for i in (0,5,6))
        self.assertEqual(active,start | {'order_code':0})
        self.assertEqual(end,active | {'x':6,'movement_spent':3})
        self.assertEqual((end['runtime_id'],end['owner'],end['home_base_id'],end['prototype_id']),(1786,1,36,72))
        self.assertEqual(stages[-1]['selection'],{'mode':1,'selected_native_slot':1786})
        self.assertEqual([self.geometry[key]['unit-moves']['label'] for key in ('live-05','live-06')],
                         ['MOVES: 2','MOVES: 1'])
        self.assertEqual(self.trace['actual_inputs'][-1]['key'],'KP_Right')
        self.assertEqual(len(self.trace['world_comparison']['changed_unit_records']),1)
        nearby = self.trace['route_tile_occupants']
        fellow = next(row for row in nearby['before'] if row['tile']==[6,38])
        self.assertEqual((fellow['runtime_id'],fellow['prototype_name'],fellow['owner']),(29,'Recon Speeder',1))
        self.assertIn(fellow,nearby['after'])
        self.assertEqual(next(row['tile'] for row in nearby['after'] if row['runtime_id']==1786),[6,38])
        settled, = self.trace['settled_turns']
        validate_world_locations(settled)
        self.assertEqual((settled['native_turn'],settled['oak']['project'],settled['oak']['minerals']),(1111,72,9))
        self.assertEqual(settled['world_counts'],self.previous['settled_turns'][-1]['world_counts'])

    def test_original_location_index_lists_native_actor_and_prototype_status(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            output = directory / 'state_trace' / 'original-campaign-observations' / OBSERVATION.name
            output.parent.mkdir(parents=True)
            copyfile(OBSERVATION,output)
            records = list(campaign_locations(directory,('rectangle','point')))
        self.assertTrue(any(row['checkpoint']=='MY3211' and row.get('point')==[6,38] and
                            row.get('actor',{}).get('prototype_name')=='Shard Rover' for row in records))
        self.assertTrue(any(row['checkpoint']=='live-01' and row.get('bounds')==[441,244,576,253] and
                            row.get('viewport_size')==[1024,768] for row in records))
        by_pointer = {r['pointer']: r for r in records}
        clicks = [r for r in records if r['pointer'].startswith('/actual_inputs/')]
        self.assertEqual([r['point'] for r in clicks], [a['point'] for a in self.trace['actual_inputs'][:-1]])
        native, = [r for r in clicks if 'target_tile_pointer' in r]
        self.assertEqual((native['action'], native['point']), ('right-click', [720, 312]))
        self.assertEqual(by_pointer[native['target_tile_pointer']]['point'], [4, 38])
        controls = [r for r in clicks if 'control_pointer' in r]
        self.assertEqual(len(controls), 4)
        for entry in controls:
            control = by_pointer[entry['control_pointer']]
            self.assertEqual(entry['viewport_sha256'], control['viewport_sha256'])
            self.assertTrue(contains(control['bounds'], entry['point']))
        actor = [r for r in records if r['pointer'].startswith('/stages/')]
        self.assertEqual([(r['point'], r['movement_spent']) for r in actor[-2:]], [([4, 38], 0), ([6, 38], 3)])
        after = [r for r in records if r['pointer'].startswith('/route_tile_occupants/after/')]
        self.assertTrue(all(r['original_key'] == 'KP_Right' for r in after))
