"""Asset-free checks for the original MY2631 Rover Formers and road replay."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_late_rover_formers_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-late-rover-formers.json')


class LateRoverFormersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_pinned_original_two_fresh_loads(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['primary_seal'], self.fixture['primary_seal'])
        self.assertEqual(list(self.points), list(contract.STAGES))
        contract.validate(self.output, self.fixture)

    def test_real_workshop_pickers_and_apply(self):
        for stage, name, control, label, bounds in (
            ('chassis', 'chassis', 'cell-0-1', 'SPEEDER', [351, 172, 456, 263]),
            ('weapon', 'equipment', 'cell-3-3', 'TERRAFORMING UNIT', [567, 454, 672, 544]),
        ):
            with self.subTest(picker=name):
                point = self.points[stage]
                item, = (element for element in point['locations']['elements'] if element['id'] == control)
                self.assertEqual((item['label'], item['bounds']), (label, bounds))
                self.assertEqual(point['input']['control'], control)
        draft, applied = (self.points[key] for key in ('former-draft', 'applied'))
        self.assertIsNone(draft['design'])
        self.assertEqual(draft['preview'], {'preview_name': 'ROVER FORMERS', 'cost_minerals': 40})
        self.assertEqual(applied['design']['name'], 'Rover Formers')
        self.assertEqual(applied['design']['slot'], 67)

    def test_catalogue_and_actual_full_hurry_before_birth(self):
        opened, focused, paid = (self.points[key] for key in ('first-page', 'former-focus', 'paid'))
        self.assertEqual(opened['catalogue'], {'count': 22, 'visible_count': 20, 'selected': 0})
        self.assertEqual(focused['catalogue'], {'count': 22, 'visible_count': 20, 'selected': 5})
        self.assertEqual(self.points['quote']['quote'], {'cost': 320, 'reserve': 487})
        self.assertEqual((paid['city']['project'], paid['city']['minerals'], paid['gaian_credits']), (67, 40, 167))
        self.assertIsNone(paid['former'])

    def test_actual_research_choice_and_born_vehicle(self):
        notice, picker, settled = (self.points[key] for key in ('breakthrough', 'technology-chooser', 'birth'))
        self.assertEqual((notice['native_turn'], notice['modal'], settled['modal']), (532, 1, 0))
        self.assertIn(17, notice['research']['owned'])
        self.assertEqual(picker['input'], {'control': 'superconductor', 'click_viewport_point': [510, 392]})
        self.assertEqual(settled['research']['target'], 7)
        self.assertEqual((settled['former']['tile_xy'], settled['former']['home_base_slot']), ([19, 67], 0))

    def test_road_command_location_and_native_retention(self):
        menu, road, retained = (self.points[key] for key in ('terraform-menu', 'road', 'retained'))
        command, = (item for item in menu['locations']['elements'] if item['id'] == 'build-road')
        self.assertEqual((command['label'], command['enabled'], command['bounds']),
                         ('BUILD ROAD (1 TURNS)', True, [140, 101, 491, 121]))
        self.assertEqual(menu['input']['click_viewport_point'], [230, 111])
        self.assertEqual((menu['target_tile']['items'], road['target_tile']['items'], retained['target_tile']['items']),
                         (537957378, 537957382, 537957382))
        self.assertEqual([point['former']['movement_spent'] for point in (menu, road, retained)], [3, 6, 0])
        self.assertEqual([point['former']['native_slot'] for point in (road, retained)], [86, 85])

    def test_missing_road_or_early_vehicle_is_rejected(self):
        for key, field, value in (('road', 'target_tile', {'tile_xy': [21, 67], 'items': 537957378}),
                                  ('paid', 'former', self.points['breakthrough']['former'])):
            with self.subTest(checkpoint=key):
                altered = deepcopy(self.output)
                point, = (point for point in altered['trace'] if point['id'] == key)
                point[field] = value
                with self.assertRaises(ProtocolError):
                    contract.validate(altered, self.fixture)

    def test_index_preserves_workshop_pixels_and_native_road_tile(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        card, = [entry for entry in index if entry['checkpoint'] == 'former-focus'
                 and entry.get('bounds') == [176, 177, 308, 282] and entry['label'] == 'Rover Formers']
        self.assertEqual(card['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'road' and row.get('point') == [21, 67] and
                            row['space'] == 'original-map-tile' for row in index))


if __name__ == '__main__':
    unittest.main()
