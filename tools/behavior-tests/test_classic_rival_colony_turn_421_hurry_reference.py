"""Verify the genuine late Classic Hurry quote, Cancel, and partial purchase."""

import unittest

from compare import read_json
from original_locations import VIEWPORT_SPACE, campaign_locations
from test_classic_rival_colony_turn_180_reference import ROOT, RECORDS


class ClassicRivalColonyHurryReplayTests(unittest.TestCase):
    case = 'classic-rival-colony-cadence-capital-partial-hurry-turn-421'

    @classmethod
    def setUpClass(cls):
        cls.record = read_json(RECORDS / f'{cls.case}.json')
        cls.points = {r['checkpoint']: r for r in cls.record['human_measured_geometry']}
        cls.actions = {r['from']: r for r in cls.record['actual_inputs']}

    def geometry(self, stage):
        return self.points[stage]['observed_elements']

    def test_quote_default_partial_focus_and_visible_range(self):
        quote = self.geometry('hurry-quote')
        partial = self.geometry('hurry-partial-selected')
        self.assertEqual((quote['full_cost_energy'], quote['available_energy'], quote['selected']), (450, 40, 0))
        self.assertEqual(partial['selected'], 1)
        self.assertEqual(quote, self.geometry('hurry-quote-reopened'))
        self.assertEqual(quote, self.geometry('hurry-quote-for-payment'))
        options = [row for row in quote['elements'] if row['role'] == 'option']
        self.assertEqual([row['label'] for row in options], ['NEVER MIND.', 'MAKE PARTIAL PAYMENT.'])
        self.assertEqual([row['bounds'] for row in options], [[212, 387, 809, 407], [212, 409, 809, 429]])
        self.assertEqual(self.actions['hurry-quote']['bounds'], [212, 439, 809, 459])
        default = self.geometry('hurry-payment-default')
        draft = self.geometry('hurry-payment-draft')
        self.assertEqual(default['range_and_value'], {'minimum': 0, 'maximum': 40, 'value': 40})
        self.assertEqual(draft['range_and_value'], {'minimum': 0, 'maximum': 40, 'value': 20})
        self.assertTrue(any(r['id'] == 'input-selection' for r in default['elements']))
        self.assertFalse(any(r['id'] == 'input-selection' for r in draft['elements']))
        self.assertEqual(self.actions['hurry-payment-default']['typed_text'], '20')
        self.assertEqual(self.actions['hurry-payment-default']['input_kind'], 'keyboard-type')
        self.assertNotIn('input_viewport_point', self.actions['hurry-payment-default'])
        self.assertEqual(self.actions['hurry-payment-draft']['bounds'], [514, 410, 811, 430])
        self.assertEqual(self.actions['hurry-payment-draft-repeat']['bounds'], [211, 410, 508, 430])

    def test_actual_cancel_and_paid_native_minerals(self):
        record = self.record
        parent = read_json(RECORDS / 'classic-rival-colony-cadence-continue-turn-420.json')
        source = parent['original_save_receipts'][0]
        self.assertEqual(record['source_save_receipts'], parent['source_save_receipts'] + [source])
        self.assertEqual(record['source_load_handoff']['source_save_sha256'], source['sha256'])
        self.assertEqual(self.points['my2521-reloaded-map']['native_world_sha256'], source['before_native_sha256'])

        guard = record['hurry_edit_guard']
        self.assertFalse(guard['native_treasury_field_observed'])
        self.assertTrue(guard['original_offer_has_no_full_payment_row'])
        self.assertEqual(guard['uninterpreted_changed_byte_offsets'], [51, 152])
        self.assertEqual(guard['native_minerals_before_after'], [0, 2])
        self.assertEqual(guard['painted_treasury_before_after'], [40, 20])
        self.assertEqual((guard['other_base_records_unchanged'], guard['all_city_allocations_unchanged']),
                         (38, 39))
        points = [row for stage, row in self.points.items() if stage.startswith('hurry-')]
        self.assertEqual(len(points), 15)
        self.assertEqual(len({r['native_camera_receipt_sha256'] for r in points}), 1)
        self.assertEqual(len({r['city_allocation_receipt_sha256'] for r in points}), 1)
        self.assertEqual(len({r['full_base_record_receipt_sha256'] for r in points[:-2]}), 1)
        self.assertEqual([r['native_capital']['minerals'] for r in points], [0] * 13 + [2, 2])
        for r in points:
            city = r['native_capital']
            self.assertEqual((city['native_tile'], city['project'], city['waiting']), ([67, 57], 68, []))
        changed, = self.points['hurry-paid-city']['changes_to_base_record_bytes']
        self.assertEqual((changed['slot'], changed['native_tile']), (0, [67, 57]))
        self.assertEqual(changed['bytes'], [
            {'offset_bytes': 51, 'before': 3, 'after': 67},
            {'offset_bytes': 64, 'before': 0, 'after': 2},
            {'offset_bytes': 152, 'before': 0, 'after': 2},
        ])

    def test_settled_original_reopen_and_index(self):
        record = self.record
        self.assertEqual((len(record['human_measured_geometry']), len(record['actual_inputs'])), (26, 22))
        self.assertEqual((record['settled_ordinary_turns'], record['turn_limit'], record['outcome']),
                         (421, 421, 'turn-limit'))
        self.assertEqual(record['original_save_receipts'], [])
        self.assertEqual([row['year'] for row in record['settled_turns']], [2521, 2522])
        for row in record['settled_turns']:
            self.assertEqual([f['slot'] for f in row['all_factions']], list(range(1, 8)))
        self.assertEqual([r['capital']['minerals'] for r in record['hurry_through_turn_samples']], [2, 2])
        settled = self.geometry('final-city-reopened')
        self.assertEqual(settled['painted_treasury']['label'], 'ENERGY: 20')
        self.assertEqual(settled['year_glyph']['number']['label'], '2522')
        self.assertEqual(len(settled['production_grid']['cells']), 50)
        self.assertEqual([cell['index'] for cell in settled['production_grid']['cells'] if cell['filled']], [1, 2])
        index = [row for row in campaign_locations(ROOT, ('rectangle',)) if row['case'] == self.case]
        for stage, bounds in [('hurry-quote', [212, 409, 809, 429]),
                              ('hurry-payment-default', [284, 370, 300, 390]),
                              ('hurry-payment-draft', [514, 410, 811, 430]),
                              ('hurry-payment-draft-repeat', [211, 410, 508, 430])]:
            self.assertTrue(any(row['space'] == VIEWPORT_SPACE and row['checkpoint'] == stage and
                                row['bounds'] == bounds for row in index), (stage, bounds))

    def test_public_original_hurry_controls_and_native_stock_positions(self):
        rows = [r for r in campaign_locations(ROOT, ('point', 'rectangle')) if r['case'] == self.case]
        clicks = [r for r in rows if r['kind'] == 'point' and r['space'] == VIEWPORT_SPACE and 'control_pointer' in r]
        self.assertEqual(len(clicks), 20)
        self.assertEqual(len([r for r in clicks if r.get('target_tile_pointer', '').endswith('/capital_hit/native_tile')]), 2)
        for click in clicks:
            if not click.get('target_tile_pointer', '').endswith('/capital_hit/native_tile'):
                continue
            tile, = (r for r in rows if r['pointer'] == click['target_tile_pointer'])
            canvas, = (r for r in rows if r['pointer'] == click['target_canvas_pointer'])
            self.assertEqual((click['point'], canvas['point'], tile['point']), ([528, 312], [528, 312], [67, 57]))

        indexes = {r['pointer']: r for r in rows if r['kind'] == 'rectangle'}
        by_checkpoint = {r['checkpoint']: r for r in clicks}
        for name in ('hurry-payment-draft', 'hurry-payment-draft-repeat'):
            click = by_checkpoint[name]
            self.assertEqual(self.actions[name]['bounds'], indexes[click['control_pointer']]['bounds'])
        stages = {r['checkpoint']: r for r in rows if 'waiting_production_projects' in r}
        self.assertEqual(len(stages), 17)
        for checkpoint, stock in (('hurry-canceled-city', 0), ('hurry-paid-city', 2), ('my2522-advance', 2)):
            record = stages[checkpoint]
            self.assertEqual((record['point'], record['production_project'], record['production_minerals'],
                              record['waiting_production_projects']), ([67, 57], 68, stock, []))
