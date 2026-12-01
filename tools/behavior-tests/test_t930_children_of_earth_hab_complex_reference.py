"""Check the recorded original TRACE930 capital purchase and growth without installed assets."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import t930_children_of_earth_hab_complex_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-t930-children-of-earth-hab-complex.json')


class Trace930HabComplexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_pinned_source_and_original_interaction(self):
        reference = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['replay_source'], self.fixture['save'])
        self.assertEqual(reference['primary_seals'], [self.fixture[k] for k in ('source_seal', 'primary_followup_seal')])
        contract.validate(self.output, self.fixture)

    def test_native_eligible_card_focus_and_original_paid_quote(self):
        picker, focused, queued, quote, choice, paid = [self.points[k] for k in (
            'production-picker', 'hab-focused', 'hab-queued', 'hurry-quote', 'hurry-selected', 'hurry-paid')]
        self.assertEqual(picker['catalogue']['visible_capacity'], 20)
        self.assertEqual(len(picker['catalogue']['options']), 26)
        self.assertEqual(focused['catalogue']['selected_index'], 17)
        self.assertEqual(contract.elements(focused)['option-17']['bounds'], [446, 393, 578, 498])
        self.assertEqual(queued['city']['project'], -24)
        self.assertEqual(quote['quote'], choice['quote'])
        self.assertEqual(quote['quote'], {'cost': 252, 'reserve': 673})
        self.assertEqual(contract.elements(quote)['ok']['bounds'], [212, 450, 809, 470])
        self.assertEqual([x['faction_credits']['player:1'] for x in (quote, choice, paid)], [673, 673, 421])
        self.assertEqual([x['city']['minerals'] for x in (quote, choice, paid)], [1, 1, 64])
        self.assertNotIn(24, paid['city']['facilities'])

    def test_installed_in_original_modal_before_ordinary_continuation(self):
        notice, focus, settled = [self.points[k] for k in ('capital-completion', 'completion-proceed', 'MY3032')]
        self.assertEqual((notice['native_turn'], notice['modal'], notice['notice_focus']), (932, 1, 'zoom'))
        self.assertIn(24, notice['city']['facilities'])
        self.assertEqual(focus['notice_focus'], 'proceed')
        self.assertEqual((settled['modal'], settled['city']['project'], settled['city']['minerals']), (0, -69, 0))
        installed = contract.elements(self.points['city-installed'])
        self.assertEqual(installed['installed-hab']['bounds'], [720, 196, 794, 207])
        self.assertEqual(installed['growth-timer']['label'], 'GROWTH: 3 TURNS')

    def test_first_growth_adds_original_wrapped_worked_tile_and_painted_intakes(self):
        calendar = [self.points[f'MY{y}'] for y in range(3031, 3036)]
        self.assertEqual([row['city']['population'] for row in calendar], [7, 7, 7, 7, 8])
        self.assertEqual([row['city']['nutrients'] for row in calendar], [35, 42, 49, 56, 8])
        self.assertEqual(calendar[-1]['worked_mask'], 127)
        final = self.points['city-grown']
        new_worked = next(row for row in final['worked_tiles'] if row['bit'] == 6)
        self.assertEqual((new_worked['tile_xy'], new_worked['address_offset_bytes']), ([38, 38], 34276))
        self.assertEqual(final['painted_nutrient_intake_use'], [24, 16])
        self.assertEqual(final['painted_growth_timer'], 'GROWTH: 8 TURNS')
        self.assertEqual((new_worked['x'], new_worked['y']), tuple(self.output['uninterrupted_new_worked_tile']['tile']))

    def test_original_ai_notices_and_seven_slot_projection_at_growth(self):
        ai = [p for p in self.output['trace'] if p.get('ai_builder') is not None]
        self.assertEqual([(p['native_turn'], p['ai_builder']['tile_xy'], p['ai_builder_queue']['project']) for p in ai],
                         [(931, [14, 60], -66), (931, [17, 13], -65), (933, [27, 1], -92), (934, [17, 13], -65)])
        self.assertEqual(ai[2]['pointer_input']['click_viewport_point'], [511, 498])
        self.assertEqual(self.points['city-grown']['project_registry_locations'][22], ai[2]['ai_builder']['native_slot'])
        self.assertEqual(self.points['city-grown']['native_counts']['factions'], 7)

    def test_original_location_index_and_mutation_guards(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'hab-focused' and row.get('bounds') == [446, 393, 578, 498] and
                            row['viewport_size'] == [1024, 768] and row['element_state']['selected'] for row in index))
        self.assertTrue(any(row['checkpoint'] == 'city-grown' and row.get('point') == [38, 38] and
                            row['space'] == 'original-map-tile' for row in index))
        clicks = [row for row in index if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        self.assertEqual(len(clicks), 22)
        self.assertEqual({row['checkpoint']: row['point'] for row in clicks}, {
            stage['id']: stage['pointer_input']['click_viewport_point']
            for stage in self.output['trace'] if 'pointer_input' in stage
        })
        self.assertEqual({row['space'] for row in clicks}, {'viewport-pixels-top-left'})
        for phase, mutate in (
            ('hurry-paid', lambda point: point['city']['facilities'].append(24)),
            ('city-grown', lambda point: point['worked_tiles'][-1].update(tile_xy=[2, 38])),
            ('hive-notice-4', lambda point: point['ai_builder_queue'].update(project=-65)),
        ):
            with self.subTest(phase=phase):
                output = deepcopy(self.output)
                mutate(next(point for point in output['trace'] if point['id'] == phase))
                with self.assertRaises(ProtocolError):
                    contract.validate(output, self.fixture)


if __name__ == '__main__':
    unittest.main()
