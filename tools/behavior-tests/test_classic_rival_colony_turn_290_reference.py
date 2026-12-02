"""Verify original Classic's second Rover Formers build and both native locations."""

import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT


class FarmCarryForward(CadenceSlice):
    first_actor = 2307

    def test_existing_farm_order_and_city_queue_remain_scoped(self):
        for row in self.record['farm_target_native_samples']:
            with self.subTest(checkpoint=row['checkpoint']):
                tile = row['target']
                farm_worker, = [a for a in row['gaian_rover_formers'] if a['tile']==[67,59]]
                self.assertEqual((tile['tile'],tile['tile_offset_bytes'],tile['items'],tile['road'],tile['farm']),
                                 ([67,59],105292,1052678,True,False))
                self.assertEqual((farm_worker['owner'],farm_worker['prototype'],farm_worker['home'],farm_worker['order'],
                                  farm_worker['spent'],farm_worker['damage']),(1,68,0,4,0,0))
        for row in self.record['rover_formers_native_samples']:
            self.assertEqual((row['city']['population'],row['city']['project'],row['city']['project_design'],row['city']['waiting']),
                             (6,68,'Rover Formers',[]))


class ClassicRivalColonyTurn290Tests(FarmCarryForward, unittest.TestCase):
    end_turn = 290
    file = 'RIVALASH.SAV'
    file_sha256 = 'ece4801c9b9864ad27e936ebdac0d271d49ca75f31194ce5ed0590b5ea01aca7'
    expected_minerals = [46,47,48,49]+[0]*7

    def test_second_rover_build_is_original_settlement_with_painted_notice(self):
        event = self.record['second_rover_birth']
        first, focused, built, after = event['native_samples']
        self.assertEqual([r['city']['minerals'] for r in (first,focused,built,after)],[49,49,0,0])
        self.assertEqual([len(r['gaian_rover_formers']) for r in (first,focused,built,after)],[1,1,2,2])
        self.assertEqual(first['native_world_sha256'],focused['native_world_sha256'])
        self.assertEqual(first['gaian_rover_formers'][0],built['gaian_rover_formers'][0])
        new = built['gaian_rover_formers'][1]
        self.assertEqual((new['runtime_id'],new['tile'],new['owner'],new['prototype'],new['home'],new['order'],new['spent'],new['damage']),
                         (125,[67,57],1,68,0,0,0,0))
        self.assertEqual(self.actions[focused['checkpoint']]['to'],built['checkpoint'])
        self.assertEqual(event['receipt_at_settlement'],self.turns[2385]['checkpoint'])
        self.assertTrue(event['notice_is_painted_map_message'])
        painted = self.checkpoints[built['checkpoint']]['observed_elements']
        self.assertEqual(painted['production_notice'],{'label':"GAIA'S LANDING BUILDS ROVER FORMERS.",'bounds':[294,589,500,599]})
        self.assertEqual(painted['city_map_project']['label'],'(ROVER FORMERS)')
        self.assertEqual([len(r['gaian_rover_formers']) for r in self.record['rover_formers_native_samples']],[1]*4+[2]*7)
        indexed = [r for r in campaign_locations(ROOT,('point','rectangle')) if r['case']==self.case]
        self.assertTrue(any(r['space']==VIEWPORT_SPACE and r['checkpoint']==built['checkpoint'] and
                            r['bounds']==painted['production_notice']['bounds'] for r in indexed))
        birth, = [r for r in indexed if r.get('first_observed_at_birth')]
        self.assertEqual((birth['point'], birth['actor']['native_slot'], birth['home_base_id']), ([67, 57], 125, 0))
        self.assertEqual(birth['viewport_sha256'], self.checkpoints[built['checkpoint']]['frame_sha256'])
        for point in ([67,57],[67,59]):
            self.assertTrue(any(r['space']==MAP_TILE and r['checkpoint']=='MY2385' and r['point']==point and
                                r['actor']['owner_slot']==1 for r in indexed))
