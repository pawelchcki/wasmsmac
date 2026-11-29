"""Check measured Classic compact right-click contexts and the actual city transition."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, ORIGINALS, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / 'ui'
CASES = UI / 'cases/classic-map-context-viewport.json'
OBSERVATION = UI / 'observations/smac-gog-2.0-classic-map-context-viewport.json'


class OriginalClassicMapContextViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite['cases']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[cls.case['id']]
        cls.trace = {point['id']: point for point in cls.output['trace']}

    def test_fresh_classic_sessions_load_the_same_complete_native_world(self):
        reference = self.record['reference']
        self.assertEqual(ORIGINALS[reference['executable_sha256']], 'classic')
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['contract'], self.case['algorithm'])
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((self.output['space'], self.output['size']), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(list(self.trace), [step['id'] for step in self.case['input']['steps']])
        self.assertEqual(len(self.trace), 12)
        source = self.output['source']
        self.assertEqual(source['case'], 'classic-conquer-rover-fresh-save-resume')
        self.assertEqual(source['executable_sha256'], reference['executable_sha256'])
        self.assertTrue(source['bytes_preserved'])
        initial = self.trace['map']['world']
        self.assertEqual(len(initial['players']), 7)
        self.assertEqual(len(initial['bases']), 6)
        self.assertEqual(len(initial['units']), 9)
        for point in self.trace.values():
            self.assertEqual(point['world'], initial)

    def test_five_real_popup_origins_and_all_row_locations(self):
        for name, click, bounds, rows in (
            ('east', [600, 164], [399, 166, 601, 320], 11),
            ('edge', [770, 246], [569, 248, 771, 402], 11),
            ('active-rover', [431, 192], [432, 194, 634, 376], 13),
            ('rover-stack', [337, 159], [338, 161, 540, 329], 12),
            ('capital', [527, 158], [528, 160, 730, 426], 19),
        ):
            with self.subTest(name=name):
                point = self.trace[name]
                paint = point['paint']
                self.assertEqual(point['input_viewport_point'], click)
                self.assertEqual((paint['bounds'], len(paint['rows'])), (bounds, rows))
                left, top, right, bottom = bounds
                self.assertEqual(paint['frame_bounds'], [left, top - 1, right, bottom + 1])
                self.assertEqual(paint['row_pitch_pixels'], 14)
                for index, row in enumerate(paint['rows']):
                    self.assertEqual(row['bounds'], [left, top + index * 14, right, top + (index + 1) * 14])
        for name in ('east', 'edge'):
            point = self.trace[name]
            self.assertLess(point['paint']['bounds'][0], point['input_viewport_point'][0])

    def test_actor_contexts_show_the_actual_command_inventory(self):
        commands = lambda name: [item.get('label') for item in self.trace[name]['paint']['rows']]
        active, stack, outside = map(commands, ('active-rover', 'rover-stack', 'east'))
        self.assertIn('ACTION...', active)
        self.assertIn('ACTIVATE UNIT HERE', active)
        self.assertEqual(stack, [label for label in active if label != 'ACTION...'])
        self.assertEqual(outside, [label for label in stack if label != 'ACTIVATE UNIT HERE'])
        self.assertIn('HURRY SCOUT PATROL', commands('capital'))
        for name in ('east-closed', 'edge-closed', 'active-rover-closed', 'rover-stack-closed'):
            self.assertEqual(self.trace[name]['view'], 'map')

    def test_real_zoom_opens_bunker_118_and_city_ok_restores_the_map(self):
        city = self.trace['capital-zoom']
        self.assertEqual(city['input_viewport_point'], [586, 196])
        row, = [row for row in self.trace['capital']['paint']['rows'] if row.get('label') == 'ZOOM TO BASE']
        x, y = city['input_viewport_point']
        left, top, right, bottom = row['bounds']
        self.assertTrue(left <= x < right and top <= y < bottom)
        controls = {entry['id']: entry for entry in city['paint']['elements']}
        self.assertEqual(controls['city-name']['label'], 'BUNKER 118')
        self.assertEqual(controls['close-city']['bounds'], [410, 354, 588, 374])
        self.assertEqual(city['paint']['selected_tab'], 'RESOURCE')
        occupant, = [base for base in city['world']['bases'] if base['name'] == 'Bunker 118']
        self.assertEqual((occupant['x'], occupant['y']), (30, 20))
        closed = self.trace['capital-closed']
        self.assertEqual((closed['input_viewport_point'], closed['view']), ([499, 364], 'map'))

    def test_all_painted_rectangles_and_native_actor_points_have_correct_spaces(self):
        locations = list(walk_geometry(self.output, ('rectangle', 'point')))
        painted = [row for row in locations if row[0] == 'rectangle']
        self.assertTrue(painted)
        for _, _, _, phase, space, (left, top, right, bottom) in painted:
            self.assertIn(phase, self.trace)
            self.assertEqual(space, VIEWPORT_SPACE)
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        self.assertTrue(any(kind == 'point' and phase == 'capital-zoom' and space == MAP_TILE and value == [30, 20]
                            and path[-2] == 'bases' for kind, path, _, phase, space, value in locations))


if __name__ == '__main__':
    unittest.main()
