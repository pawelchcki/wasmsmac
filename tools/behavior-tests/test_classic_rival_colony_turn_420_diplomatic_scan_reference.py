"""Verify the original Classic Diplomatic Scan and its automatic rotation."""

import unittest

from compare import read_json
from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import ROOT, RECORDS


class ClassicRivalColonyDiplomaticScanTests(unittest.TestCase):
    case = 'classic-rival-colony-cadence-diplomatic-scan-turn-420'

    @classmethod
    def setUpClass(cls):
        cls.record = read_json(RECORDS / f'{cls.case}.json')
        cls.scope = cls.record['diplomatic_scan_scope']
        cls.points = {row['checkpoint']: row for row in cls.record['human_measured_geometry']}
        cls.actions = {row['from']: row for row in cls.record['actual_inputs']}

    def geometry(self, stage):
        return self.points[f'diplomatic-{stage}']['observed_elements']

    def test_exact_fresh_load_and_same_year_return(self):
        prior = read_json(RECORDS / 'classic-rival-colony-cadence-continue-turn-420.json')
        source, = prior['original_save_receipts']
        self.assertEqual(self.record['source_save_receipts'], prior['source_save_receipts'] + [source])
        self.assertEqual(len(self.record['source_save_receipts']), 42)
        self.assertEqual(self.record['source_load_handoff']['source_save_sha256'], source['sha256'])
        self.assertTrue(self.record['source_load_handoff']['different_source_destination_inode'])
        self.assertTrue(self.scope['one_original_epoch'])
        self.assertTrue(self.scope['native_world_preserved'])
        self.assertTrue(self.scope['native_camera_preserved'])
        self.assertEqual(self.scope['native_camera']['target_tile_xy'], [67, 57])
        self.assertEqual(self.scope['full_base_record_count_preserved'], 39)
        self.assertEqual(self.scope['sampled_city_allocations_preserved'], 39)
        self.assertEqual(self.scope['ordinary_advances'], 0)
        self.assertEqual(self.record['original_save_receipts'], [])
        report = [row for stage, row in self.points.items() if stage.startswith('diplomatic-')]
        for row in report:
            digest = row.get('native_world_sha256', row.get('native_world_sha256_before_and_after_sample_window'))
            self.assertEqual(digest, source['before_native_sha256'])
        for stage in ('my2521-reloaded-map', 'my2521-after-diplomatic-scan'):
            self.assertEqual(self.points[stage]['native_world_sha256'], source['before_native_sha256'])

    def test_diplomatic_focus_and_original_mouse_actions(self):
        opening = self.geometry('scan-context')
        self.assertEqual(opening['venue']['bounds'], [492, 514, 683, 674])
        self.assertFalse(any(row['selected'] for row in opening['venue']['rows']))
        self.assertEqual(opening['painted_pane_frames'][1]['bounds'], [500, 584, 724, 676])
        focused = self.geometry('scan-focused')
        self.assertEqual(focused, self.geometry('scan-focused-confirmed'))
        self.assertEqual(focused, self.geometry('scan-repeat-focused'))
        selected, = [row for row in focused['venue']['rows'] if row['selected']]
        self.assertEqual((selected['label'], selected['focus_bounds']), ('DIPLOMATIC SCAN', [493, 554, 682, 574]))
        self.assertEqual(self.actions['diplomatic-scan-context']['input_kind'], 'move')
        for stage in ('diplomatic-scan-focused-confirmed', 'diplomatic-scan-repeat-focused'):
            self.assertEqual(self.actions[stage]['input_kind'], 'click')
            self.assertEqual(self.actions[stage]['input_viewport_point'], [575, 564])
        self.assertEqual(self.scope['original_diplomatic_scan_selections'], 2)
        self.assertEqual(self.actions['diplomatic-main-focused']['bounds'], [492, 514, 683, 534])
        restored = self.geometry('restored-main-scan')
        self.assertEqual([row['label'] for row in restored['lines']],
                         ['MISSION YEAR: 2521', 'ECON: 50% (+0/TURN)', 'PSYCH: 0%', 'LABS: 50% (52 TURNS)'])

    def test_gaian_native_link_recurrence_and_auto_rotation(self):
        first = self.geometry('first-gaian-detail')
        repeated = self.geometry('reselected-gaian-detail')
        self.assertEqual(first['rows'], repeated['rows'])
        self.assertEqual([row['label'] for row in first['rows']], ["GAIA'S STEPDAUGHTERS", 'LADY DEIRDRE',
                         'INTEGRITY: NOBLE', 'MIGHT: SUFFICIENT', 'PLANETARY COUNCIL VOTES: 6'])
        self.assertEqual(first['painted_planetary_council_votes'], 6)
        world, = self.record['settled_turns']
        self.assertEqual([faction['slot'] for faction in world['all_factions']], list(range(1, 8)))
        gaia, = world['all_factions'][0]['cities']
        link = first['native_faction_and_city']
        self.assertEqual(link, self.scope['displayed_native_faction_and_city'])
        self.assertEqual((link['native_base_slot'], link['native_owner_slot'], link['tile_xy']),
                         (gaia['runtime_id'], gaia['owner'], gaia['tile']))
        self.assertFalse(self.scope['native_relationship_values_observed'])
        self.assertFalse(self.scope['rival_diplomatic_scan_rows_observed'])
        expected = ['COMMERCE RATE: 1','COMMERCE INCOME: 0/TURN','GROSS INCOME: 2/TURN',
                    'TOTAL COSTS: -2/TURN','NET INCOME: 0/TURN']
        self.assertEqual([row['label'] for row in first['concurrent_right_pane']['rows']], expected)
        self.assertEqual(repeated['concurrent_right_pane']['view'], 'faction-dominance-graph')
        self.assertEqual(self.geometry('rotated-to-dominance')['view'], 'faction-dominance-chart')
        self.assertNotIn('diplomatic-reselected-gaian-detail', self.actions)
        self.assertEqual(self.points['diplomatic-first-gaian-detail']['frame_sha256'],
                         self.points['diplomatic-recurring-gaian-detail']['frame_sha256'])
        self.assertEqual(len({self.points[f'diplomatic-{stage}']['left_pane_paint_sha256'] for stage in (
            'first-gaian-detail', 'recurring-gaian-detail', 'reselected-gaian-detail')}), 1)

    def test_original_location_index(self):
        self.assertEqual((len(self.points), len(self.actions)), (21, 12))
        locations = [row for row in campaign_locations(ROOT, ('rectangle',)) if row['case'] == self.case]
        for stage, bounds in [('scan-focused', [493, 554, 682, 574]), ('first-gaian-detail', [275, 646, 417, 657]),
                              ('first-gaian-detail', [504, 604, 642, 613]), ('main-focused', [493, 514, 682, 534])]:
            self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row['checkpoint'] == f'diplomatic-{stage}' and
                                row['bounds'] == bounds for row in locations), (stage, bounds))
