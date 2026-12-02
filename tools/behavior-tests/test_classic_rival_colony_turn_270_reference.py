"""Verify the original Classic farm's genuine map readback and rival notices."""

import unittest

from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT, cities


class ClassicRivalColonyTurn270Tests(CadenceSlice, unittest.TestCase):
    end_turn = 270
    file = 'RIVALICE.SAV'
    file_sha256 = '35937eaceed2b25ef2219b91a6e3d329bc3a342ac03d5acb68a4883ff5e2eb6a'
    expected_minerals = list(range(27,38))
    first_actor = 2307

    def test_pending_farm_native_samples_and_original_readback(self):
        tile_samples = self.record['farm_target_native_samples']
        for row in tile_samples:
            tile = row['target']
            rover, = row['gaian_rover_formers']
            self.assertEqual((tile['tile'],tile['tile_offset_bytes'],tile['items'],tile['road'],tile['farm']),
                             ([67,59],105292,1052678,True,False))
            self.assertEqual((rover['tile'],rover['home'],rover['prototype'],rover['order'],rover['spent']),([67,59],0,68,4,0))
        field = self.record['post_save_field']
        save, = self.record['original_save_receipts']
        self.assertEqual((field['checkpoints'],field['inputs'],field['painted_turns_to_go']),(3,2,3))
        self.assertEqual(field['native_world_before_sha256'],field['native_world_after_sha256'])
        self.assertEqual(field['native_world_before_sha256'],save['before_native_sha256'])
        self.assertEqual(field['protected_saves'],save['prior_saves_preserved']|{save['file']:save['sha256']})
        self.assertEqual([x['rover']['order'] for x in field['native_samples']],[4,4,4])
        self.assertEqual([x['rover']['runtime_id'] for x in field['native_samples']],[29,29,29])
        for key in ('all_factions','neutral_units','tile_sample_sha256'):
            self.assertEqual(field['world_after'][key],self.turns[2371][key])
        stamp = 'my2371-post-save-field-'
        self.assertEqual((self.actions[stamp+'map']['mouse_button'],self.actions[stamp+'map']['input_viewport_point']), (3,[528,312]))
        context = self.checkpoints[stamp+'tile-context']['observed_elements']['map_context']['rows']
        self.assertEqual(len(context),10)
        clicked = self.actions[stamp+'tile-context']
        row, = [r for r in context if r['label']=='INFO ON THIS SQUARE']
        self.assertEqual((clicked['label'],clicked['bounds'],clicked['input_viewport_point']),
                         (row['label'],row['bounds'],[653,543]))
        status = self.checkpoints[stamp+'tile-information']['observed_elements']
        self.assertEqual(status['unit_hud']['order'],{'label':'CULTIVATE FARM','bounds':[15,698,92,707]})
        self.assertEqual(status['unit_hud']['work_estimate'],{'label':'TURNS TO GO: 3','bounds':[14,712,108,721]})
        self.assertEqual(status['occupant_estimate']['label'],'3 TURNS')
        self.assertEqual(status['tile_hud']['road']['label'],'ROAD')
        index = [r for r in campaign_locations(ROOT, ('point', 'rectangle')) if r['case'] == self.case]
        self.assertTrue(any(r['space'] == VIEWPORT_SPACE and r['checkpoint'] == clicked['from']
                            and r.get('bounds') == row['bounds'] for r in index))
        context_click, = (r for r in index if r['checkpoint'] == stamp+'map' and r.get('mouse_button') == 3)
        target, = (r for r in index if r['pointer'] == context_click['target_tile_pointer'])
        guard, = (r for r in index if r['pointer'] == context_click['control_pointer'])
        self.assertEqual((context_click['point'], target['point'], guard['bounds']), ([528, 312], [67, 59], [510, 301, 546, 325]))
        pending = [r for r in index if r['label'] == 'Original farm target']
        self.assertEqual(len(pending), len(tile_samples))
        self.assertTrue(all(r['terrain_state']['farm'] is False for r in pending))

    def test_research_and_genuine_rival_authorizations(self):
        reward = self.checkpoints['my2364-advance']['observed_elements']
        self.assertEqual(reward['technology'],{'label':'PLANETARY NETWORKS','bounds':[364,136,662,175]})
        self.assertEqual(self.actions['my2364-advance']['bounds'],[252,649,772,669])
        offered = self.checkpoints['my2364-advance-after-research-breakthrough']['observed_elements']
        self.assertEqual([r['label'] for r in offered['choices'] if r['selected']],['NO.'])
        notices = self.record['original_informational_notices']
        self.assertEqual([r['view'] for r in notices],['netflash-virtual-world-authorization',
                         'netflash-morgan-virtual-world-authorization','planetologist-perihelion-ended'])
        for notice, needle in zip(notices,('SISTER MIRIAM','CEO MORGAN','HAS RECEDED FROM PERIHELION'),strict=True):
            frame = self.checkpoints[notice['checkpoint']]['observed_elements']
            self.assertTrue(any(needle in line['label'] for line in frame['message']))
            self.assertEqual(self.actions[notice['checkpoint']]['bounds'],[182,422,840,442])
        site, = self.record['new_rival_sites']
        self.assertEqual((site['year'],site['site']['name'],site['site']['tile'],site['site']['owner']),
                         (2369,"Godwinson's Hope",[14,24],6))
        self.assertNotIn((14,24),cities(self.turns[2368]))
        self.assertEqual(cities(self.turns[2371])[(14,24)]['minerals'],20)
