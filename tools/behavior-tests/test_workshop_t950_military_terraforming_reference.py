"""Verify the original Bunker and Airbase work from the same TRACE950 fork."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, locations
from state_trace import workshop_t950_military_terraforming_original as capture
from test_workshop_t950_condenser_reference import elements, reference


ROOT = Path(__file__).parent / 'state_trace'
OBSERVATIONS = ROOT / 'observations/smacx-gog-2.0-workshop-t950-military-terraforming.json'
SAVE_SHA256 = '879d7f17f67ae7686927d1f557009d742452b223907b0223713cbc2fcb9319f4'
EXPECTED = {
    'bunker': {'order': 11, 'bit': 0x800, 'work': [4, 8, 0], 'last_turn': 958, 'input': [315, 151]},
    'airbase': {'order': 12, 'bit': 0x40000, 'work': [4, 8, 12, 16, 0], 'last_turn': 960, 'input': [315, 171]},
    'echelon-mirror': {'order': 17, 'bit': 0x800000, 'work': [4, 8, 12, 16, 20, 0],
                       'last_turn': 961, 'input': [315, 291]},
}


class WorkshopMilitaryTerraformingReferenceTests(unittest.TestCase):
    case_path = capture.CASES
    observation_path = OBSERVATIONS

    @classmethod
    def setUpClass(cls):
        suite = read_json(cls.case_path)
        cls.archive = read_json(cls.observation_path)
        cls.cases = suite['cases']
        cls.outputs = validate_observations(cls.archive, suite)

    def test_exact_pinned_load_and_independent_forks(self):
        _, prior_archive, prefix, _ = reference('workshop-t950-soil-enricher')
        reference_metadata = self.archive['reference']
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(reference_metadata['executable_sha256'], prior_archive['reference']['executable_sha256'])
        self.assertEqual(reference_metadata['source_save_sha256'], SAVE_SHA256)
        for case in self.cases:
            with self.subTest(case=case['id']):
                spec = case['input']
                output = self.outputs[case['id']]
                self.assertEqual(output['load'], prefix['load'])
                self.assertEqual(output['replayed_birth_checkpoints'], prefix['replayed_birth_checkpoints'])
                self.assertEqual(output['replayed_field_checkpoints'], [point['id'] for point in prefix['trace'][:8]])
                menu = output['trace'][0]
                self.assertEqual({key: value for key, value in menu.items() if key != 'input'},
                                 {key: value for key, value in prefix['trace'][7].items() if key != 'input'})
                control = elements(menu)[spec['control']]
                self.assertEqual((control['label'], control['enabled']), (spec['menu_label'], True))
                self.assertEqual(menu['input'], {'control': spec['control'], 'click_viewport_point':
                                                 EXPECTED[spec['action']]['input']})

    def test_original_work_and_first_changed_terrain_boundary(self):
        for case in self.cases:
            with self.subTest(case=case['id']):
                output = self.outputs[case['id']]
                trace = output['trace']
                menu, issued, *intervening, finish = trace
                outcome = output['outcome']
                expected = EXPECTED[case['input']['action']]
                before = menu['work_tile']['items']
                after = finish['work_tile']['items']
                self.assertEqual([point['work_tile']['items'] for point in [issued, *intervening]],
                                 [before] * (len(trace) - 2))
                self.assertEqual((before, after), (0x20109402, 0x20109402 | expected['bit']))
                self.assertEqual((outcome['items_before'], outcome['items_after'], outcome['items_xor']),
                                 (before, after, before ^ after))
                self.assertEqual((menu['worker']['order_code'], menu['worker']['work']), (0, 0))
                active_years = [point for point in (issued, *intervening, finish) if point['modal'] == 0]
                self.assertEqual([point['native_turn'] for point in active_years],
                                 list(range(menu['native_turn'], expected['last_turn'] + 1)))
                self.assertEqual([point['worker']['work'] for point in active_years], expected['work'])
                self.assertEqual([point['worker']['order_code'] for point in active_years],
                                 [expected['order']] * (len(active_years) - 1) + [0])
                self.assertEqual([point['worker']['movement_spent'] for point in active_years], [3] * len(active_years))
                settled_by_year = {point['native_turn']: point['worker'] for point in active_years}
                for pending in (point for point in intervening if point['modal'] == 1):
                    for field in ('order_code', 'work', 'movement_spent'):
                        self.assertEqual(pending['worker'][field], settled_by_year[pending['native_turn']][field])
                self.assertEqual((finish['worker']['order_code'], finish['worker']['work']), (0, 0))
                self.assertEqual(outcome['ordinary_turn_advances'], finish['native_turn'] - menu['native_turn'])
                self.assertEqual(sum(point.get('input', {}).get('control') == 'turn-complete' for point in trace),
                                 outcome['ordinary_turn_advances'])
                for point in trace:
                    actor = point['worker']
                    native = point['world']['native']
                    self.assertIn(actor, native['units'])
                    self.assertEqual([player['id'] for player in native['players']], list(range(1, 8)))
                    self.assertEqual((actor['owner'], actor['prototype_id'], actor['home_base_id'], actor['damage']),
                                     (1, 72, 39, 0))
                    self.assertEqual([actor['x'], actor['y']], case['input']['tile_xy'])

    def test_all_new_clicks_resolve_the_same_stage_control(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace' / 'observations' / self.observation_path.name
            path.parent.mkdir(parents=True)
            path.symlink_to(self.observation_path.resolve())
            indexed = list(locations(directory, ('point', 'rectangle')))
        by_pointer = {entry['pointer']: entry for entry in indexed}
        for case in self.cases:
            with self.subTest(case=case['id']):
                trace = self.outputs[case['id']]['trace']
                found = [entry for entry in indexed if entry['case'] == case['id']]
                self.assertEqual({tuple(row['viewport_size']) for row in found if row['space'] == VIEWPORT_SPACE},
                                 {(1024, 768)})
                clicks = [entry for entry in found if entry['pointer'].endswith('/input/click_viewport_point')
                          and '/trace/' in entry['pointer']]
                expected = [(point['id'], point['input']['control'], point['input']['click_viewport_point'])
                            for point in trace if 'click_viewport_point' in point.get('input', {})]
                self.assertEqual([(entry['checkpoint'], entry['control_id'], entry['point']) for entry in clicks], expected)
                for entry in clicks:
                    control = by_pointer[entry['control_pointer']]
                    self.assertEqual((control['checkpoint'], control['space']), (entry['checkpoint'], VIEWPORT_SPACE))
                    self.assertEqual(entry['viewport_size'], [1024, 768])
                    x, y = entry['point']
                    left, top, right, bottom = control['bounds']
                    self.assertTrue(left <= x < right and top <= y < bottom)
                self.assertTrue(any(entry['space'] == MAP_TILE and entry.get('point') == [5, 37] and
                                    entry['checkpoint'] == trace[-1]['id'] for entry in found))


class WorkshopEchelonMirrorReferenceTests(WorkshopMilitaryTerraformingReferenceTests):
    case_path = ROOT / 'cases/workshop-t950-echelon-mirror.json'
    observation_path = ROOT / 'observations/smacx-gog-2.0-workshop-t950-echelon-mirror.json'
