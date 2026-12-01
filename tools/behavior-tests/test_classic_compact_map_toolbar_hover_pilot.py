"""Asset-free checks for guarded toolbar hover and departure evidence."""

import os
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

from compare import read_json, validate_observations
from protocol import ProtocolError, probe_request
from ui.vision import VisionError

with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': '/nonexistent'}):
    from ui import classic_compact_map_toolbar_hover_pilot_original as pilot


class ClassicCompactMapToolbarHoverPilotTests(unittest.TestCase):
    def setUp(self):
        self.baseline = Image.new('RGB', (800, 600))
        self.tip = self.baseline.copy()
        draw = ImageDraw.Draw(self.tip)
        draw.rectangle((674, 544, 739, 557), outline=pilot.tips.WHITE)
        draw.rectangle((679, 548, 689, 552), fill=pilot.tips.WHITE)
        self.frame = (674, 544, 740, 558)

    def test_hover_uses_accepted_exact_points_and_pointer_only(self):
        spec = probe_request(read_json(pilot.CASES))['cases'][0]['input']
        accepted, = validate_observations(read_json(pilot.CLICK_ARCHIVE),
                                          read_json(pilot.toolbar.CASES)).values()
        self.assertEqual(spec['viewport'], accepted['size'])
        self.assertEqual(spec['source_case'], accepted['source']['case'])
        self.assertEqual(spec['source_checkpoints'], accepted['source']['save_checkpoints'])
        self.assertEqual(spec['neutral_pointer'], [10, 10])
        draw = ImageDraw.Draw(self.baseline)
        draw.rectangle((680, 558, 733, 589), fill=pilot.CLASSIC.controls.TEXT)
        draw.rectangle((736, 559, 789, 589), fill=pilot.CLASSIC.controls.DARK_TEXT)
        for key, point in (('globe', [707, 574]), ('map-display', [763, 574])):
            branch = accepted['branches'][key]
            with patch.object(pilot.tips, 'move') as move, patch.object(
                    pilot.tips, 'input_position', return_value=point):
                event = pilot.move_over('driver', self.baseline, branch, key)
                move.assert_called_once_with('driver', point)
            self.assertEqual(event['kind'], 'pointer-move')
            self.assertEqual(event['point'], point)
        with patch.object(pilot.tips, 'move'), patch.object(
                pilot.tips, 'input_position', return_value=[707, 574]):
            with self.assertRaises(ProtocolError):
                pilot.move_verified('driver', [10, 10])

    def test_supported_frame_must_repeat_with_stable_ink(self):
        frames = pilot.candidates(self.tip, self.baseline)
        self.assertEqual(frames, [self.frame])
        samples = [(self.tip, frames)] * 2
        with patch.object(pilot.tips, 'tooltip_elements', side_effect=VisionError('uncertain')):
            result = pilot.summarize(samples, self.baseline, None, 'globe')
        self.assertEqual(result, {'status': 'stable-frame-observed', 'tooltip': {
            'bounds': list(self.frame), 'text_status': 'unresolved', 'label': None,
            'glyph_bounds': [[679, 548, 690, 553]],
        }})
        with patch.object(pilot.tips, 'tooltip_elements', return_value=[
                {'bounds': list(self.frame), 'label': 'SYNTHETIC NOTE'},
                {'bounds': [679, 548, 690, 553]}]):
            result = pilot.summarize(samples, self.baseline, None, 'globe')
        self.assertEqual(result['tooltip']['label'], 'SYNTHETIC NOTE')
        self.assertEqual(result['tooltip']['text_status'], 'ocr-consensus')
        with patch.object(pilot, 'describe', return_value=result['tooltip']):
            retained = pilot.summarize(samples, self.baseline, None, 'globe', result['tooltip'])
        self.assertEqual(retained['status'], 'frame-remains-at-hover-bounds')

    def test_distinguishes_no_observation_transience_and_restoration(self):
        clear = (self.baseline, [])
        shown = (self.tip, [self.frame])
        old = {'bounds': list(self.frame)}
        self.assertEqual(pilot.summarize([clear, clear], self.baseline, None, 'globe')['status'],
                         'no-supported-frame-observed')
        self.assertEqual(pilot.summarize([shown, clear], self.baseline, None, 'globe')['status'],
                         'transient-or-ambiguous-frame-observations')
        self.assertEqual(pilot.summarize([shown, clear, clear], self.baseline, None, 'globe', old)
                         ['status'], 'hover-frame-cleared-and-paint-restored')
        changed = self.baseline.copy()
        changed.putpixel((679, 548), (100, 100, 100))
        self.assertEqual(pilot.summarize([(changed, [])] * 2, self.baseline, None, 'globe', old)
                         ['status'], 'no-supported-frame-at-departure-paint-unresolved')
