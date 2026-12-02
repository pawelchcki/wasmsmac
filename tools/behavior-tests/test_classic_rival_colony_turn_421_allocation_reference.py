"""Verify the genuine late Classic allocation preview, Cancel and committed city outputs."""

import unittest

from compare import read_json
from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import ROOT, RECORDS


class ClassicRivalColonyAllocationReplayTests(unittest.TestCase):
    case = 'classic-rival-colony-cadence-gaian-allocation-turn-421'

    @classmethod
    def setUpClass(cls):
        cls.record = read_json(RECORDS / f'{cls.case}.json')
        cls.points = {r['checkpoint']: r for r in cls.record['human_measured_geometry']}
        cls.actions = {r['from']: r for r in cls.record['actual_inputs']}

    def geometry(self, stage):
        return self.points[stage]['observed_elements']

    def test_original_entry_sliders_preview_and_cancel(self):
        self.assertEqual(self.actions['energy-hq']['bounds'], [140, 380, 423, 400])
        self.assertEqual(self.actions['energy-social-open']['bounds'], [327, 725, 624, 745])
        before, once, twice, reopened = [self.geometry('energy-' + name) for name in (
            'allocation-start', 'labs-up-once', 'labs-up-twice', 'allocation-reopened')]
        self.assertEqual(before, reopened)
        for stage, expected in zip((before, once, twice), [(50, 0, 50), (40, 0, 60), (30, 0, 70)], strict=True):
            rows = stage['allocations']
            self.assertEqual(tuple(rows[name]['percent'] for name in ('economy', 'psych', 'labs')), expected)
            self.assertTrue(all(not row['locked'] for row in rows.values()))
            self.assertTrue(all(set(('decrease', 'increase', 'lock', 'bar_track', 'bar_fill')) <= row.keys()
                                for row in rows.values()))
            self.assertEqual([row['label'] for row in stage['unchanged_selected_policies']],
                             ['FRONTIER', 'SIMPLE', 'SURVIVAL', 'NONE'])
        self.assertIsNone(before['info']['penalty'])
        self.assertEqual(once['info']['penalty']['label'], '-4% LABS, -8% ECON')
        self.assertEqual(twice['info']['penalty']['label'], '-8% LABS, -16% ECON')
        self.assertEqual([stage['preview_numbers'] for stage in (before, once, twice)], [
            {'net_income': 0, 'breakthrough_estimate_turns': 52},
            {'net_income': 0, 'breakthrough_estimate_turns': 52},
            {'net_income': -1, 'breakthrough_estimate_turns': 35},
        ])
        self.assertEqual(self.actions['energy-allocation-start']['bounds'], [738, 709, 758, 729])
        self.assertEqual(self.actions['energy-labs-up-twice']['bounds'], [595, 515, 757, 535])
        self.assertEqual(self.actions['energy-labs-up-twice-repeat']['bounds'], [265, 515, 427, 535])

    def test_native_base_words_and_distinct_painted_city_output(self):
        record = self.record
        parent = read_json(RECORDS / 'classic-rival-colony-cadence-continue-turn-420.json')
        source = parent['original_save_receipts'][0]
        self.assertEqual(record['source_save_receipts'], parent['source_save_receipts'] + [source])
        self.assertEqual(record['source_load_handoff']['source_save_sha256'], source['sha256'])
        self.assertEqual(self.points['my2521-reloaded-map']['native_world_sha256'], source['before_native_sha256'])

        guard = record['economy_edit_guard']
        self.assertFalse(guard['native_faction_budget_and_treasury_fields_observed'])
        self.assertEqual(guard['native_output_word_offsets'], [252, 256, 260])
        self.assertEqual(guard['uninterpreted_word_at_offset'], 264)
        self.assertEqual(guard['other_base_records_unchanged'], 38)
        points = [row for stage, row in self.points.items() if stage.startswith('energy-')]
        self.assertEqual(len(points), 18)
        self.assertEqual({row['native_world_sha256'] for row in points}, {source['before_native_sha256']})
        self.assertEqual(len({row['native_camera_receipt_sha256'] for row in points}), 1)
        self.assertEqual(len({row['city_allocation_receipt_sha256'] for row in points}), 1)
        before, after_cancel, after_ok = (self.points[name] for name in
                                        ('energy-map', 'energy-canceled-city', 'energy-committed-city'))
        self.assertEqual(before['full_base_record_receipt_sha256'], after_cancel['full_base_record_receipt_sha256'])
        self.assertEqual(after_cancel['native_capital_energy_words'], {'252': 2, '256': 0, '260': 2, '264': 2})
        self.assertEqual(after_ok['native_capital_energy_words'], {'252': 1, '256': 0, '260': 3, '264': 1})

        for stage, expected, credits in [
            ('energy-canceled-city', {'ECONOMY': (50, 2), 'PSYCH': (0, 0), 'LABS': (50, 2)}, 40),
            ('energy-committed-city', {'ECONOMY': (30, 1), 'PSYCH': (0, 0), 'LABS': (70, 3)}, 40),
            ('final-city-reopened', {'ECONOMY': (30, 1), 'PSYCH': (0, 0), 'LABS': (70, 3)}, 39),
        ]:
            city = self.geometry(stage)
            output = {row['name']: (row['percent'], row['output']) for row in city['local_allocation']['rows']}
            self.assertEqual(output, expected)
            self.assertEqual(city['treasury']['label'], f'ENERGY: {credits}')

    def test_settled_turn_and_original_location_index(self):
        record = self.record
        self.assertEqual((len(record['human_measured_geometry']), len(record['actual_inputs'])), (29, 25))
        self.assertEqual((record['settled_ordinary_turns'], record['turn_limit'], record['outcome']),
                         (421, 421, 'turn-limit'))
        self.assertEqual(record['original_save_receipts'], [])
        self.assertEqual([row['year'] for row in record['settled_turns']], [2521, 2522])
        for row in record['settled_turns']:
            self.assertEqual([f['slot'] for f in row['all_factions']], list(range(1, 8)))
        samples = record['allocation_through_turn_samples']
        self.assertEqual([r['painted_treasury']['label'] for r in samples], ['ENERGY: 40', 'ENERGY: 39'])
        for r in samples:
            city = r['capital']
            self.assertEqual((city['native_tile'], city['project'], city['waiting'], city['minerals']),
                             ([67, 57], 68, [], 0))
            self.assertEqual(r['native_capital_energy_words'], {'252': 1, '256': 0, '260': 3, '264': 1})
        self.assertEqual(self.geometry('my2522-advance')['painted_net_income']['label'], 'NET INCOME: -1/TURN')

        index = [row for row in campaign_locations(ROOT, ('rectangle',)) if row['case'] == self.case]
        for stage, bounds in [('energy-social-open', [324, 239, 436, 570]),
                              ('energy-allocation-start', [738, 709, 758, 729]),
                              ('energy-labs-up-twice', [595, 515, 757, 535]),
                              ('energy-labs-up-twice-repeat', [265, 515, 427, 535])]:
            self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row['checkpoint'] == stage and
                                row['bounds'] == bounds for row in index), (stage, bounds))

    def test_original_clicks_and_energy_samples_link_to_the_capital(self):
        rows = [r for r in campaign_locations(ROOT, ('point', 'rectangle')) if r['case'] == self.case]
        locations = {(r['checkpoint'], r['pointer']): r for r in rows}
        clicks = [r for r in rows if 'control_pointer' in r]
        self.assertEqual(len(clicks), 25)
        city_clicks = [r for r in clicks if 'target_tile_pointer' in r]
        self.assertEqual(len(city_clicks), 3)
        for click in clicks:
            stage = click['checkpoint']
            left, top, right, bottom = locations[stage, click['control_pointer']]['bounds']
            x, y = click['point']
            self.assertTrue(left <= x < right and top <= y < bottom)
        for click in city_clicks:
            stage = click['checkpoint']
            canvas = locations[stage, click['target_canvas_pointer']]
            tile = locations[stage, click['target_tile_pointer']]
            self.assertEqual((click['point'], canvas['point'], tile['point']), ([528, 312], [528, 312], [67, 57]))
        samples = {r['checkpoint']: r for r in rows if 'native_energy_words' in r}
        self.assertEqual(len(samples), 21)
        for stage, sample in samples.items():
            recorded = self.points[stage]
            receipt = (recorded.get('full_base_record_receipt_sha256')
                       or recorded['native_capital_energy_words_receipt_sha256'])
            self.assertEqual((sample['space'], sample['point'], sample['source_receipt_sha256']),
                             (MAP_TILE, [67, 57], receipt))
            self.assertEqual(sample['native_energy_words'], recorded['native_capital_energy_words'])
