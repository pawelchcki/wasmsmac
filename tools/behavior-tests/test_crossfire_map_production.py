"""Check original map production focus and same-year Hurry amount boundaries."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / 'ui'
CASES = UI / 'cases/crossfire-map-production.json'
OBSERVATION = UI / 'observations/smacx-gog-2.0-crossfire-map-production.json'
ZERO = 'crossfire-map-production-zero-payment-limit-800'
PAID = 'crossfire-map-production-cancel-and-pay-800'


class CrossfireMapProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.suite = {case['id']: case for case in suite['cases']}
        cls.record = read_json(OBSERVATION)
        cls.outputs = validate_observations(cls.record, suite)
        cls.traces = {case: {point['id']: point for point in output['trace']}
                      for case, output in cls.outputs.items()}

    @staticmethod
    def elements(point):
        return {item['id']: item for item in point['paint']['elements']}

    def test_two_fresh_runs_capture_29_steps_and_all_seven_factions(self):
        reference = self.record['reference']
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['contract'], 'ui.crossfire_map_production.v1')
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual({key: len(trace) for key, trace in self.traces.items()}, {ZERO: 16, PAID: 13})
        for case, trace in self.traces.items():
            output = self.outputs[case]
            self.assertEqual((output['space'], output['size']), (VIEWPORT_SPACE, [800, 600]))
            self.assertEqual(output['desktop'], {'current': [800, 600], 'maximum': [800, 600]})
            self.assertEqual(list(trace), [step['id'] for step in self.suite[case]['input']['steps']])
            for point in trace.values():
                world = point['native']['world']
                self.assertEqual(world['turn'], 1)
                self.assertEqual([player['id'] for player in world['players']], list(range(1, 8)))
                for actors in (world['bases'], world['units']):
                    self.assertEqual(sorted(actor['owner'] for actor in actors), list(range(1, 8)))
                self.assertEqual(point['camera'], trace['map']['camera'])
                self.assertFalse(point['registration']['city_visible'])

    def test_map_based_production_focus_does_not_commit_a_project(self):
        trace = self.traces[ZERO]
        for phase, focused in (('change-default', 2), ('change-colony', 1)):
            point = trace[phase]
            registration = point['registration']
            self.assertTrue(registration['picker_visible'])
            self.assertEqual((registration['shape'], registration['capacity']), ([5, 3], 15))
            self.assertEqual(registration['selected_index'], focused)
            self.assertEqual([item['label'] for item in registration['options']],
                             ['Scout Patrol', 'Colony Pod', 'Formers', 'Stockpile Energy', 'The Weather Paradigm'])
            paint = point['paint']
            self.assertEqual(paint['frame_bounds'], [37, 0, 763, 387])
            self.assertEqual([card['index'] for card in paint['cards'] if card['selected']], [focused])
            self.assertEqual(len([card for card in paint['cards'] if card['label']]), 5)
        self.assertEqual(trace['change-colony']['input_viewport_point'], [266, 44])
        self.assertEqual(trace['change-cancel']['input_viewport_point'], [552, 342])
        self.assertEqual(trace['change-cancel']['native'], trace['map']['native'])

    def test_confirming_zero_preserves_minerals_and_uses_the_current_turn_payment(self):
        trace = self.traces[ZERO]
        for name in ('quote-default', 'quote-partial', 'repeat-quote', 'repeat-partial'):
            paint = trace[name]['paint']
            self.assertEqual((paint['cost'], paint['available']), (32, 11))
            self.assertEqual(self.elements(trace[name])['quote']['bounds'], [167, 87, 632, 386])
        default = trace['payment-default']
        zero = trace['payment-zero']
        self.assertEqual((default['paint']['range'], default['paint']['value'], default['paint']['selected']),
                         ([0, 11], 11, True))
        self.assertEqual((zero['paint']['value'], zero['paint']['selected']), (0, False))
        self.assertEqual(self.elements(zero)['payment-caret']['bounds'], [271, 126, 272, 143])
        self.assertEqual(trace['zero-confirmed']['native'], trace['map']['native'])
        notice = trace['second-payment-limit']
        self.assertEqual(notice['input_viewport_point'], [397, 224])
        self.assertEqual(self.elements(notice)['limit']['bounds'], [146, 87, 654, 386])
        self.assertEqual(notice['paint']['message'], 'ONLY ONE "HURRY" PAYMENT PER TURN CAN BE MADE AT A SINGLE BASE.')
        self.assertEqual(trace['limit-closed']['native'], trace['map']['native'])

    def test_canceling_the_draft_keeps_hurry_available_and_actual_ten_pays_once(self):
        trace = self.traces[PAID]
        opening = trace['map']['native']
        self.assertEqual(trace['payment-seven']['paint']['value'], 7)
        self.assertEqual(trace['payment-canceled']['native'], opening)
        self.assertEqual(trace['repeat-payment']['paint']['value'], 11)
        self.assertTrue(trace['repeat-payment']['paint']['selected'])
        self.assertEqual(trace['payment-ten']['paint']['value'], 10)
        expected = deepcopy(opening)
        expected['energy']['1'] = 1
        gaia, = [row for row in expected['world']['bases'] if row['owner'] == 1]
        self.assertEqual((gaia['project_id'], gaia['raw_minerals']), (1, 9))
        gaia['raw_minerals'] = 11
        self.assertEqual(trace['ten-confirmed']['native'], expected)
        self.assertEqual(trace['ten-confirmed']['paint']['energy']['label'], 'ENERGY: 1')

    def test_location_index_retains_the_original_dialog_choice_and_amount_caret(self):
        for case, output in self.outputs.items():
            geometry = list(walk_geometry(output, ('rectangle',)))
            painted = [row for row in geometry if row[4] == VIEWPORT_SPACE]
            self.assertTrue(painted)
            for _, _, _, phase, _, (left, top, right, bottom) in painted:
                self.assertIn(phase, self.traces[case])
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        zero = self.traces[ZERO]
        self.assertTrue(self.elements(zero['quote-partial'])['quote-option-1']['selected'])
        self.assertFalse(self.elements(zero['quote-partial'])['quote-option-0']['selected'])
        self.assertEqual(self.elements(zero['payment-default'])['payment-caret']['bounds'], [278, 126, 279, 143])


if __name__ == '__main__':
    unittest.main()
