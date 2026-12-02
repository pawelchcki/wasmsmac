"""Verify the original Classic pending farm, market notice, and rival cities."""

import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import digest
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT, VIEWPORT, cities
from ui.classic_menu_locations_original import CLASSIC_SHA256


class ClassicRivalColonyTurn260Tests(CadenceSlice, unittest.TestCase):
    end_turn = 260
    file = 'RIVALZAC.SAV'
    file_sha256 = 'a1ccf68afdae27e608ebda8268b2ef4bba9d609b95c0c845f5d4d80e983044a8'
    expected_minerals = list(range(17,28))
    first_actor = 2307

    def test_exact_native_source_and_same_live_process(self):
        field = self.parent['post_save_field']
        current = self.turns[2351]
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
        self.assertEqual(handoff['input'],'none')
        self.assertEqual(handoff['from'],field['native_samples'][-1]['checkpoint'])
        self.assertEqual(handoff['to'],current['checkpoint'])
        self.assertEqual(handoff['native_world_sha256'],field['native_world_after_sha256'])
        self.assertEqual(handoff['native_world_sha256'],current['provenance']['native_world_sha256'])
        self.assertNotEqual(handoff['native_world_sha256'],self.parent['original_save_receipts'][-1]['before_native_sha256'])

    def test_farm_remains_pending_on_the_roaded_tile(self):
        target = self.record['cultivation_target_native_samples']
        self.assertEqual([row['checkpoint'] for row in target],list(self.checkpoints))
        for sample in target:
            t = sample['target']
            rover, = sample['gaian_rover_formers']
            self.assertEqual((t['tile'],t['tile_offset_bytes'],t['contour'],t['items'],t['road'],t['farm']),
                             ([67,59],105292,3,1052678,True,False))
            self.assertEqual(t['faction_item_words'],[1052678,0,0,0,4096,4096,0])
            self.assertEqual((rover['tile'],rover['prototype'],rover['owner'],rover['home'],rover['order'],rover['damage']),
                             ([67,59],68,1,0,4,0))
            self.assertTrue(digest(sample['target_tile_receipt_sha256']))
            self.assertEqual(sample['native_world_sha256'],self.checkpoints[sample['checkpoint']]['native_world_sha256'])
        workers = self.record['rover_formers_native_samples']
        self.assertEqual([r['gaian_rover_formers'][0]['spent'] for r in workers],[6]+[0]*10)
        self.assertEqual([r['city']['project'] for r in workers],[68]*11)
        self.assertEqual([r['city']['population'] for r in workers],[6]*11)
        stable = target[0]['target']['raw_tile_sha256']
        by_year = {p['checkpoint']:p['target']['raw_tile_sha256'] for p in target}
        divergent = by_year['my2354-advance']
        self.assertNotEqual(divergent,stable)
        for year,turn in self.turns.items():
            self.assertEqual(by_year[turn['checkpoint']],divergent if 2354 <= year <= 2357 else stable)
        self.assertEqual(target[-1]['native_world_sha256'],self.record['original_save_receipts'][0]['before_native_sha256'])

    def test_genuine_market_notice_and_new_rival_sites(self):
        notice, = self.record['original_informational_notices']
        self.assertEqual((notice['view'],notice['reviewed_year'],notice['painted_mission_year']['label'],
                          notice['announced_market_deadline_year']),('economist-morgan-market',2353,'MISSION YEAR 2352',2372))
        frame = self.checkpoints[notice['checkpoint']]['observed_elements']
        self.assertTrue(any('GLOBAL ENERGY MARKET' in row['label'] for row in frame['message']))
        action = self.actions[notice['checkpoint']]
        self.assertEqual((action['bounds'],action['input_viewport_point'],action['to']),
                         ([182,422,840,442],[511,432],self.turns[2353]['checkpoint']))
        sites = self.record['new_rival_sites']
        expected = [(2358,'Morgan Transport',[51,41],4,265,0),
                    (2358,"The Lord's Grace",[26,34],6,391,10),
                    (2360,'Hole of Aspiration',[70,20],2,130,10)]
        observed = [(r['year'],b['name'],b['tile'],b['owner'],b['project'],b['minerals']) for r in sites for b in (r['site'],)]
        self.assertEqual(observed,expected)
        for seen in sites:
            pos = tuple(seen['site']['tile'])
            self.assertNotIn(pos,cities(self.turns[seen['year']-1]))
            self.assertEqual(cities(self.turns[seen['year']])[pos],seen['site'])
        indexed = [r for r in campaign_locations(ROOT,('point','rectangle')) if r['case']==self.case]
        self.assertTrue(any(r['space']==VIEWPORT_SPACE and r['checkpoint']==action['from'] and r['bounds']==action['bounds'] for r in indexed))
        self.assertTrue(any(r['space']==MAP_TILE and r['checkpoint']=='MY2361' and r['point']==[67,59]
                            and r['actor']['owner_slot']==1 for r in indexed))
