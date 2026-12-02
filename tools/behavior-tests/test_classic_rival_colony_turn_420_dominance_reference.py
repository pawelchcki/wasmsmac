"""Verify the genuine Classic Faction Dominance plots and named rival standing rows."""

import unittest

from compare import read_json
from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import ROOT, RECORDS


class ClassicRivalColonyDominanceReplayTests(unittest.TestCase):
    case = 'classic-rival-colony-cadence-faction-dominance-turn-420'

    @classmethod
    def setUpClass(cls):
        cls.record = read_json(RECORDS / f'{cls.case}.json')
        cls.points = {r['checkpoint']: r for r in cls.record['human_measured_geometry']}
        cls.actions = {r['from']: r for r in cls.record['actual_inputs']}

    def geometry(self, stage):
        return self.points[stage]['observed_elements']

    def test_exact_load_and_return_without_advancing(self):
        record = self.record
        parent = read_json(RECORDS / 'classic-rival-colony-cadence-continue-turn-420.json')
        source = parent['original_save_receipts'][0]
        self.assertEqual(record['source_save_receipts'], parent['source_save_receipts'] + [source])
        self.assertEqual(record['source_load_handoff']['source_save_sha256'], source['sha256'])
        self.assertEqual(self.points['my2521-reloaded-map']['native_world_sha256'], source['before_native_sha256'])

        scope = record['dominance_report_scope']
        self.assertTrue(scope['native_world_preserved'])
        self.assertTrue(scope['sampled_city_allocations_preserved'])
        self.assertTrue(scope['camera_preserved'])
        self.assertEqual(scope['camera']['target_tile_xy'], [67, 57])
        self.assertEqual(scope['calendar_advances'], 0)
        self.assertFalse(scope['rival_base_operations_routine_exercised'])
        self.assertEqual((record['settled_ordinary_turns'], record['turn_limit']), (420, 420))
        self.assertEqual(record['original_save_receipts'], [])
        checked = [r for stage, r in self.points.items() if stage.startswith('dominance-')]
        self.assertEqual(len(checked), 16)
        self.assertEqual({r['native_world_sha256'] for r in checked}, {source['before_native_sha256']})
        self.assertEqual(self.points['my2521-after-dominance']['native_world_sha256'], source['before_native_sha256'])
        report = self.geometry('dominance-returned-map')
        self.assertEqual(report['view'], 'classic-main-information-scan')
        self.assertEqual([row['label'] for row in report['lines']],
                         ['MISSION YEAR: 2521', 'ECON: 50% (+0/TURN)', 'PSYCH: 0%', 'LABS: 50% (52 TURNS)'])

    def test_original_selector_hover_and_chart_is_exact_on_reopen(self):
        menu = self.geometry('dominance-chart-context')['venue']
        self.assertEqual(menu['bounds'], [492, 514, 683, 674])
        self.assertEqual([row.get('label') for row in menu['rows']],
                         ['MAIN SCAN', 'ECONOMY SCAN', 'DIPLOMATIC SCAN', 'FACTION DOMINANCE GRAPH',
                          'FACTION DOMINANCE CHART', "WHO'S WHO", None, 'HELP'])
        self.assertTrue(all(not row['selected'] for row in menu['rows']))
        focus = self.geometry('dominance-chart-focused')
        self.assertEqual(focus, self.geometry('dominance-chart-repeated-focused'))
        selected, = [row for row in focus['venue']['rows'] if row['selected']]
        self.assertEqual((selected['label'], selected['focus_bounds']),
                         ('FACTION DOMINANCE CHART', [493, 594, 682, 614]))
        self.assertEqual(self.actions['dominance-chart-context']['input_kind'], 'move')
        self.assertEqual(self.actions['dominance-chart-focused']['input_kind'], 'click')
        self.assertEqual(self.actions['dominance-chart-repeated-focused']['bounds'], [492, 594, 683, 614])

        chart = self.geometry('dominance-chart')
        self.assertEqual(chart, self.geometry('dominance-chart-repeated'))
        self.assertTrue(self.record['dominance_report_scope']['chart_plot_repeats_exact_pixels'])
        self.assertEqual(chart['painted_pane_frames'][0]['bounds'], [269, 584, 495, 676])
        self.assertEqual([row['position_within_chart'] for row in chart['slots']], list(range(1, 8)))
        bars = [row for row in chart['slots'] if 'bar' in row]
        self.assertEqual([row['native_faction_slot'] for row in bars], [1, 3, 4, 6])
        self.assertEqual(bars[2]['bar']['bounds'], [367, 622, 396, 670])
        self.assertEqual(bars[3]['bar']['bounds'], [429, 604, 458, 670])
        self.assertFalse(chart['numeric_axis_labels_observed'])

    def test_graph_colors_and_rival_named_rows_have_native_sites(self):
        graph = self.geometry('dominance-graph')
        self.assertEqual(len(graph['measured_series'] + graph['additional_unassigned_series']), 7)
        self.assertEqual([row['native_faction_slot'] for row in graph['measured_series']], [1, 3, 4, 6])
        self.assertEqual([row['rgb'] for row in graph['additional_unassigned_series']],
                         [[0, 0, 255], [72, 88, 88], [164, 176, 232]])
        self.assertFalse(graph['numeric_axis_labels_observed'])

        actual = self.geometry('dominance-who')['rows']
        self.assertEqual([(r['label'], r['leader']['label'], r['native_faction_slot']) for r in actual],
                         [('TECH', 'CEO MORGAN', 4), ('MIL', 'SISTER MIRIAM', 6),
                          ('POP', 'SISTER MIRIAM', 6), ('WEALTH', 'CEO MORGAN', 4),
                          ('TERRITORY', 'SISTER MIRIAM', 6), ('OVERALL', 'SISTER MIRIAM', 6)])
        settled, = self.record['settled_turns']
        factions = {row['slot']: row for row in settled['all_factions']}
        self.assertEqual(list(factions), list(range(1, 8)))
        scope = self.record['dominance_report_scope']
        self.assertEqual(scope['native_slot_order'],
                         ['GAIANS', 'HIVE', 'UNIV', 'MORGAN', 'SPARTANS', 'BELIEVE', 'PEACE'])
        self.assertEqual([(row['native_owner_slot'], row['native_base_count'], row['native_actor_count'])
                          for row in scope['rival_rosters']], [(4, 6, 34), (6, 27, 117)])
        for rival in scope['rival_rosters']:
            faction = factions[rival['native_owner_slot']]
            self.assertEqual(len(faction['units']), rival['native_actor_count'])
            self.assertEqual([(r['slot'], r['name'], r['tile_xy']) for r in rival['native_city_sites']],
                             [(r['runtime_id'], r['name'], r['tile']) for r in faction['cities']])

    def test_original_location_index(self):
        self.assertEqual((len(self.record['human_measured_geometry']), len(self.record['actual_inputs'])), (21, 18))
        records = [row for row in campaign_locations(ROOT, ('rectangle',)) if row['case'] == self.case]
        for stage, bounds in [('dominance-chart-focused', [493, 594, 682, 614]),
                              ('dominance-chart', [272, 603, 491, 673]),
                              ('dominance-chart-repeated', [272, 603, 491, 673]),
                              ('dominance-graph', [272, 602, 492, 675]),
                              ('dominance-chart', [367, 622, 396, 670]),
                              ('dominance-graph', [283, 626, 483, 669]),
                              ('dominance-who', [308, 590, 376, 601])]:
            self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row['checkpoint'] == stage and
                                row['bounds'] == bounds for row in records), (stage, bounds))

    def test_original_input_and_faction_links_resolve(self):
        rows = [r for r in campaign_locations(ROOT, ('point', 'rectangle')) if r['case'] == self.case]
        locations = {(r['checkpoint'], r['pointer']): r for r in rows}
        clicks = [r for r in rows if 'control_pointer' in r]
        self.assertEqual(len(clicks), 18)
        self.assertEqual(sum(r.get('input_kind') == 'move' for r in clicks), 5)
        for click in clicks:
            left, top, right, bottom = locations[click['checkpoint'], click['control_pointer']]['bounds']
            x, y = click['point']
            self.assertTrue(left <= x < right and top <= y < bottom)
        reports = [r for r in rows if 'related_native_faction' in r]
        for stage, expected in (('dominance-chart', {1, 3, 4, 6}), ('dominance-graph', {1, 3, 4, 6}),
                                ('dominance-who', {4, 6})):
            self.assertEqual({r['observed_faction_slot'] for r in reports if r['checkpoint'] == stage}, expected)
        settled, = self.record['settled_turns']
        receipt = settled['provenance']['native_world_sha256']
        for row in reports:
            link = row['related_native_faction']
            self.assertEqual(link['source_receipt_sha256'], receipt)
            self.assertEqual(link['pointer'], f"/settled_turns/0/all_factions/{row['observed_faction_slot'] - 1}")
