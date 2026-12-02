"""Verify the original Classic farm command and its measured turn-250 source."""

import unittest

from original_locations import VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import digest
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT, cities


class ClassicRivalColonyTurn250Tests(CadenceSlice, unittest.TestCase):
    end_turn = 250
    file = 'RIVALKIT.SAV'
    file_sha256 = '7b667337dd940fc461dd9c568e421b9322687633dde50013d02be47523342029'
    expected_minerals = [11]*5+list(range(12,18))
    first_actor = 2307

    def test_gaian_growth_and_observed_rival_production(self):
        samples = self.record['rover_formers_native_samples']
        self.assertEqual([row['city']['population'] for row in samples], [5]*4+[6]*7)
        for row in samples:
            self.assertEqual((row['city']['project'], row['city']['project_design']), (68,'Rover Formers'))
            rover, = row['gaian_rover_formers']
            self.assertEqual((rover['tile'], rover['owner'], rover['home'], rover['order'], rover['spent']),
                             ([67,59],1,0,0,0))
        self.assertEqual(self.record['new_rival_sites'], [])
        for year, tile, project, stock in ((2341,(55,31),6,8),(2342,(55,31),-11,12),
                                            (2343,(55,31),197,14),(2351,(55,31),197,39),
                                            (2349,(75,31),133,18),(2350,(75,31),132,22),
                                            (2351,(75,31),140,26)):
            base = cities(self.turns[year])[tile]
            self.assertEqual((base['project'], base['minerals']), (project,stock))

    def test_original_channel_focus_and_perihelion_notice(self):
        default, focused = self.record['incoming_channel_checkpoints']
        first, selected = self.checkpoints[default], self.checkpoints[focused]
        self.assertEqual(first['native_world_sha256'], selected['native_world_sha256'])
        for p, label in ((first,'YES, SWITCH TO MAIN VIEWSCREEN.'),(selected,'NO, CLOSE THE CHANNEL.')):
            pane = p['observed_elements']
            self.assertIn('SISTER MIRIAM OF THE BELIEVERS ON CHANNEL 5.',pane['prompt']['label'])
            self.assertEqual([choice['label'] for choice in pane['choices'] if choice['selected']],[label])
            self.assertEqual(pane['painted_mission_year']['label'],'MISSION YEAR 2342')
        self.assertEqual(self.actions[default]['bounds'],[183,436,838,456])
        self.assertEqual(self.actions[focused]['bounds'],[183,488,838,508])
        notice, = self.record['original_informational_notices']
        self.assertEqual((notice['view'],notice['reviewed_year'],notice['painted_mission_year']['label']),
                         ('planetologist-perihelion',2350,'MISSION YEAR 2350'))
        frame = self.checkpoints[notice['checkpoint']]['observed_elements']
        self.assertTrue(any('APPROACHING PERIHELION' in line['label'] for line in frame['message']))
        self.assertEqual(self.actions[notice['checkpoint']]['bounds'],[182,422,840,442])

    def test_original_farm_order_controls_and_native_impact(self):
        field = self.record['post_save_field']
        save, = self.record['original_save_receipts']
        self.assertTrue(field['same_original_process'])
        self.assertEqual((field['checkpoints'],field['inputs']), (7,6))
        self.assertEqual(field['observer_handoff']['from'],'my2351-after-save')
        self.assertEqual(field['observer_handoff']['input'],'none')
        self.assertEqual(field['native_world_before_sha256'],save['before_native_sha256'])
        self.assertEqual(field['protected_saves'],save['prior_saves_preserved']|{save['file']:save['sha256']})
        samples = field['native_samples']
        self.assertEqual([r['rover']['order'] for r in samples],[0,0,0,0,0,4,4])
        self.assertEqual([r['rover']['spent'] for r in samples],[0,0,0,0,0,6,6])
        self.assertEqual([r['target'] for r in samples],[samples[0]['target']]*len(samples))
        for r in samples:
            rover, tile = r['rover'],r['target']
            self.assertEqual((rover['runtime_id'],rover['prototype'],rover['home'],rover['tile']),(45,68,0,[67,59]))
            self.assertEqual((tile['items'],tile['road'],tile['farm']),(1052678,True,False))
        after, before = field['world_after'], self.turns[2351]
        self.assertEqual(after['neutral_units'],before['neutral_units'])
        self.assertEqual(after['tile_sample_sha256'],before['tile_sample_sha256'])
        self.assertEqual(after['all_factions'][1:],before['all_factions'][1:])
        self.assertEqual(after['all_factions'][0]['cities'],before['all_factions'][0]['cities'])
        self.assertEqual([u for u in after['all_factions'][0]['units'] if u['prototype']!=68],
                         [u for u in before['all_factions'][0]['units'] if u['prototype']!=68])
        prefix = 'my2351-post-save-field-'
        opening = self.checkpoints[prefix+'map']['observed_elements']
        self.assertEqual(opening['map_pick']['point'],[528,360])
        self.assertEqual(opening['map_pick']['tile_xy'],[67,59])
        self.assertEqual(opening['native_camera']['target_tile_xy'],[67,57])
        self.assertEqual(self.checkpoints[prefix+'rover-selected']['observed_elements']['native_camera']['target_tile_xy'],[67,59])
        self.assertEqual(self.actions[prefix+'map']['input_viewport_point'],opening['map_pick']['point'])
        selected = self.checkpoints[prefix+'terraform-after-close-input']['observed_elements']
        self.assertTrue(any(e['id']=='guide-residual' for e in selected['elements']))
        self.assertEqual(len(selected['root_menu']['entries']),9)
        self.assertEqual(len(selected['terraform_rows']),21)
        row = selected['terraform_rows'][0]
        self.assertEqual((row['label'],row['bounds'],row['shortcut']['label']),('CULTIVATE FARM (4 TURNS)',[140,1,491,21],'F'))
        action = self.actions[prefix+'terraform-after-close-input']
        self.assertEqual((action['bounds'],action['input_viewport_point']),([140,1,491,21],[315,11]))
        rects = [r for r in campaign_locations(ROOT,('rectangle',)) if r['case']==self.case]
        self.assertTrue(any(r['space']==VIEWPORT_SPACE and r['checkpoint']==action['from'] and r['bounds']==action['bounds'] for r in rects))
        points = [r for r in campaign_locations(ROOT, ('point',))
                  if r['case'] in (self.case, f'classic-rival-colony-cadence-continue-turn-{self.end_turn - 10}')]
        activation, = (r for r in points if r['case'] == self.case and r['checkpoint'] == prefix+'map'
                       and r['space'] == VIEWPORT_SPACE)
        target, = (r for r in points if r['pointer'] == activation['target_tile_pointer'])
        region, = (r for r in rects if r['pointer'] == activation['control_pointer'])
        self.assertEqual((activation['point'], target['point'], region['bounds']), ([528, 360], [67, 59], [510, 348, 545, 371]))
        self.assertTrue(activation['target_canvas_pointer'].endswith('/map_pick/point'))
        road = {r['pointer']: r for r in points if r['label'] == 'Original road target'}
        pending, settled = (road[f'/road_target_native_samples/{i}/target/tile'] for i in (3, 4))
        self.assertEqual((pending['point'], settled['point']), ([67, 59], [67, 59]))
        self.assertEqual([r['terrain_state']['road'] for r in (pending, settled)], [False, True])
        self.assertNotEqual(pending['source_receipt_sha256'], settled['source_receipt_sha256'])
        self.assertTrue(digest(self.record['provenance']['post_save_field_receipt_sha256']))
