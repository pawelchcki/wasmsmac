"""Verify the original Classic late Governor activation and native queue change."""

from hashlib import sha256
import unittest

from compare import read_json
from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import ROOT, RECORDS


class ClassicRivalColonyGovernorReplayTests(unittest.TestCase):
    case = 'classic-rival-colony-cadence-capital-governor-stop-turn-426'

    @classmethod
    def setUpClass(cls):
        cls.record = read_json(RECORDS / f'{cls.case}.json')
        cls.points = {r['checkpoint']: r for r in cls.record['human_measured_geometry']}
        cls.actions = {r['from']: r for r in cls.record['actual_inputs']}

    def geometry(self, stage):
        return self.points[stage]['observed_elements']

    def test_exact_load_and_native_base_word_change(self):
        record = self.record
        parent = read_json(RECORDS / 'classic-rival-colony-cadence-continue-turn-420.json')
        source = parent['original_save_receipts'][0]
        self.assertEqual(record['source_save_receipts'], parent['source_save_receipts'] + [source])
        self.assertEqual(record['source_load_handoff']['source_save_sha256'], source['sha256'])
        self.assertEqual(self.points['my2521-reloaded-map']['native_world_sha256'], source['before_native_sha256'])

        guard = record['governor_edit_guard']
        self.assertEqual(guard['governor_words'], [0x00dfbe01, 0x80dfbe01])
        self.assertEqual(guard['observed_xor'], 1 << 31)
        self.assertEqual((guard['base_record_bytes'], guard['governor_word_offset_bytes'],
                          guard['signed_project_offset_bytes']), (304, 56, 80))
        self.assertEqual((guard['other_native_base_records_unchanged'], guard['all_city_allocations_unchanged']),
                         (38, 39))
        self.assertTrue(guard['actors_and_terrain_preserved_during_toggle'])
        locations = [row for stage, row in self.points.items() if stage.startswith('governor-')]
        self.assertEqual(len(locations), 11)
        self.assertEqual(len({r['native_camera_receipt_sha256'] for r in locations}), 1)
        self.assertEqual(len({r['city_allocation_receipt_sha256'] for r in locations}), 1)
        self.assertEqual([r['native_world_sha256'] for r in locations],
                         [guard['native_before_sha256']] * 2 + [guard['native_after_sha256']] * 9)
        for location, project in zip(locations, [68, 68] + [-4] * 9, strict=True):
            city = location['native_capital']
            self.assertEqual((city['native_tile'], city['project'], city['minerals'], city['waiting']),
                             ([67, 57], project, 0, []))
        changed, = locations[2]['changes_to_base_record_bytes']
        self.assertEqual(changed['slot'], 0)
        self.assertEqual([r['offset_bytes'] for r in changed['bytes']], [59, 80, 81, 82, 83])

    def test_city_toggle_report_selection_and_settings(self):
        opening = 'governor-city-before'
        closing = 'governor-city-after-toggle'
        self.assertFalse(self.geometry(opening)['governor']['governor']['enabled'])
        self.assertTrue(self.geometry(closing)['governor']['governor']['enabled'])
        self.assertEqual([self.geometry(s)['project']['label'] for s in (opening, closing)],
                         ['ROVER FORMERS', 'PERIMETER DEFENSE'])
        self.assertEqual(self.actions[opening]['bounds'], [430, 73, 594, 91])
        self.assertEqual(self.geometry('governor-map')['capital_anchor']['point'], [528, 312])
        self.assertEqual(self.geometry('governor-returned-map')['capital_anchor']['project_subtitle']['label'],
                         '(GOV: PERIMETER DEFENSE)')
        for stage, selected in [('base-operations', False), ('base-focused', True), ('settings-canceled', True)]:
            row = self.geometry('governor-' + stage)['row']
            self.assertEqual((row['selected'], row['stock']['label'], row['mineral_forecast']['label']),
                             (selected, '(0/50)', 'NO MINERALS'))
        self.assertEqual(self.actions['governor-base-focused']['bounds'], [13, 712, 236, 732])
        settings = self.geometry('governor-advanced-settings')['settings']
        self.assertEqual(len(settings['options']), 19)
        self.assertEqual({i for i, row in enumerate(settings['options']) if row['checked']}, {0, *range(4, 18)})
        self.assertEqual(settings['controls']['cancel']['bounds'], [514, 606, 839, 626])
        self.assertEqual(self.actions['governor-advanced-settings']['label'], 'CANCEL')

    def test_settled_production_and_distinct_pending_comparison(self):
        record = self.record
        self.assertEqual(len(record['human_measured_geometry']), 38)
        self.assertEqual(len(record['actual_inputs']), 35)
        self.assertEqual([r['year'] for r in record['settled_turns']], list(range(2521, 2528)))
        for row in record['settled_turns']:
            self.assertEqual([f['slot'] for f in row['all_factions']], list(range(1, 8)))
        samples = record['post_toggle_capital_samples']
        self.assertEqual([r['year'] for r in samples], list(range(2521, 2528)) + [2528, 2528])
        for r in samples:
            city = r['capital']
            self.assertEqual((city['native_tile'], city['project'], city['minerals'], city['waiting'],
                              r['observed_mineral_surplus_word']), ([67, 57], -4, 0, [], 0))
        pending = record['observed_pending_morgan_stop']
        self.assertEqual(pending['pending_advance_year'], 2528)
        self.assertEqual(pending['painted_mission_year']['label'], 'MISSION YEAR 2527')
        self.assertEqual(pending['native_neutral_actor_count'], 3)
        self.assertTrue(pending['same_panel_and_world_after_one_original_ok'])
        self.assertNotIn(pending['same_popup_after_original_ok'], self.actions)
        self.assertEqual((record['settled_ordinary_turns'], record['turn_limit'], record['original_save_receipts']),
                         (426, 440, []))
        comparison = record['same_save_communications_comparison']
        self.assertTrue(comparison['exact_original_modal_crop_and_control_match'])
        self.assertNotEqual(comparison['communications_native_world_sha256'], comparison['governor_native_world_sha256'])
        other = RECORDS / 'classic-rival-colony-cadence-proactive-diplomacy-stop-turn-426.json'
        self.assertEqual(comparison['communications_normalized_observation_sha256'], sha256(other.read_bytes()).hexdigest())

    def test_original_location_index(self):
        records = [row for row in campaign_locations(ROOT, ('rectangle',)) if row['case'] == self.case]
        for stage, bounds in [('governor-city-before', [430, 73, 594, 91]),
                              ('governor-base-focused', [13, 712, 236, 732]),
                              ('governor-advanced-settings', [514, 606, 839, 626]),
                              ('my2528-advance', [182, 459, 840, 479])]:
            self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row['checkpoint'] == stage and
                                row['bounds'] == bounds for row in records), (stage, bounds))

    def test_native_city_links_for_toggle_advanced_dialog_and_follow_through(self):
        rows = [r for r in campaign_locations(ROOT, ('point', 'rectangle')) if r['case'] == self.case]
        indexed = {r['checkpoint']: r for r in rows if 'native_governor_word' in r}
        self.assertEqual(len(indexed), 11)
        phases = [indexed[key] for key in ('governor-city-before', 'governor-city-after-toggle',
                                          'governor-advanced-settings', 'governor-settings-canceled')]
        self.assertEqual([(r['point'], r['native_governor_word'], r['production_project']) for r in phases],
                         [([67, 57], 0x00dfbe01, 68)] + [([67, 57], 0x80dfbe01, -4)] * 3)
        self.assertNotEqual(phases[0]['source_receipt_sha256'], phases[1]['source_receipt_sha256'])
        after = [r for r in rows if r['pointer'].startswith('/post_toggle_capital_samples/')]
        self.assertEqual(len(after), 9)
        for r in after:
            self.assertEqual((r['point'], r['production_project'], r['production_minerals'],
                              r['waiting_production_projects']), ([67, 57], -4, 0, []))
        click, = (r for r in rows if r['kind'] == 'point' and r['space'] == VIEWPORT_SPACE
                  and r['checkpoint'] == 'governor-city-before')
        control, = (r for r in rows if r['kind'] == 'rectangle' and r['pointer'] == click['control_pointer'])
        self.assertEqual((click['point'], control['bounds']), ([511, 82], [430, 73, 594, 91]))
