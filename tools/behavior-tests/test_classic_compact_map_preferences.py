"""Check Classic compact warning pages and the original map caption lifecycle."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, ORIGINALS, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / 'ui'
CASE = UI / 'cases/classic-compact-map-preferences.json'
OBSERVATION = UI / 'observations/smac-gog-2.0-classic-compact-map-preferences.json'


class OriginalClassicCompactMapPreferencesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASE)
        cls.case, = suite['cases']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[cls.case['id']]
        cls.trace = {point['id']: point for point in cls.output['trace']}

    def test_two_original_classic_sessions_guard_the_full_world_and_camera(self):
        ref = self.record['reference']
        self.assertEqual(ORIGINALS[ref['executable_sha256']], 'classic')
        self.assertEqual((ref['engine_version'], ref['contract']), ('wine-11.20', self.case['algorithm']))
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((self.output['space'], self.output['size']), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(list(self.trace), [step['id'] for step in self.case['input']['steps']])
        self.assertEqual(len(self.trace), 13)
        self.assertTrue(self.output['source']['bytes_preserved'])
        opening = self.trace['map']
        self.assertEqual(tuple(len(opening['world'][key]) for key in ('players', 'bases', 'units')), (7, 6, 9))
        self.assertEqual(opening['camera']['target_tile_xy'], [28, 22])
        for phase in self.trace.values():
            self.assertEqual((phase['world'], phase['camera']), (opening['world'], opening['camera']))

    def test_original_warning_pages_have_all_rows_and_real_more_and_back(self):
        first = self.trace['warning-open']['paint']
        extra = self.trace['warning-more']['paint']
        self.assertEqual(first['frame_bounds'], [73, 0, 773, 386])
        self.assertEqual((len(first['rows']), len(extra['rows'])), (13, 4))
        self.assertEqual((list(first['page_switch']), list(extra['page_switch'])), (['MORE'], ['BACK']))
        self.assertEqual(first, self.trace['warning-back']['paint'])
        self.assertEqual([row['label'] for row in extra['rows']],
                         ['STOP FOR STARVATION.', 'STOP FOR MINERAL SHORTAGES.', 'STOP FOR ENERGY SHORTAGES.',
                          'STOP FOR RANDOM EVENTS.'])
        self.assertEqual(self.trace['warning-more']['input_viewport_point'], [413, 370])
        self.assertEqual(self.trace['warning-back']['input_viewport_point'], [413, 370])

    def test_checkbox_drafts_cancel_commit_and_reopen(self):
        for name, names in (
            ('map-options', True), ('draft-off', False), ('reopen', True),
            ('draft-off-again', False), ('reopen-off', False), ('draft-on', True),
        ):
            settings = {row['label']: row for row in self.trace[name]['paint']['rows']}
            self.assertEqual(len(settings), 8)
            self.assertEqual(settings['SHOW BASE NAMES.']['checked'], names)
            expected_bounds = [306, 109, 324, 127] if names else [307, 110, 323, 126]
            self.assertEqual(settings['SHOW BASE NAMES.']['checkbox_bounds'], expected_bounds)
            self.assertTrue(settings['SHOW PRODUCTION WITH BASE NAMES.']['checked'])
        self.assertEqual(self.trace['cancel']['input_viewport_point'], [190, 321])
        self.assertEqual(self.trace['commit-off']['input_viewport_point'], [190, 297])

    def test_actual_three_city_names_and_two_project_captions_disappear_and_return(self):
        original = self.trace['map']['paint']['cities']
        self.assertEqual(original, self.trace['cancel']['paint']['cities'])
        self.assertEqual(original, self.trace['commit-on']['paint']['cities'])
        off = self.trace['commit-off']['paint']['cities']
        self.assertEqual(off, [dict(city, title=None, project=None) for city in original])
        self.assertEqual([(city['label'], city['tile_xy'], city['title']['bounds']) for city in original], [
            ('Bunker 118', [30, 20], [498, 183, 559, 192]),
            ('Ironholm', [23, 21], [169, 211, 216, 220]),
            ('Sparta Command', [22, 26], [97, 331, 193, 342]),
        ])
        self.assertEqual([city['project']['bounds'] for city in original if city['project']],
                         [[478, 197, 577, 208], [142, 225, 241, 236]])

    def test_index_keeps_ui_and_native_city_locations_at_the_observed_phases(self):
        data = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertIn(('point', ('trace', 9, 'paint', 'cities', 0, 'tile_xy'),
                       'Bunker 118', 'commit-off', MAP_TILE, [30, 20]), data)
        self.assertIn(('rectangle', ('trace', 12, 'paint', 'cities', 0, 'title', 'bounds'),
                       'BUNKER 118', 'commit-on', VIEWPORT_SPACE, [498, 183, 559, 192]), data)
        for kind, _, _, phase, space, rect in data:
            if kind == 'rectangle':
                self.assertIn(phase, self.trace)
                self.assertEqual(space, VIEWPORT_SPACE)
                left, top, right, bottom = rect
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)


if __name__ == '__main__':
    unittest.main()
