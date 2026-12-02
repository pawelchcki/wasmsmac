"""Verify original Classic Solar Collector issuance with an independent farm control."""

import unittest

from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT, cities


class ClassicRivalColonyTurn310Tests(CadenceSlice, unittest.TestCase):
    end_turn = 310
    file = 'RIVALCUB.SAV'
    file_sha256 = '78716874e4dbedfd4ca533b45a79970c42201fd6603e4d9c8100d3b713e1f527'
    expected_minerals = [0]+list(range(10))
    first_actor = 2307

    def test_safe_original_solar_order_with_untouched_farm_control(self):
        field = self.record['post_save_field']
        save, = self.record['original_save_receipts']
        self.assertEqual((field['checkpoints'],field['inputs'],field['target']),(9,8,[68,58]))
        self.assertEqual(field['observation_mode'],'original-field-order')
        self.assertEqual(field['native_world_before_sha256'],save['before_native_sha256'])
        self.assertEqual(field['protected_saves'],save['prior_saves_preserved']|{save['file']:save['sha256']})
        sample = field['native_samples']
        old, old_tile = sample[0]['older_rover'], sample[0]['older_tile']
        self.assertEqual((old['runtime_id'],old['tile'],old['home'],old['order'],old['spent']),(23,[67,59],0,4,0))
        self.assertEqual((old_tile['road'],old_tile['farm']),(True,False))
        for row in sample:
            self.assertEqual((row['older_rover'],row['older_tile']),(old,old_tile))
            moved = row['newer_rover']
            self.assertEqual((moved['runtime_id'],moved['owner'],moved['prototype'],moved['home'],moved['damage']),(96,1,68,0,0))
            self.assertFalse(row['new_tile']['solar'])
        self.assertEqual([r['newer_rover']['tile'] for r in sample],[[67,57]]*2+[[68,58]]*7)
        self.assertEqual([r['newer_rover']['spent'] for r in sample],[0,0,3,3,3,3,6,6,6])
        self.assertEqual([r['newer_rover']['order'] for r in sample],[0]*6+[7]*3)
        self.assertEqual([r['new_tile']['items'] for r in sample],[1052672]*2+[1052674]*7)
        before, after = self.turns[2411], field['world_after']
        self.assertEqual(before['neutral_units'],after['neutral_units'])
        self.assertEqual(before['all_factions'][1:],after['all_factions'][1:])
        self.assertEqual(before['all_factions'][0]['cities'],after['all_factions'][0]['cities'])
        self.assertEqual([u for u in before['all_factions'][0]['units'] if u['runtime_id']!=96],
                         [u for u in after['all_factions'][0]['units'] if u['runtime_id']!=96])
        prefix = 'my2411-post-save-field-'
        self.assertEqual(self.actions[prefix+'rover-selected']['key'],'KP_Next')
        self.assertEqual(self.actions[prefix+'rover-selected']['native_destination'],[68,58])
        self.assertEqual(self.checkpoints[prefix+'rover-selected']['observed_elements']['unit_hud']['moves']['label'],'MOVES: 2')
        menu = self.checkpoints[prefix+'terraform-menu']['observed_elements']
        self.assertEqual(menu['unit_hud']['moves']['label'],'MOVES: 1')
        self.assertEqual(menu['tile_hud']['coordinates']['label'],'(68, 58)')
        self.assertEqual(menu['tile_hud']['ground']['label'],'ROLLING & MOIST')
        self.assertEqual(len(menu['terraform_rows']),21)
        choice, = [r for r in menu['terraform_rows'] if r['label']=='CONSTRUCT SOLAR COLLECTOR (6 TURNS)']
        action = self.actions[prefix+'terraform-menu']
        self.assertEqual((choice['bounds'],action['bounds'],action['input_viewport_point']),([140,41,491,61],[140,41,491,61],[315,51]))
        self.assertEqual(choice['shortcut']['label'],'S')
        self.assertEqual(self.actions[prefix+'solar-order-menu-closed']['bounds'],[327,725,624,745])
        self.assertEqual(self.checkpoints[prefix+'solar-order-map']['observed_elements']['selected_actor']['label'],'SCOUT PATROL')
        indexed = [r for r in campaign_locations(ROOT, ('point', 'rectangle')) if r['case'] == self.case]
        self.assertTrue(any(r['space'] == VIEWPORT_SPACE and r['checkpoint'] == action['from']
                            and r.get('bounds') == action['bounds'] for r in indexed))
        occupant, = (r for r in indexed if r['label'] == 'ROVER FORMERS OCCUPANT')
        sprite, = (r for r in indexed if r['pointer'] == occupant['control_pointer'])
        self.assertEqual((occupant['point'], sprite['bounds']), ([380, 729], [369, 717, 398, 740]))
        movement, = (r for r in indexed if r.get('original_key') == 'KP_Next')
        self.assertEqual((movement['space'], movement['point']), ('original-map-tile', [68, 58]))
        target_rows = [r for r in indexed if r['pointer'].startswith('/post_save_field/native_samples/')]
        self.assertEqual(len(target_rows), 18)
        self.assertEqual([r['point'] for r in target_rows], [[67, 59], [68, 58]] * 9)
        self.assertTrue(all(not r['terrain_state']['solar'] for r in target_rows))
        native = [r for r in indexed if r['pointer'].startswith('/observed_virtual_world_build/')]
        self.assertEqual([(r['point'], r['production_project']) for r in native], [([78, 60], q) for q in (-45, -45, 390, 390)])

    def test_project_completion_actual_pending_readback_and_research(self):
        result = self.record['observed_virtual_world_build']
        phases = result['measured_city_phases']
        self.assertEqual([(r['town']['project'],r['town']['minerals']) for r in phases],[(-45,355),(-45,3),(390,3),(390,11)])
        self.assertTrue(all(r['town']['tile']==[78,60] and r['town']['owner']==6 for r in phases))
        stage = result['painted_build_checkpoint']
        view = self.checkpoints[stage]['observed_elements']
        self.assertTrue(any('THE HAND OF GOD (BELIEVING) BUILDS THE VIRTUAL WORLD' in line['label'] for line in view['message']))
        self.assertEqual(view['painted_mission_year']['label'],'MISSION YEAR 2405')
        self.assertEqual(self.actions[stage]['bounds'],[182,488,840,508])
        self.assertEqual(self.actions[stage]['to'],phases[2]['checkpoint'])
        tech = self.checkpoints['my2410-advance']['observed_elements']['technology']
        self.assertEqual(tech['label'],'DOCTRINE: LOYALTY')
        choices = self.checkpoints['my2410-advance-after-research-breakthrough']['observed_elements']['choices']
        self.assertEqual([r['discipline'] for r in choices if r['checked']],['EXPLORE'])
        self.assertEqual([x['view'] for x in self.record['original_informational_notices']],
                         ['operations-virtual-world-built','netflash-morgan-command-nexus','netflash-believers-command-nexus'])
        colony, = self.record['new_rival_sites']
        self.assertEqual((colony['year'],colony['site']['tile'],colony['site']['name'],colony['site']['project']),(2411,[4,64],'Loaves and Fishes',391))
        self.assertEqual(cities(self.turns[2411])[(67,57)]['population'],7)
