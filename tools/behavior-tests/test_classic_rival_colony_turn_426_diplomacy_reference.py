"""Verify the distinct original Classic T420 communications replay and T426 stop."""

from hashlib import sha256
import unittest

from compare import read_json
from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import ROOT, RECORDS


class ClassicRivalColonyCommunicationsReplayTests(unittest.TestCase):
    case = 'classic-rival-colony-cadence-proactive-diplomacy-stop-turn-426'

    @classmethod
    def setUpClass(cls):
        cls.record = read_json(RECORDS / f'{cls.case}.json')
        cls.points = {row['checkpoint']: row for row in cls.record['human_measured_geometry']}
        cls.actions = {row['from']: row for row in cls.record['actual_inputs']}

    def geometry(self, name):
        return self.points[name]['observed_elements']

    def test_original_cold_load_and_commlink_navigation(self):
        record = self.record
        parent = read_json(RECORDS / 'classic-rival-colony-cadence-continue-turn-420.json')
        source = parent['original_save_receipts'][0]
        self.assertEqual(record['source_save_receipts'], parent['source_save_receipts'] + [source])
        self.assertEqual(record['source_load_handoff']['source_save_sha256'], source['sha256'])
        self.assertEqual(self.points['my2521-reloaded-map']['native_world_sha256'], source['before_native_sha256'])

        cases = [stage for stage in self.points if stage.startswith('pre420-')]
        self.assertEqual(len(cases), 9)
        self.assertEqual({self.points[stage]['native_world_sha256'] for stage in cases},
                         {source['before_native_sha256']})
        self.assertEqual(len({self.points[stage]['native_camera_receipt_sha256'] for stage in cases}), 1)
        direct = self.geometry('pre420-commlink-open')['contact_panel']
        hq = self.geometry('pre420-communications')['contact_panel']
        self.assertEqual(direct, hq)
        self.assertEqual(direct['bounds'], [886, 357, 1024, 513])
        self.assertEqual([row['label'] for row in direct['visible_contacts']], ['1. MIRIAM TRUCE'])
        self.assertEqual(direct['visible_contacts'][0]['native_faction_slot'], 6)
        self.assertEqual(direct['council']['bounds'], [896, 474, 1017, 492])
        self.assertNotIn('contact_panel', self.geometry('pre420-returned-map'))
        self.assertEqual(self.actions['pre420-hq']['bounds'], [140, 720, 423, 740])
        network = self.geometry('pre420-network')['child_menu']
        self.assertEqual(network['bounds'], [140, 398, 396, 598])
        self.assertEqual([r['label'] for r in network['rows'] if 'label' in r],
                         ['CHAT', 'VOICE TRANSMISSION', 'PAUSE', 'CUSTOMIZE YOUR FACTION',
                          'ALTER TIME CONTROLS', 'ZOOM TO BASE MESSAGES', 'USE TIME BONUS', 'END TURN'])
        audit = record['pre_turn_communications_audit']
        self.assertEqual((audit['native_morgan_faction_slot'], audit['native_morgan_city_count'],
                          audit['native_morgan_actor_count']), (4, 6, 34))
        self.assertFalse(audit['morgan_row_in_measured_contact_list'])
        self.assertFalse(audit['morgan_session_opened'])
        self.assertFalse(audit['native_relationship_flags_observed'])

    def test_miriam_focus_and_confirmation_are_separate(self):
        default = 'my2522-incoming-default-yes'
        focused = 'my2522-advance'
        during = self.geometry(default)
        after = self.geometry(focused)
        self.assertIn('MIRIAM OF THE BELIEVERS ON CHANNEL 9', during['prompt']['label'])
        self.assertEqual(during['prompt'], after['prompt'])
        self.assertEqual([row['selected'] for row in during['choices']], [True, False, False])
        self.assertEqual([row['selected'] for row in after['choices']], [False, True, False])
        self.assertEqual(self.points[default]['native_world_sha256'], self.points[focused]['native_world_sha256'])
        self.assertEqual(self.actions[default]['bounds'], [183, 436, 838, 456])
        actual = self.actions[focused]
        self.assertEqual((actual['label'], actual['bounds']), ('OK', [183, 488, 838, 508]))
        target = self.points[actual['to']]
        self.assertEqual((target['year'], target['observed_elements']['view']), (2522, 'map'))
        self.assertNotEqual(target['native_world_sha256'], self.points[focused]['native_world_sha256'])

    def test_calendar_and_three_distinct_pending_worlds(self):
        record = self.record
        self.assertEqual(len(record['human_measured_geometry']), 38)
        self.assertEqual(len(record['actual_inputs']), 35)
        self.assertEqual([row['year'] for row in record['settled_turns']], list(range(2521, 2528)))
        for row in record['settled_turns']:
            self.assertEqual([faction['slot'] for faction in row['all_factions']], list(range(1, 8)))
        self.assertEqual(record['settled_ordinary_turns'], 426)
        self.assertEqual(record['turn_limit'], 440)
        self.assertEqual(record['outcome'], 'unresolved-original-interruption')
        self.assertEqual(record['original_save_receipts'], [])
        self.assertEqual(len(record['source_save_receipts']), 42)
        pending = record['observed_pending_morgan_stop']
        self.assertEqual(pending['pending_advance_year'], 2528)
        self.assertEqual(pending['painted_mission_year']['label'], 'MISSION YEAR 2527')
        self.assertEqual(pending['native_faction_city_and_actor_counts'],
                         [[1, 9], [0, 0], [5, 19], [6, 37], [0, 0], [27, 116], [0, 0]])
        self.assertEqual(pending['native_neutral_actor_count'], 1)
        a, b = [self.points[pending[name]] for name in ('first_checkpoint', 'same_popup_after_original_ok')]
        self.assertEqual(a['observed_elements'], b['observed_elements'])
        self.assertEqual(a['native_world_sha256'], b['native_world_sha256'])
        self.assertEqual(self.actions[a['checkpoint']]['input_viewport_point'], [511, 469])
        self.assertNotIn(b['checkpoint'], self.actions)
        old_cases = ['classic-rival-colony-cadence-stop-turn-426', 'classic-rival-colony-cadence-sensor-replay-stop-turn-426']
        worlds = {pending['native_world_sha256']}
        for historic, case in zip(record['same_save_sensor_comparisons'], old_cases, strict=True):
            self.assertTrue(historic['same_original_prompt_and_control'])
            self.assertEqual(historic['normalized_observation_sha256'],
                             sha256((RECORDS / f'{case}.json').read_bytes()).hexdigest())
            self.assertTrue(all(not row['full_native_world_matches'] for row in historic['strict_years']))
            worlds.add(historic['pending_native_sha256'])
        self.assertEqual(len(worlds), 3)

    def test_original_location_index(self):
        records = [row for row in campaign_locations(ROOT, ('rectangle',)) if row['case'] == self.case]
        for stage, box in [('pre420-commlink-open', [886, 357, 1024, 513]),
                           ('pre420-hq', [140, 720, 423, 740]),
                           ('my2522-incoming-default-yes', [183, 436, 838, 456]),
                           ('my2528-advance', [182, 459, 840, 479])]:
            self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row['checkpoint'] == stage and
                                row['bounds'] == box for row in records), (stage, box))
