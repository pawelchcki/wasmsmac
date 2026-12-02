"""Verify the fresh original Classic Sensor replay and second bounded stop."""

import unittest

from compare import read_json
from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import ROOT, RECORDS, cities


class ClassicRivalColonySensorReplayStopTests(unittest.TestCase):
    case = 'classic-rival-colony-cadence-sensor-replay-stop-turn-426'

    @classmethod
    def setUpClass(cls):
        cls.record=read_json(RECORDS/f'{cls.case}.json')
        cls.first=read_json(RECORDS/'classic-rival-colony-cadence-stop-turn-426.json')
        cls.source=read_json(RECORDS/'classic-rival-colony-cadence-continue-turn-420.json')
        cls.points={r['checkpoint']:r for r in cls.record['human_measured_geometry']}
        cls.actions={r['from']:r for r in cls.record['actual_inputs']}

    def test_exact_fresh_original_load_and_guarded_sensor_route_match(self):
        load=self.record['source_load_handoff']
        old_save,=self.source['original_save_receipts']
        self.assertFalse(load['same_process_as_original_t426'])
        self.assertEqual(load['source_save_sha256'],old_save['sha256'])
        self.assertEqual(load['source_world_sha256'],old_save['before_native_sha256'])
        for field in ('embedded_dest_absent_before_shadow','embedded_parent_resolves_to_new_private_game',
                      'owner_private_directory','different_source_destination_inode','all_42_cadence_copies_verified_in_new_game'):
            self.assertTrue(load[field],field)
        selection=self.points['reload-selector']['observed_elements']
        self.assertEqual([r['label'] for r in selection['rows'] if r['selected']],['RIVALOAK.SAV'])
        self.assertEqual(self.points['reload-confirm-year']['observed_elements']['mission_year']['label'],'MISSION YEAR 2521')
        route=self.record['field_sensor_order']
        self.assertEqual(route['native_world_before_sha256'],load['source_world_sha256'])
        self.assertEqual(route['native_world_after_sha256'],self.first['field_sensor_order']['native_world_after_sha256'])
        same=route['matched_first_original_checkpoints']
        self.assertEqual(len(same),11)
        for proof,previous in zip(same,self.first['human_measured_geometry'][:11],strict=True):
            checkpoint=proof['checkpoint']; new=self.points[checkpoint]
            self.assertTrue(proof['observed_locations_and_native_world_exact'])
            self.assertEqual(proof['first_frame_sha256'],previous['frame_sha256'])
            self.assertEqual(proof['repeat_frame_sha256'],new['frame_sha256'])
            for k in ('observed_elements','native_world_sha256','camera_observation_receipt_sha256','tile_observation_receipt_sha256'):
                self.assertEqual(new[k],previous[k],(checkpoint,k))
        self.assertEqual(self.record['actual_inputs'][3:13],self.first['actual_inputs'][:10])
        indexed=[r for r in campaign_locations(ROOT,('rectangle',)) if r['case']==self.case]
        self.assertTrue(any(r['space']==VIEWPORT_SPACE and r['checkpoint']=='my2521-third-rover-terraform-menu' and
                            r['bounds']==[140,121,491,141] for r in indexed))

    def test_six_worlds_diverge_and_sensor_and_older_orders_match(self):
        timeline=self.record['comparison_to_first_sensor_run']
        self.assertEqual([r['year'] for r in timeline],list(range(2521,2528)))
        self.assertEqual([r['native_worlds_match'] for r in timeline],[True]+[False]*6)
        self.assertEqual(timeline[1]['first_city_and_actor_count'],[39,178])
        self.assertEqual(timeline[1]['second_city_and_actor_count'],[39,180])
        replay=self.record['sensor_native_follow_through']
        first=self.first['sensor_native_follow_through']
        self.assertEqual([r['year'] for r in replay],list(range(2521,2528))+[2528,2528])
        for a,b in zip(replay,first,strict=True):
            actor,=a['actor_at_site']
            self.assertEqual([actor[k] for k in ('tile','owner','prototype','home','order','spent')],
                             [b['third_rover'][k] for k in ('tile','owner','prototype','home','order','spent')])
            self.assertEqual((a['target_tile']['items'],a['target_tile']['sensor']),(1052674,False))
        for world,rover in zip(self.record['settled_turns'],self.record['rover_formers_native_samples'],strict=True):
            self.assertEqual([r['slot'] for r in world['all_factions']],list(range(1,8)))
            self.assertEqual(len(cities(world)),39)
            self.assertEqual(sorted((r['tile'],r['order'],r['home']) for r in rover['gaian_rover_formers']),
                             [([66,56],13,0),([67,59],4,0),([68,58],7,0)])

    def test_same_popup_stop_in_distinct_world_with_no_save(self):
        self.assertEqual((self.record['settled_ordinary_turns'],self.record['turn_limit']), (426,440))
        self.assertEqual(self.record['outcome'],'unresolved-original-interruption')
        self.assertEqual(self.record['original_save_receipts'],[])
        self.assertEqual(len(self.record['source_save_receipts']),42)
        pending=self.record['observed_pending_morgan_stop']
        old=self.first['pending_morgan_urgent_message']
        self.assertEqual(pending['pending_advance_year'],old['pending_advance_year'])
        self.assertEqual(pending['painted_mission_year'],old['painted_mission_year'])
        self.assertNotEqual(pending['native_world_sha256'],old['native_world_sha256'])
        self.assertTrue(pending['same_panel_and_world_after_one_original_ok'])
        self.assertTrue(pending['no_dialogue_after_prompt_observed'])
        first,last=[self.points[pending[k]] for k in ('first_checkpoint','same_popup_after_original_ok')]
        self.assertEqual(first['observed_elements'],last['observed_elements'])
        self.assertEqual(self.actions[first['checkpoint']]['bounds'],[182,459,840,479])
        self.assertEqual(sum(r[1] for r in pending['native_faction_city_and_actor_counts'])+pending['native_neutral_actor_count'],177)

    def test_both_epochs_index_sensor_terrain_and_actual_input_controls(self):
        self.assertNotEqual(self.record['epoch'], self.first['epoch'])
        cases = (self.case, 'classic-rival-colony-cadence-stop-turn-426')
        indexed = [r for r in campaign_locations(ROOT, ('point', 'rectangle')) if r['case'] in cases]
        for case in cases:
            with self.subTest(case=case):
                rows = [r for r in indexed if r['case'] == case]
                viewport = [r for r in rows if r['space'] == VIEWPORT_SPACE]
                rectangles = {r['pointer']: r for r in viewport if r['kind'] == 'rectangle'}
                points = [r for r in viewport if r['kind'] == 'point']
                order, = (r for r in points if r['label'] == 'CONSTRUCT SENSOR ARRAY (4 TURNS)')
                self.assertEqual(order['point'], [315, 131])
                self.assertEqual(rectangles[order['control_pointer']]['bounds'], [140, 121, 491, 141])
                toggle = [r for r in points if r['label'] in ('MENU', 'CLOSE MENU') and '-third-rover-' in r['checkpoint']]
                self.assertEqual([r['point'] for r in toggle], [[60, 539]] * 2)
                self.assertEqual([rectangles[r['control_pointer']]['bounds'] for r in toggle], [[11, 531, 117, 545]] * 2)
                terrain = [r for r in rows if r['label'] == 'Original Sensor Array target']
                self.assertEqual(len(terrain), 20)
                self.assertTrue(all(r['point'] == [66, 56] and not r['terrain_state']['sensor'] for r in terrain))
                final = [r for r in rows if r['pointer'].startswith('/sensor_native_follow_through/')
                         and r.get('order_code') == 13]
                self.assertEqual(len(final), 9)
                self.assertEqual([r['movement_spent'] for r in final], [6] + [0] * 8)
                self.assertTrue(all(r['point'] == [66, 56] and r['native_design_id'] == 68 for r in final))
                pending, = (r for r in points if r['checkpoint'] == 'my2528-advance')
                self.assertEqual(pending['point'], [511, 469])
                self.assertEqual(rectangles[pending['control_pointer']]['bounds'], [182, 459, 840, 479])
