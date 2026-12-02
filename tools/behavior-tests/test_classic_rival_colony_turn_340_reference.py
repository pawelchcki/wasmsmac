"""Verify original Classic dual improvements and the Morgan site observation."""

import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT, cities


class ClassicRivalColonyTurn340Tests(CadenceSlice, unittest.TestCase):
    end_turn = 340
    file = 'RIVALFIR.SAV'
    file_sha256 = '649908117c6a97efaec07ad31eddcfe77a7b1a20b3a764027c01fc75fbd7b2f3'
    expected_minerals = [19]*11
    first_actor = 2307

    def test_both_original_field_orders_remain_pending(self):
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
            self.assertEqual((new['prototype'],new['owner'],new['home'],new['order'],new['spent'],new['damage']),(68,1,0,7,0,0))
        workers = self.record['rover_formers_native_samples']
        self.assertEqual([r['runtime_id'] for r in workers[-1]['gaian_rover_formers']],[19,70])
        self.assertEqual([(r['city']['population'],r['city']['project'],r['city']['minerals']) for r in workers],[(5,68,19)]*11)
        indexed = [p for p in campaign_locations(ROOT,('point',)) if p['case']==self.case]
        for tile in ([67,59],[68,58]):
            self.assertTrue(any(p['space']==MAP_TILE and p['checkpoint']=='MY2441' and p['point']==tile
                                and p['actor']['owner_slot']==1 for p in indexed))

    def test_miriam_actual_focus_and_original_acknowledgment(self):
        default, focused = self.record['incoming_channel_checkpoints']
        first, second = self.checkpoints[default], self.checkpoints[focused]
        self.assertEqual(first['native_world_sha256'],second['native_world_sha256'])
        for stage,choice in zip((first,second),('YES, SWITCH TO MAIN VIEWSCREEN.','NO, CLOSE THE CHANNEL.'),strict=True):
            pane = stage['observed_elements']
            self.assertIn('SISTER MIRIAM OF THE BELIEVERS ON CHANNEL 5.',pane['prompt']['label'])
            self.assertEqual(pane['painted_mission_year']['label'],'MISSION YEAR 2433')
            self.assertEqual([r['label'] for r in pane['choices'] if r['selected']],[choice])
        self.assertEqual(self.actions[default]['bounds'],[183,436,838,456])
        self.assertEqual(self.actions[focused]['bounds'],[183,488,838,508])
        self.assertEqual(self.actions[focused]['to'],self.turns[2434]['checkpoint'])
        self.assertNotEqual(second['native_world_sha256'],self.turns[2434]['provenance']['native_world_sha256'])
        indexed = [p for p in campaign_locations(ROOT,('rectangle',)) if p['case']==self.case]
        self.assertTrue(any(p['space']==VIEWPORT_SPACE and p['checkpoint']==focused and p['bounds']==[183,488,838,508]
                            for p in indexed))

    def test_distinct_site_and_queue_link_to_actual_native_homed_actors(self):
        absent, first, before, after = self.record['morgan_site_phases']
        self.assertEqual(absent['cities_here'],[])
        self.assertEqual(self.parent['morgan_site_phases'][-1]['cities_here'],absent['cities_here'])
        self.assertEqual((first['checkpoint'],first['cities_here'][0]['name'],first['cities_here'][0]['owner']),
                         ('my2432-advance','Morgan Construction',4))
        positions = [cities(self.turns[y])[(49,45)] for y in range(2432,2442)]
        self.assertEqual([r['minerals'] for r in positions],[0,8,15,21,26,30,33,36,38,4])
        self.assertEqual([(p['cities_here'][0]['project'],p['cities_here'][0]['minerals']) for p in (before,after)],[(260,38),(262,4)])
        self.assertEqual(before['local_city_home_actors'],[])
        self.assertEqual([(r['prototype'],r['home'],r['tile']) for r in after['local_city_home_actors']],
                         [(262,36,[58,42]),(260,36,[49,45])])
        final = self.turns[2441]
        self.assertEqual(len(cities(final)),37)
        self.assertEqual(sum(len(x['units']) for x in final['all_factions'])+len(final['neutral_units']),146)
