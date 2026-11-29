"""Check original compact destination controls and the Scout's assigned home."""

from copy import deepcopy
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / 'ui'
CASES = UI / 'cases/crossfire-ordered-travel.json'
OBSERVATION = UI / 'observations/smacx-gog-2.0-crossfire-ordered-travel.json'


class CrossfireOrderedTravelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite['cases']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[cls.case['id']]
        cls.trace = {point['id']: point for point in cls.output['trace']}

    def test_two_original_runs_record_all_21_boundaries_on_the_800_viewport(self):
        reference = self.record['reference']
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['contract'], self.case['algorithm'])
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((self.output['space'], self.output['size']), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(self.output['desktop'], {'current': [800, 600], 'maximum': [800, 600]})
        self.assertEqual(list(self.trace), [step['id'] for step in self.case['input']['steps']])
        self.assertEqual(len(self.trace), 21)
        for point in self.trace.values():
            native = point['native']
            self.assertEqual([player['id'] for player in native['world']['players']], list(range(1, 8)))
            self.assertEqual(set(native['energy']), set('1234567'))
            self.assertEqual(point['camera'], self.trace['map']['camera'])
            self.assertEqual(native['modal_state'], int(point['view'] != 'map'))

    def test_solo_and_group_choices_have_distinct_titles_and_both_marker_frames(self):
        pairs = (
            ('destination-dist', 'SELECT DESTINATION'),
            ('group-destination', 'SELECT GROUP DESTINATION'),
        )
        for name, title in pairs:
            with self.subTest(name=name):
                paint = self.trace[name]['paint']
                self.assertEqual(paint['frame_bounds'], [126, 87, 674, 386])
                self.assertEqual(paint['title']['label'], title)
                row, = paint['rows']
                self.assertEqual((row['label'], row['tile_xy'], row['selected']),
                                 ("GAIA'S LANDING", [19, 67], True))
                self.assertEqual(row['annotation']['label'], 'DISTANCE: 0')
                self.assertEqual(paint['minimap_preview']['bounds'], [620, 465, 748, 528])
                self.assertEqual([entry['bounds'] for entry in paint['minimap_preview']['marker_frames']],
                                 [[675, 478, 698, 500], [678, 482, 695, 498]])
                self.assertEqual(set(paint['buttons']), {'sort-name', 'sort-size', 'sort-distance', 'ok', 'cancel'})

    def test_sort_controls_change_its_annotation_and_cancel_preserves_the_world(self):
        initial = self.trace['map']['native']
        for phase, annotation in (('destination-name', 'DISTANCE: 0'), ('destination-size', 'DISTANCE: 0, SIZE: 1'),
                                  ('destination-back-dist', 'DISTANCE: 0')):
            point = self.trace[phase]
            self.assertEqual(point['paint']['rows'][0]['annotation']['label'], annotation)
            self.assertIsNone(point['paint']['minimap_preview'])
            self.assertEqual(dict(point['native'], modal_state=0), initial)
        for phase in ('destination-cancel', 'group-cancel'):
            self.assertEqual(self.trace[phase]['input_viewport_point'], [596, 162])
            self.assertEqual(self.trace[phase]['native'], initial)
            self.assertEqual(self.trace[phase]['paint']['home_status']['label'], 'INDEPENDENT')

    def test_home_assignment_changes_the_bound_actor_and_ctrl_h_returns_it(self):
        independent = self.trace['map']
        self.assertEqual(independent['paint']['home_status']['label'], 'INDEPENDENT')
        assigned = self.trace['set-home']
        expected = deepcopy(independent['native'])
        expected['world']['units'][0]['home_base_id'] = 0
        self.assertEqual(assigned['native'], expected)
        self.assertEqual(assigned['input_viewport_point'], [614, 430])
        for phase, turn, position, credits in (
            ('set-home', 1, [19, 67], 11),
            ('outbound', 2, [21, 67], 12),
            ('return-home', 3, [19, 67], 13),
        ):
            point = self.trace[phase]
            state = point['native']
            scout, = [row for row in state['world']['units'] if row['runtime_id'] == 0]
            self.assertEqual([scout['x'], scout['y']], position)
            self.assertEqual((scout['prototype_id'], scout['home_base_id'], scout['movement_spent']), (2, 0, 0))
            self.assertEqual((state['world']['turn'], state['energy']['1']), (turn, credits))
            self.assertEqual(point['paint']['home_status'],
                             {'label': "GAIA'S LANDING", 'bounds': [14, 504, 84, 516]})
        self.assertEqual(self.case['input']['steps'][-1]['key'], 'ctrl+h')

    def test_destination_elements_and_actor_locations_are_indexable(self):
        locations = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertIn(('rectangle', ('trace', 12, 'paint', 'minimap_preview', 'marker_frames', 0, 'bounds'),
                       'Destination marker', 'group-destination', VIEWPORT_SPACE, [675, 478, 698, 500]), locations)
        for _, _, _, phase, space, (left, top, right, bottom) in (row for row in locations if row[0] == 'rectangle'):
            self.assertIn(phase, self.trace)
            self.assertEqual(space, VIEWPORT_SPACE)
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)
        self.assertTrue(any(space == MAP_TILE and phase == 'outbound' and value == [21, 67]
                            and path[-2] == 'units'
                            for kind, path, _, phase, space, value in locations if kind == 'point'))


if __name__ == '__main__':
    unittest.main()
