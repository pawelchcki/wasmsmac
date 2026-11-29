"""Check measured original compact right-click menus and real map actions."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import NATIVE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / 'ui'
CASES = UI / 'cases/crossfire-map-context-viewport.json'
OBSERVATION = UI / 'observations/smacx-gog-2.0-crossfire-map-context-viewport.json'


class CrossfireMapContextViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite['cases']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[cls.case['id']]
        cls.trace = {phase['id']: phase for phase in cls.output['trace']}

    def test_two_captures_hold_the_complete_seeded_world(self):
        reference = self.record['reference']
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['contract'], self.case['algorithm'])
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(list(self.trace), [step['id'] for step in self.case['input']['steps']])
        self.assertEqual(len(self.trace), 18)
        self.assertEqual((self.output['space'], self.output['size']), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(self.output['desktop'], {'current': [800, 600], 'maximum': [800, 600]})
        opening = read_json(UI / 'observations/smacx-gog-2.0-crossfire-map-zoom.json')['observations'][0]['output']
        self.assertEqual(self.output['world'], opening['world'])
        self.assertEqual(self.output['energy'], opening['energy_reserves'])
        self.assertEqual([player['id'] for player in self.output['world']['players']], list(range(1, 8)))

    def test_context_places_and_transcripts_follow_the_actual_click(self):
        positions = (
            ('capital', [432, 205], [433, 207, 635, 501], 21),
            ('scout', [430, 188], [431, 190, 633, 358], 12),
            ('east-edge', [773, 245], [572, 247, 774, 401], 11),
            ('west', [210, 190], [211, 192, 413, 346], 11),
            ('east', [528, 216], [529, 218, 731, 386], 12),
        )
        camera = self.trace['map']['camera']
        for phase, coordinates, bounds, count in positions:
            with self.subTest(phase=phase):
                point = self.trace[phase]
                paint = point['paint']
                self.assertEqual(point['camera'], camera)
                self.assertEqual(point['native_context_modal'], 1)
                self.assertEqual(point['input_viewport_point'], coordinates)
                self.assertEqual(paint['bounds'], bounds)
                left, top, right, bottom = bounds
                self.assertEqual(paint['frame_bounds'], [left, top - 1, right, bottom + 1])
                self.assertEqual(paint['row_pitch_pixels'], 14)
                self.assertEqual([row['index'] for row in paint['rows']], list(range(count)))
                rows = paint['rows']
                self.assertEqual(rows[0]['label'], 'MOVE CURSOR TO HERE')
                self.assertEqual(rows[-1]['label'], 'HELP')
                self.assertEqual(any(row.get('label') == 'ACTION...' for row in rows),
                                 phase in {'capital', 'scout', 'east'})
                for index, row in enumerate(rows):
                    self.assertEqual(row['bounds'], [left, top + 14 * index, right, top + 14 * (index + 1)])
        self.assertLess(self.trace['east-edge']['paint']['bounds'][0], 773)
        self.assertEqual(self.trace['east-reopen']['paint'], self.trace['east']['paint'])

    def test_original_city_and_action_branches_open_and_close(self):
        tutorial = self.trace['city-tutorial']
        self.assertEqual(tutorial['input_viewport_point'], [486, 256])
        self.assertIn('tutorial-close', tutorial['paint']['paint']['controls'])
        city = self.trace['city-ready']
        self.assertIn('city-ok', city['paint']['paint']['upper']['controls'])
        for name in ('city-closed', 'scout-closed', 'east-edge-closed', 'west-closed', 'action-closed'):
            with self.subTest(name=name):
                point = self.trace[name]
                self.assertEqual(point['view'], 'map')
                self.assertEqual(point['native_context_modal'], 0)
                self.assertEqual(point['camera'], self.trace['map']['camera'])
        hover = self.trace['action-hover']
        self.assertEqual(hover['input_viewport_point'], [552, 263])
        selected, = [row for row in hover['paint']['rows'] if row.get('selected')]
        self.assertEqual((selected['index'], selected['label'], selected['tone']), (3, 'ACTION...', 'highlight'))
        action = self.trace['action-menu']
        self.assertEqual(action['input_viewport_point'], [572, 266])
        self.assertEqual(action['paint']['bounds'], [573, 268, 795, 590])
        self.assertEqual(action['native_context_modal'], 1)
        rows = action['paint']['rows']
        self.assertEqual(len(rows), 23)
        self.assertEqual(rows[0]['label'], 'OBLITERATE BASE')
        self.assertEqual((rows[15]['label'], rows[15]['shortcut']), ('UPGRADE UNIT', 'CTRL+U'))
        self.assertEqual(rows[-1]['label'], 'SKIP TURN')

    def test_move_cursor_places_map_coordinates_and_lit_outline(self):
        before = self.trace['east-reopen']
        moved, centered = self.trace['move-cursor'], self.trace['centered']
        self.assertEqual(moved['input_viewport_point'], [583, 224])
        self.assertEqual(moved['camera'], centered['camera'])
        self.assertEqual(before['camera']['target_tile_xy'], [19, 67])
        self.assertEqual(moved['camera']['target_tile_xy'], [21, 67])
        self.assertEqual(moved['camera']['top_left_tile_xy'], [12, 58])
        self.assertEqual(moved['camera']['pixel_origin_xy'], [0, 0])
        self.assertEqual(moved['camera']['pixels_per_tile_xy'], [96, 48])
        self.assertFalse(any([actor['x'], actor['y']] == [21, 67]
                             for name in ('bases', 'units') for actor in self.output['world'][name]))
        for point in (moved, centered):
            self.assertEqual(point['native_context_modal'], 0)
            self.assertEqual(point['native_selection'], {'mode': 0, 'unit_runtime_id': 0})
            paint = point['paint']
            self.assertEqual(paint['view_cursor']['bounds'], [388, 194, 479, 239])
            self.assertEqual(paint['base_label']['bounds'], [296, 235, 377, 246])
            self.assertEqual(paint['base_label']['tile_xy'], [19, 67])
            self.assertFalse(paint['scout_highlight']['visible'])
            self.assertEqual(paint['hud']['cursor_coordinates'],
                             {'label': '(21, 67)', 'bounds': [194, 516, 232, 525]})

    def test_location_index_keeps_context_focus_and_all_rectangles_in_the_physical_viewport(self):
        locations = list(walk_geometry(self.output, ('rectangle',)))
        painted = [entry for entry in locations if entry[4] == VIEWPORT_SPACE]
        registered = [entry for entry in locations if entry[4] == NATIVE]
        self.assertEqual((len(locations), len(painted), len(registered)), (413, 385, 28))
        self.assertEqual({entry[3] for entry in registered}, {'city-tutorial', 'city-ready'})
        for _, _, _, phase, _, (left, top, right, bottom) in painted:
            self.assertIn(phase, self.trace)
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        selected, = [row for row in self.trace['action-hover']['paint']['rows'] if row.get('selected')]
        self.assertIn(('rectangle', ('trace', 12, 'paint', 'rows', 3, 'bounds'),
                       'ACTION...', 'action-hover', VIEWPORT_SPACE, selected['bounds']), painted)


if __name__ == '__main__':
    unittest.main()
