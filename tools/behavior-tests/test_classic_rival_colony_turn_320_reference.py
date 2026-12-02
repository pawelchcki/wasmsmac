"""Verify original Classic follow-through of two distinct home-0 Rover orders."""

import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import digest
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT, VIEWPORT, cities
from ui.classic_menu_locations_original import CLASSIC_SHA256


class ClassicRivalColonyTurn320Tests(CadenceSlice, unittest.TestCase):
    end_turn = 320
    file = 'RIVALDEW.SAV'
    file_sha256 = '3565ca2fa563fb910819d0be3fafc2c9eed725bf5d3fdc350296067688c71440'
    expected_minerals = list(range(9,20))
    first_actor = 2307

    def test_exact_native_source_and_same_live_process(self):
        field = self.parent['post_save_field']
        current = self.turns[2411]
        for key in ('all_factions','neutral_units','tile_sample_sha256'):
            self.assertEqual(current[key],field['world_after'][key])
        source = self.record['provenance']
        self.assertEqual((source['executable_sha256'],source['viewport'],source['map_dimensions']),
                         (CLASSIC_SHA256,VIEWPORT,[80,80]))
        for key in ('assets_sha256','adapter_sha256','projector_sha256','raw_capture_sha256',
                    'predeclared_scope_sha256','parent_observation_sha256','live_observer_change_receipt_sha256',
                    'active_notice_policy_sha256'):
            self.assertTrue(digest(source[key]), key)
        handoff = self.record['same_process_trace_handoff']
        self.assertEqual((handoff['input'],handoff['from'],handoff['to']),
                         ('none',field['native_samples'][-1]['checkpoint'],current['checkpoint']))
        self.assertEqual(handoff['native_world_sha256'],field['native_world_after_sha256'])
        self.assertEqual(handoff['native_world_sha256'],current['provenance']['native_world_sha256'])
        self.assertNotEqual(handoff['native_world_sha256'],self.parent['original_save_receipts'][-1]['before_native_sha256'])

    def test_both_original_improvements_remain_pending(self):
        solar = self.record['new_improvement_native_samples']
        farm = self.record['farm_target_native_samples']
        self.assertEqual([r['checkpoint'] for r in solar],[r['checkpoint'] for r in farm])
        for first, second in zip(farm,solar,strict=True):
            old, = [a for a in first['gaian_rover_formers'] if a['tile']==[67,59]]
            new, = second['rover_on_target']
            self.assertEqual((first['target']['items'],first['target']['road'],first['target']['farm']),(1052678,True,False))
            self.assertEqual((second['target']['tile'],second['target']['tile_offset_bytes'],second['target']['items'],second['target']['solar']),
                             ([68,58],103576,1052674,False))
            self.assertEqual((old['prototype'],old['owner'],old['home'],old['order'],old['spent'],old['damage']),(68,1,0,4,0,0))
            self.assertEqual((new['prototype'],new['owner'],new['home'],new['order'],new['damage']),(68,1,0,7,0))
            self.assertEqual(new['spent'],6 if second['year']==2411 else 0)
        workers = self.record['rover_formers_native_samples']
        self.assertEqual([r['runtime_id'] for r in workers[-1]['gaian_rover_formers']],[21,85])
        indexed = [p for p in campaign_locations(ROOT,('point',)) if p['case']==self.case]
        for tile in ([67,59],[68,58]):
            self.assertTrue(any(p['space']==MAP_TILE and p['checkpoint']=='MY2421' and p['point']==tile
                                and p['actor']['owner_slot']==1 for p in indexed))

    def test_original_rival_authorization_and_observed_city_outcomes(self):
        notice, = self.record['original_informational_notices']
        self.assertEqual((notice['reviewed_year'],notice['painted_mission_year']['label']),(2415,'MISSION YEAR 2414'))
        p = self.checkpoints[notice['checkpoint']]['observed_elements']
        self.assertTrue(any('PROVOST ZAKHAROV' in row['label'] for row in p['message']))
        self.assertTrue(any('THE COMMAND NEXUS' in row['label'] for row in p['message']))
        action = self.actions[notice['checkpoint']]
        self.assertEqual((action['bounds'],action['to']),([182,422,840,442],self.turns[2415]['checkpoint']))
        self.assertEqual(self.record['new_rival_sites'],[])
        self.assertEqual(cities(self.turns[2420])[(44,56)]['name'],'Morgan Mines')
        self.assertNotIn((44,56),cities(self.turns[2421]))
        loaves = cities(self.turns[2421])[(4,64)]
        self.assertEqual((loaves['owner'],loaves['project'],loaves['minerals']),(6,387,7))
        indexed = [p for p in campaign_locations(ROOT,('rectangle',)) if p['case']==self.case]
        self.assertTrue(any(p['space']==VIEWPORT_SPACE and p['checkpoint']==action['from'] and p['bounds']==action['bounds'] for p in indexed))
