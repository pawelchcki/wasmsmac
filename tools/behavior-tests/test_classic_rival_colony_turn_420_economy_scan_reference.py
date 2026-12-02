"""Verify the original selected Economy Scan and its automatic Who's Who rotation."""

import unittest

from compare import read_json
from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import ROOT, RECORDS


class ClassicRivalColonyEconomyScanTests(unittest.TestCase):
    case = 'classic-rival-colony-cadence-economy-scan-turn-420'

    @classmethod
    def setUpClass(cls):
        cls.record = read_json(RECORDS / f'{cls.case}.json')
        cls.scope = cls.record['economy_scan_scope']
        cls.points = {row['checkpoint']: row for row in cls.record['human_measured_geometry']}
        cls.actions = {row['from']: row for row in cls.record['actual_inputs']}

    def geometry(self, stage):
        return self.points[f'economy-scan-{stage}']['observed_elements']

    def test_exact_load_and_same_year_return(self):
        source = read_json(RECORDS / 'classic-rival-colony-cadence-continue-turn-420.json')
        save, = source['original_save_receipts']
        self.assertEqual(self.record['source_save_receipts'], source['source_save_receipts'] + [save])
        self.assertEqual(len(self.record['source_save_receipts']), 42)
        self.assertEqual(self.record['source_load_handoff']['source_save_sha256'], save['sha256'])
        self.assertTrue(self.record['source_load_handoff']['different_source_destination_inode'])
        self.assertEqual(self.scope['native_world_sha256'], save['before_native_sha256'])
        self.assertTrue(self.scope['native_world_preserved'])
        self.assertTrue(self.scope['native_camera_preserved'])
        self.assertEqual(self.scope['native_camera']['target_tile_xy'], [67, 57])
        self.assertEqual(self.scope['full_base_record_count_preserved'], 39)
        self.assertEqual(self.scope['sampled_city_allocations_preserved'], 39)
        self.assertEqual(self.scope['ordinary_advances'], 0)
        self.assertEqual(self.record['original_save_receipts'], [])
        samples = [row for stage, row in self.points.items() if stage.startswith('economy-scan-')]
        self.assertEqual({row['native_world_sha256'] for row in samples}, {save['before_native_sha256']})
        for field in ('native_camera_receipt_sha256', 'city_allocation_receipt_sha256', 'full_base_record_receipt_sha256'):
            self.assertEqual(len({row[field] for row in samples}), 1, field)
        for stage in ('my2521-reloaded-map', 'my2521-after-economy-scan'):
            self.assertEqual(self.points[stage]['native_world_sha256'], save['before_native_sha256'])

    def test_selection_repeats_and_main_scan_returns(self):
        context = self.geometry('economy-context')
        self.assertFalse(any(row['selected'] for row in context['venue']['rows']))
        focused = self.geometry('economy-focused')
        self.assertEqual(focused, self.geometry('economy-repeat-focused'))
        selected, = [row for row in focused['venue']['rows'] if row['selected']]
        self.assertEqual((selected['label'], selected['focus_bounds']), ('ECONOMY SCAN', [493, 534, 682, 554]))
        for stage in ('economy-scan-economy-focused', 'economy-scan-economy-repeat-focused'):
            self.assertEqual(self.actions[stage]['input_kind'], 'click')
            self.assertEqual(self.actions[stage]['input_viewport_point'], [575, 544])
        self.assertEqual(self.scope['original_economy_scan_selections'], 2)
        self.assertEqual(self.geometry('economy'), self.geometry('economy-repeat'))
        self.assertEqual(self.actions['economy-scan-returned-map-focused']['bounds'], [492, 514, 683, 534])
        self.assertEqual([row['label'] for row in self.geometry('returned-map')['lines']],
                         ['MISSION YEAR: 2521', 'ECON: 50% (+0/TURN)', 'PSYCH: 0%', 'LABS: 50% (52 TURNS)'])

    def test_left_pane_glyphs_and_native_location_links(self):
        actual = self.geometry('economy')
        expected = ['COMMERCE RATE: 1', 'COMMERCE INCOME: 0/TURN', 'GROSS INCOME: 2/TURN',
                    'TOTAL COSTS: -2/TURN', 'NET INCOME: 0/TURN']
        self.assertEqual([row['label'] for row in actual['rows']], expected)
        prior = read_json(RECORDS / 'classic-rival-colony-cadence-diplomatic-scan-turn-420.json')
        right = next(row for row in prior['human_measured_geometry'] if row['checkpoint']=='diplomatic-first-gaian-detail')
        for row, source in zip(actual['rows'], right['observed_elements']['concurrent_right_pane']['rows'], strict=True):
            self.assertEqual(row['glyph_pixels_sha256'], source['glyph_pixels_sha256'])
            left, top, right_edge, bottom = row['bounds']
            self.assertEqual(source['bounds'], [left+229, top, right_edge+229, bottom])
        native = actual['native_capital_at_this_checkpoint']
        world, = self.record['settled_turns']
        gaia, = world['all_factions'][0]['cities']
        self.assertEqual(native, self.scope['reported_native_capital'])
        self.assertEqual((native['native_owner_slot'], native['native_base_slot'], native['tile_xy']),
                         (gaia['owner'], gaia['runtime_id'], gaia['tile']))
        self.assertEqual(native['native_local_economy_psych_labs_outputs'], [2, 0, 2])
        self.assertFalse(self.scope['painted_economy_scan_aggregate_is_direct_native_read'])
        self.assertTrue(self.scope['automatic_who_page_before_next_input'])
        self.assertNotIn('economy-scan-economy', self.actions)
        who = self.geometry('rotated-who')
        self.assertEqual(who['view'], 'faction-who-is-who')
        self.assertEqual([row['native_faction_slot'] for row in who['rows']], [4, 6, 6, 4, 6, 6])
        for roster in who['observed_rival_rosters']:
            slot = roster['native_owner_slot']
            cities = world['all_factions'][slot-1]['cities']
            self.assertEqual([(row['slot'], row['name'], row['tile_xy']) for row in roster['native_city_sites']],
                             [(row['runtime_id'], row['name'], row['tile']) for row in cities])

    def test_original_location_index(self):
        self.assertEqual((len(self.points), len(self.actions)), (16, 12))
        locations = [row for row in campaign_locations(ROOT, ('rectangle',)) if row['case'] == self.case]
        for stage, bounds in [('economy-focused', [493, 534, 682, 554]), ('economy', [275, 618, 385, 627]),
                              ('rotated-who', [308, 590, 376, 601]), ('returned-map-focused', [493, 514, 682, 534])]:
            self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row['checkpoint'] == f'economy-scan-{stage}' and
                                row['bounds'] == bounds for row in locations), (stage, bounds))

    def test_all_inputs_and_native_city_locations_use_measured_receipts(self):
        rows = [row for row in campaign_locations(ROOT, ('point', 'rectangle')) if row['case'] == self.case]
        locations = {(row['checkpoint'], row['pointer']): row for row in rows}
        clicks = [row for row in rows if 'control_pointer' in row]
        self.assertEqual(len(clicks), 12)
        for click in clicks:
            action = self.actions[click['checkpoint']]
            self.assertEqual(click['point'], action['input_viewport_point'])
            left, top, right, bottom = locations[click['checkpoint'], click['control_pointer']]['bounds']
            x, y = click['point']
            self.assertTrue(left <= x < right and top <= y < bottom)
        capitals = [row for row in rows if row['pointer'].endswith('/native_capital_at_this_checkpoint/tile_xy')]
        self.assertEqual(len(capitals), 2)
        self.assertTrue(all(row['point'] == [67, 57] and row['actor'] == {
            'kind': 'base', 'owner_slot': 1, 'native_slot': 0} for row in capitals))
        rivals = [row for row in rows if '/observed_rival_rosters/' in row['pointer']]
        self.assertEqual(len(rivals), 33)
        world, = self.record['settled_turns']
        expected = {(city['owner'], city['runtime_id'], city['name'], tuple(city['tile']))
                    for owner in world['all_factions'] if owner['slot'] in (4, 6) for city in owner['cities']}
        self.assertEqual({(row['actor']['owner_slot'], row['actor']['native_slot'], row['label'], tuple(row['point']))
                          for row in rivals}, expected)
        for row in (*capitals, *rivals):
            self.assertEqual(row['source_receipt_sha256'], self.points[row['checkpoint']]['native_world_sha256'])
            self.assertEqual(row['viewport_sha256'], self.points[row['checkpoint']]['frame_sha256'])
