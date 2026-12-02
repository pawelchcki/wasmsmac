"""Verify the original Classic Rover Formers move and ordinary road command."""

import unittest

from original_locations import VIEWPORT_SPACE, campaign_locations
from state_trace.oak_production_milestones_contract import digest
from test_classic_rival_colony_turn_180_reference import CadenceSlice, ROOT, cities


class ClassicRivalColonyTurn230Tests(CadenceSlice, unittest.TestCase):
    end_turn = 230
    file = 'RIVALSEL.SAV'
    file_sha256 = '6691ea5518c23e5972483153a8bb3ca1486ad9621dcebf5b8c1441efe27eac59'
    expected_minerals = [11] * 11
    first_actor = 2307

    def test_city_queue_and_genuine_original_notice(self):
        for row in self.record['rover_formers_native_samples']:
            self.assertEqual((row['city']['project'], row['city']['project_design']), (68, 'Rover Formers'))
            rover, = row['gaian_rover_formers']
            self.assertEqual((rover['tile'], rover['owner'], rover['home']), ([67, 57], 1, 0))
        stage = 'my2323-advance'
        frame = self.checkpoints[stage]['observed_elements']
        self.assertEqual(frame['technology'], {'label': 'INFORMATION NETWORKS', 'bounds': [351, 136, 675, 167]})
        self.assertEqual(self.actions[stage]['bounds'], [252, 649, 772, 669])
        site, = self.record['new_rival_sites']
        self.assertNotIn((67, 69), cities(self.turns[2330]))
        self.assertEqual(site['site'], cities(self.turns[2331])[(67, 69)])
        self.assertEqual((site['year'], site['site']['name'], site['site']['owner'], site['site']['project'], site['site']['minerals']),
                         (2331, 'The Word of God', 6, 391, 10))

    def test_original_field_geometry_and_actual_command(self):
        field = self.record['post_save_field']
        self.assertTrue(field['same_original_process'])
        self.assertEqual((field['checkpoints'],field['inputs']), (8,7))
        prefix = 'my2331-post-save-field-'
        map_action = self.actions[prefix+'map']
        self.assertEqual((map_action['bounds'], map_action['input_viewport_point']), ([369,717,398,740], [380,729]))
        self.assertEqual(self.actions[prefix+'rover-selected']['key'], 'KP_Down')
        self.assertEqual(self.actions[prefix+'rover-south']['bounds'], [356,725,682,745])
        menu = self.checkpoints[prefix+'terraform-menu']['observed_elements']
        self.assertEqual(len(menu['root_menu']['entries']), 9)
        self.assertEqual(len(menu['terraform_rows']), 21)
        self.assertEqual([row['label'] for row in menu['root_menu']['entries'] if row['focused']], ['TERRAFORM'])
        build, = [row for row in menu['terraform_rows'] if row['label'] == 'BUILD ROAD (2 TURN)']
        self.assertEqual((build['bounds'], build['shortcut']['label']), ([140,101,491,121], 'R'))
        self.assertEqual((self.actions[prefix+'terraform-menu']['bounds'], self.actions[prefix+'terraform-menu']['input_viewport_point']),
                         (build['bounds'], [315,111]))
        self.assertEqual(menu['selected_native_tile_label']['label'], '(67, 59)')
        self.assertEqual(menu['tile_ground_label']['label'], 'ROLLING & MOIST')
        rectangles = [p for p in campaign_locations(ROOT, ('rectangle',)) if p['case'] == self.case]
        for stage, bounds in (('map', map_action['bounds']), ('rover-south', [356,725,682,745]),
                              ('terraform-menu', build['bounds'])):
            self.assertTrue(any(p['checkpoint'] == prefix+stage and p['space'] == VIEWPORT_SPACE and p['bounds'] == bounds
                                for p in rectangles))

    def test_field_follows_save_and_changes_only_the_expected_world_elements(self):
        field = self.record['post_save_field']
        save, = self.record['original_save_receipts']
        self.assertEqual(field['protected_saves'], save['prior_saves_preserved'] | {save['file']:save['sha256']})
        self.assertEqual(field['observer_handoff']['from'], 'my2331-after-save')
        self.assertEqual(field['observer_handoff']['input'], 'none')
        self.assertEqual(field['native_world_before_sha256'], save['before_native_sha256'])
        self.assertNotEqual(field['native_world_after_sha256'], field['native_world_before_sha256'])
        for key in ('post_save_field_receipt_sha256','post_save_field_observer_sha256','post_save_field_projector_sha256'):
            self.assertTrue(digest(self.record['provenance'][key]))
        before = self.turns[2331]
        after = field['world_after']
        self.assertEqual(before['neutral_units'], after['neutral_units'])
        self.assertEqual(before['all_factions'][1:], after['all_factions'][1:])
        human_before, human_after = before['all_factions'][0], after['all_factions'][0]
        self.assertEqual(human_before['cities'], human_after['cities'])
        self.assertEqual([u for u in human_before['units'] if u['prototype'] != 68],
                         [u for u in human_after['units'] if u['prototype'] != 68])
        samples = field['native_samples']
        self.assertEqual([sample['rover']['tile'] for sample in samples], [[67,57]]*2+[[67,59]]*6)
        self.assertEqual([sample['rover']['spent'] for sample in samples], [0,0,3,3,3,3,6,6])
        self.assertEqual([sample['rover']['order'] for sample in samples], [0]*6+[9,9])
        for sample in samples:
            rover, target = sample['rover'], sample['target']
            self.assertEqual((rover['runtime_id'], rover['prototype'], rover['home'], rover['damage']), (58,68,0,0))
            self.assertEqual((target['tile'], target['tile_offset_bytes'], target['road']), ([67,59],105292,False))
