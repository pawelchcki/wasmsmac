"""Check the recorded original TRACE940 Oak facility and mineral trace without assets."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import t940_oak_robotic_assembly_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-t940-oak-robotic-assembly.json')


class Trace940OakAssemblyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {p['id']: p for p in cls.output['trace']}

    def test_exact_pinned_source_and_original_route(self):
        ref = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(ref['engine_version'], 'wine-11.20')
        self.assertEqual(ref['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(ref['replay_source'], self.fixture['save'])
        self.assertEqual(ref['source_seal'], self.fixture['source_seal'])
        self.assertEqual(ref['primary_audit'], self.fixture['primary_audit'])
        contract.validate(self.output, self.fixture)

    def test_actual_facility_focus_and_native_payment(self):
        picker, focused, quote, choice, paid = [self.points[k] for k in (
            'production-picker', 'facility-focused', 'hurry-quote', 'hurry-selected', 'hurry-paid')]
        self.assertEqual((picker['catalogue']['visible_capacity'], len(picker['catalogue']['options'])), (20, 25))
        self.assertEqual(focused['catalogue']['selected_index'], 17)
        self.assertEqual(contract.elements(focused)['option-17']['bounds'], [446, 393, 578, 498])
        self.assertEqual(quote['quote'], choice['quote'])
        self.assertEqual(quote['quote'], {'cost': 292, 'reserve': 461})
        self.assertEqual([x['faction_credits']['player:1'] for x in (quote, choice, paid)], [461, 461, 169])
        self.assertEqual([x['city']['minerals'] for x in (quote, choice, paid)], [14, 14, 160])
        self.assertNotIn(19, paid['city']['facilities'])

    def test_completion_and_settled_adjustment_are_distinct_original_phases(self):
        completion, proceed, fresh, later = (self.points[k] for k in ('oak-completion', 'completion-proceed', 'MY3042', 'MY3043'))
        self.assertEqual((completion['native_turn'], completion['modal'], completion['notice_focus']), (942, 1, 'zoom'))
        self.assertEqual(proceed['notice_focus'], 'proceed')
        self.assertEqual([p['city']['project'] for p in (completion, proceed, fresh, later)], [-19, -19, -69, -69])
        self.assertEqual([contract.mineral_values(p['city']) for p in (completion, proceed, fresh, later)],
                         [(1, 2, 2, 1), (1, 2, 2, 1), (1, 2, 3, 2), (1, 2, 3, 2)])
        self.assertTrue(all(19 in p['city']['facilities'] for p in (completion, proceed, fresh, later)))
        for key in ('oak-installed', 'oak-persistence'):
            point = self.points[key]
            self.assertEqual(point['painted_minerals'], {'intake': 3, 'used': 1, 'surplus': 2})
            self.assertEqual(contract.elements(point)['facility-robotic-assembly']['bounds'], [720, 168, 818, 179])

    def test_capital_mineral_comparison_and_actual_intervening_notices(self):
        self.assertEqual({contract.mineral_values(p['capital']) for p in self.points.values()}, {(0, 2, 2, 0)})
        self.assertEqual([self.points[key]['capital']['population'] for key in ('MY3041', 'MY3042', 'MY3043')], [8, 8, 9])
        self.assertEqual([(p['ai_builder']['tile_xy'], p['ai_builder_queue']['project'], p['ai_builder_queue']['minerals'])
                          for p in self.points.values() if 'ai_builder' in p], [([14, 60], -66, 5), ([17, 13], -66, 19)])
        self.assertEqual([p['native_turn'] for p in self.output['uninterrupted_minerals']], [941, 942, 942, 943])
        self.assertEqual(self.output['uninterrupted_minerals'][-1]['settlements'][1]['stored_ore_fields'],
                         self.points['oak-persistence']['city']['mineral_fields'])

    def test_location_index_includes_measured_capacity_and_oak_tile(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'facility-focused' and row.get('bounds') == [446, 393, 578, 498] and
                            row['viewport_size'] == [1024, 768] and row['element_state']['selected'] for row in index))
        self.assertTrue(any(row['checkpoint'] == 'oak-persistence' and row.get('bounds') == [715, 355, 761, 364]
                            for row in index))
        self.assertTrue(any(row['checkpoint'] == 'oak-persistence-located' and row.get('point') == [576, 288] for row in index))
        self.assertTrue(any(row['checkpoint'] == 'oak-persistence' and row.get('point') == [4, 38] and
                            row['space'] == 'original-map-tile' for row in index))
        clicks = [row for row in index if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        self.assertEqual(len(clicks), 18)
        self.assertEqual({row['checkpoint']: row['point'] for row in clicks}, {
            stage['id']: stage['pointer_input']['click_viewport_point']
            for stage in self.points.values() if 'pointer_input' in stage
        })
        self.assertEqual({row['space'] for row in clicks}, {'viewport-pixels-top-left'})

    def test_mutated_adjusted_intake_or_original_timing_fails(self):
        for phase, change in (
            ('oak-completion', lambda point: point['city']['mineral_fields'].update(mineral_intake_2=3)),
            ('MY3043', lambda point: point['city']['mineral_fields'].update(mineral_intake=3)),
            ('oak-persistence', lambda point: point['painted_minerals'].update(surplus=1)),
            ('hive-notice-1', lambda point: point['ai_builder_queue'].update(project=-65)),
        ):
            with self.subTest(phase=phase):
                modified = deepcopy(self.output)
                change(next(p for p in modified['trace'] if p['id'] == phase))
                with self.assertRaises(ProtocolError):
                    contract.validate(modified, self.fixture)


if __name__ == '__main__':
    unittest.main()
