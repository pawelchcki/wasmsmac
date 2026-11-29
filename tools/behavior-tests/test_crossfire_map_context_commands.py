"""Check original compact square inspection and Scout movement with locations."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / 'ui'
CASES = UI / 'cases/crossfire-map-context-commands.json'
OBSERVATION = UI / 'observations/smacx-gog-2.0-crossfire-map-context-commands.json'


class CrossfireMapContextCommandsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite['cases']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[cls.case['id']]
        cls.trace = {point['id']: point for point in cls.output['trace']}

    def test_two_original_sessions_follow_the_nine_inputs_and_keep_all_factions(self):
        reference = self.record['reference']
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['contract'], self.case['algorithm'])
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((self.output['space'], self.output['size']), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(list(self.trace), [step['id'] for step in self.case['input']['steps']])
        for point in self.trace.values():
            state = point['native']
            self.assertEqual(len(state['world']['bases']), 7)
            self.assertEqual([faction['id'] for faction in state['world']['players']], list(range(1, 8)))
            self.assertEqual(set(state['energy']), set('1234567'))
            self.assertEqual(state['map_selection'], {'mode': 1, 'unit_runtime_id': 0})
            self.assertEqual(point['camera'], self.trace['map']['camera'])

    def test_square_info_changes_only_the_inspected_tile_and_painted_detail(self):
        initial = self.trace['map']['native']
        opening = self.trace['capital-info']
        empty = self.trace['east-info']
        for phase in ('east-menu', 'east-info', 'capital-menu', 'capital-info', 'east-move-menu'):
            state = self.trace[phase]['native']
            self.assertEqual(dict(state, modal_state=0), initial)
        self.assertEqual(self.trace['east-menu']['hud']['tile'], self.trace['map']['hud']['tile'])
        self.assertEqual(self.trace['capital-menu']['hud']['tile'], empty['hud']['tile'])
        for point, tile, elevation in ((empty, [21, 67], 'ELEV: 212M'),
                                       (opening, [19, 67], 'ELEV: 236M')):
            hud = point['hud']
            self.assertEqual(hud['tile']['tile_xy'], tile)
            self.assertEqual(hud['tile']['coordinates']['bounds'], [194, 516, 232, 525])
            self.assertEqual(hud['tile']['elevation'], {'label': elevation, 'bounds': [147, 457, 199, 464]})
            self.assertEqual(hud['tile']['terrain']['label'], 'FLAT & ARID')
            self.assertEqual(hud['map_anchors']['scout_highlight']['tile_xy'], [19, 67])
        self.assertIsNone(empty['hud']['unit'])
        self.assertEqual(opening['hud']['unit']['name']['label'], 'SCOUT PATROL')
        self.assertEqual(opening['hud']['unit']['movement']['label'], 'MOVES: 1')

    def test_move_commands_send_the_same_scout_east_and_back(self):
        phases = (('map', [19, 67], 1, 11, [423, 177, 436, 204]),
                  ('east-moved', [21, 67], 2, 12, [520, 180, 532, 197]),
                  ('return-moved', [19, 67], 3, 13, [433, 178, 451, 212]))
        for name, position, turn, credits, highlight in phases:
            with self.subTest(name=name):
                point = self.trace[name]
                state = point['native']
                scout, = [unit for unit in state['world']['units'] if unit['runtime_id'] == 0]
                self.assertEqual([scout['x'], scout['y']], position)
                self.assertEqual((scout['owner'], scout['prototype_id'], scout['home_base_id'],
                                  scout['movement_spent'], scout['order_code']), (1, 2, -1, 0, 0))
                self.assertEqual((state['world']['turn'], state['energy']['1']), (turn, credits))
                self.assertEqual(point['hud']['unit']['movement']['label'], 'MOVES: 1')
                self.assertEqual(point['hud']['map_anchors']['scout_highlight']['bounds'], highlight)
                self.assertEqual(point['hud']['map_anchors']['scout_highlight']['tile_xy'], position)
        final_treasuries = self.trace['return-moved']['native']['energy']
        self.assertEqual(final_treasuries, dict(zip('1234567', (13, 11, 12, 106, 11, 12, 12), strict=True)))

    def test_commands_are_inside_real_rows_and_return_popup_lacks_local_activation(self):
        for menu, name, label in (('east-menu', 'east-info', 'INFO ON THIS SQUARE'),
                                  ('capital-menu', 'capital-info', 'INFO ON THIS SQUARE'),
                                  ('east-move-menu', 'east-moved', 'MOVE UNIT TO HERE'),
                                  ('return-menu', 'return-moved', 'MOVE UNIT TO HERE')):
            point = self.trace[menu]
            self.assertEqual(point['native']['modal_state'], 1)
            row, = [row for row in point['paint']['rows'] if row.get('label') == label]
            left, top, right, bottom = row['bounds']
            x, y = self.trace[name]['input_viewport_point']
            self.assertTrue(left <= x < right and top <= y < bottom)
            self.assertEqual(self.trace[name]['native']['modal_state'], 0)
        return_menu = self.trace['return-menu']['paint']
        self.assertEqual(return_menu['bounds'], [433, 213, 635, 493])
        occupied, empty = ([row.get('label') for row in self.trace[phase]['paint']['rows']]
                           for phase in ('capital-menu', 'return-menu'))
        self.assertEqual(occupied[1], 'ACTIVATE UNIT HERE')
        self.assertEqual(empty, occupied[:1] + occupied[2:])

    def test_original_index_reports_painted_elements_and_native_actors_in_each_phase(self):
        locations = list(walk_geometry(self.output, ('rectangle', 'point')))
        painted = [entry for entry in locations if (entry[0], entry[4]) == ('rectangle', VIEWPORT_SPACE)]
        self.assertEqual(len(painted), 237)
        for _, _, _, phase, _, (left, top, right, bottom) in painted:
            self.assertIn(phase, self.trace)
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        native_units = [entry for entry in locations if entry[4] == MAP_TILE and entry[1][-2] == 'units']
        self.assertEqual({entry[3] for entry in native_units}, set(self.trace))
        self.assertTrue(any(entry[3:] == ('east-moved', MAP_TILE, [21, 67]) for entry in native_units))


if __name__ == '__main__':
    unittest.main()
