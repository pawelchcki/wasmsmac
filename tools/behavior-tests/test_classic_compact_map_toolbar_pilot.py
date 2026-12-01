"""Asset-free checks for the original Classic compact toolbar pilot."""

import os
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

from compare import read_json, validate_observations
from protocol import ProtocolError, probe_request

with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': '/nonexistent'}):
    from ui import classic_compact_map_toolbar_pilot_original as pilot


class ClassicCompactMapToolbarPilotTests(unittest.TestCase):
    def setUp(self):
        spec = probe_request(read_json(pilot.CASES))['cases'][0]['input']
        frozen, = validate_observations(read_json(pilot.minimap.OPENING),
                                        read_json(pilot.CAMERA.CASES)).values()
        self.assertEqual(spec['controls'], ['globe', 'map-display'])
        self.assertEqual(spec['viewport'], frozen['size'])
        self.assertEqual(spec['source_case'], frozen['source']['case'])
        self.assertEqual(spec['source_checkpoints'], frozen['source']['save_checkpoints'])
        self.expected = {item['id']: item['bounds'] for item in frozen['trace'][0]['paint']['elements']
                         if item['id'] in spec['controls']}
        self.frame = Image.new('RGB', (800, 600))

    def test_exact_live_toolbar_clicks_are_outside_minimap_surface(self):
        draw = ImageDraw.Draw(self.frame)
        draw.rectangle((680, 558, 733, 589), fill=pilot.CLASSIC.controls.TEXT)
        draw.rectangle((736, 559, 789, 589), fill=pilot.CLASSIC.controls.DARK_TEXT)
        for control, point in (('globe', [707, 574]), ('map-display', [763, 574])):
            event = pilot.measured_click(self.frame, self.expected, self.expected, control)
            self.assertEqual(event['point'], point)
            self.assertGreater(point[1], pilot.SURFACE[3])
        draw.rectangle((736, 559, 789, 589), fill=(0, 0, 0))
        with self.assertRaises(ProtocolError):
            pilot.measured_click(self.frame, self.expected, self.expected, 'globe')

    def test_no_change_and_unqualified_surface_preserve_actual_paint_bounds(self):
        after = self.frame.copy()
        summary = pilot.post_paint(self.frame, after)
        self.assertEqual(summary['paint_comparison'], 'no-painted-change-measured')
        self.assertTrue(all(bounds is None for bounds in summary['changed_pixel_bounds'].values()))
        draw = ImageDraw.Draw(after)
        draw.rectangle((560, 440, 590, 450), fill=pilot.minimap.LAND)
        draw.rectangle((4, 20, 6, 25), fill=(0, 1, 0))
        summary = pilot.post_paint(self.frame, after)
        self.assertEqual(summary['paint_comparison'], 'changed-pixels-measured')
        self.assertEqual(summary['changed_pixel_bounds'], {
            'upper-map': [4, 20, 7, 26], 'lower-left': None, 'lower-right': [560, 440, 591, 451],
        })
        self.assertEqual(summary['lower_pane_paint']['land_bounds'], [560, 440, 591, 451])
        self.assertIsNone(summary['lower_pane_paint']['water_bounds'])
        self.assertEqual(summary['surface_identity'], 'unqualified')

    def test_exact_projection_keeps_only_scoped_paint_and_all_native_fields(self):
        def measured(upper, lower_left, lower_right):
            return {'camera': {'target_tile_xy': [28, 22]}, 'world': {'players': list(range(1, 8))},
                    'terrain_cell_count': 1152, 'fixture_bytes_preserved': True,
                    'paint': {'changed_pixel_bounds': {'upper-map': upper, 'lower-left': lower_left,
                                                       'lower-right': lower_right},
                              'paint_comparison': 'changed-pixels-measured',
                              'lower_pane_paint': {'land_bounds': [651, 468, 707, 501]},
                              'toolbar_glyph_bounds': self.expected, 'surface_identity': 'unqualified'}}

        variant = [399, 151, 421, 180]
        for upper_a, upper_b, lower_right in (
            (None, variant, [674, 544, 739, 558]),
            (variant, None, [556, 433, 795, 590]),
        ):
            first = measured(upper_a, [274, 422, 368, 477], lower_right)
            second = measured(upper_b, [274, 422, 361, 453], lower_right)
            projected = pilot.exact_result(first)
            self.assertEqual(projected, pilot.exact_result(second))
            self.assertEqual(projected, pilot.exact_result(measured(None, None, lower_right)))
            self.assertEqual(projected, {**first, 'paint': {
                'changed_pixel_bounds': {'lower-right': lower_right},
                'lower_pane_paint': first['paint']['lower_pane_paint'],
                'toolbar_glyph_bounds': self.expected, 'surface_identity': 'unqualified',
            }})
            self.assertEqual(first['paint']['changed_pixel_bounds']['upper-map'], upper_a)
            self.assertEqual(first['paint']['changed_pixel_bounds']['lower-left'], [274, 422, 368, 477])
            self.assertEqual(second['paint']['changed_pixel_bounds']['upper-map'], upper_b)
            self.assertEqual(second['paint']['changed_pixel_bounds']['lower-left'], [274, 422, 361, 453])
            self.assertNotEqual(projected, pilot.exact_result(measured(upper_a, None, None)))
