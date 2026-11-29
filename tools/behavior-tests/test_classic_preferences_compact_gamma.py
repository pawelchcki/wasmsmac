"""Check original compact Classic Preferences and actual Gamma reopen values."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import ORIGINALS, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / 'ui'
CASE = UI / 'cases/classic-preferences-compact-gamma.json'
OBSERVATION = UI / 'observations/smac-gog-2.0-classic-preferences-compact-gamma.json'


class OriginalClassicCompactGammaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASE)
        cls.case, = suite['cases']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[cls.case['id']]
        cls.trace = {point['id']: point for point in cls.output['trace']}

    def test_two_original_sessions_preserve_the_saved_world_at_all_21_steps(self):
        reference = self.record['reference']
        self.assertEqual(ORIGINALS[reference['executable_sha256']], 'classic')
        self.assertEqual((reference['engine_version'], reference['contract']),
                         ('wine-11.20', self.case['algorithm']))
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((self.output['space'], self.output['size']), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(len(self.trace), 21)
        self.assertEqual(list(self.trace), [step['id'] for step in self.case['input']['steps']])
        self.assertTrue(self.output['source']['bytes_preserved'])
        world = self.trace['map']['world']
        self.assertEqual(tuple(len(world[group]) for group in ('players', 'bases', 'units')), (7, 6, 9))
        self.assertTrue(all(point['world'] == world for point in self.trace.values()))
        self.assertEqual(self.trace['pref-close']['view'], 'map')

    def test_compact_preferences_measure_four_tabs_and_volume_controls(self):
        phases = (('basic', 'PREFERENCES', 8), ('advanced', 'ADV. PREFERENCES', 12),
                  ('automation', 'AUTOMATION PREFERENCES', 14),
                  ('audio', 'AUDIO/VISUAL PREFERENCES', 8))
        for phase, selected, count in phases:
            paint = self.trace[phase]['paint']
            self.assertEqual(paint['frame_bounds'], [73, 0, 773, 386])
            self.assertEqual(paint['selected_tab'], selected)
            self.assertEqual([name for name, button in paint['controls'].items() if button['highlighted']], [selected])
            self.assertEqual((len(paint['controls']), len(paint['rows'])), (10, count))
            self.assertTrue(all(row['label_bounds'] and row['checkbox_bounds'] for row in paint['rows']))
        buttons = self.trace['audio']['paint']['volumes']
        self.assertEqual(set(buttons), {'MAIN ON', 'VOICE ON', 'SFX ON', 'MUSIC ON'})
        for button in buttons.values():
            self.assertTrue(all(button[field] for field in ('thumb', 'track', 'left_arrow', 'right_arrow')))

    def test_gamma_values_and_original_gradient_and_thumb_positions(self):
        phases = (
            ('gamma-opening', '1.000000', [2, 48, 98, 148, 213, 233], [347, 325, 368, 345]),
            ('draft-raised', '1.010000', [2, 48, 99, 149, 214, 234], [347, 325, 368, 345]),
            ('cancel-reopen', '1.000000', [2, 48, 98, 148, 213, 233], [347, 325, 368, 345]),
            ('single-reopen', '1.000000', [2, 48, 98, 148, 213, 233], [347, 325, 368, 345]),
            ('draft-twice', '1.020000', [2, 49, 100, 149, 214, 234], [348, 325, 369, 345]),
            ('committed-reopen', '1.010000', [2, 48, 99, 149, 214, 234], [347, 325, 368, 345]),
            ('lower-reopen', '1.000000', [2, 48, 98, 148, 213, 233], [347, 325, 368, 345]),
        )
        for name, expected, grays, thumb in phases:
            with self.subTest(name=name):
                paint = self.trace[name]['paint']
                self.assertEqual(paint['value'], {'label': expected, 'bounds': [371, 260, 429, 270]})
                self.assertEqual(paint['preview_bounds'], [282, 284, 518, 317])
                self.assertEqual([sample['gray'] for sample in paint['samples']], grays)
                self.assertEqual(paint['slider']['thumb'], thumb)
                self.assertEqual(paint['slider']['right-arrow']['bounds'], [497, 326, 515, 344])

    def test_ok_applies_display_rgb_before_the_dialog_reopens(self):
        base = self.trace['audio']['paint']['raw_palette']
        self.assertEqual(self.trace['cancel-raised']['paint']['raw_palette'], base)
        self.assertEqual(self.trace['lower-ok']['paint']['raw_palette'], base)
        for phase, frame, glyph, track in (
            ('single-ok', [74, 109, 62], [121, 165, 213], [17, 50, 80]),
            ('commit-raised', [75, 110, 62], [122, 165, 213], [17, 51, 81]),
        ):
            raw = self.trace[phase]['paint']['raw_palette']
            self.assertEqual([raw[key]['rgb'] for key in ('frame', 'checkbox-label', 'volume-arrow')],
                             [frame, glyph, track])
            self.assertEqual(raw['frame']['sample_viewport_point'], [73, 2])
            self.assertEqual(self.trace[phase]['input_viewport_point'], [340, 361])

    def test_index_includes_gradient_palette_and_control_measurements(self):
        entries = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertIn(('point', ('trace', 14, 'paint', 'raw_palette', 'frame', 'sample_viewport_point'),
                       'frame', 'commit-raised', VIEWPORT_SPACE, [73, 2]), entries)
        self.assertIn(('rectangle', ('trace', 13, 'paint', 'preview_bounds'), 'draft-twice',
                       'draft-twice', VIEWPORT_SPACE, [282, 284, 518, 317]), entries)
        for kind, _, _, phase, space, bounds in entries:
            if kind != 'rectangle':
                continue
            self.assertIn(phase, self.trace)
            self.assertEqual(space, VIEWPORT_SPACE)
            left, top, right, bottom = bounds
            self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600)


if __name__ == '__main__':
    unittest.main()
