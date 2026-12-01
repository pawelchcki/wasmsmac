"""Asset-free checks for the original Classic compact I and M pilot."""

import os
from pathlib import Path
import unittest
from unittest.mock import patch

from compare import read_json, validate_observations
from protocol import ProtocolError

ROOT = Path(__file__).resolve().parent
with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': os.environ.get(
        'SMAC_UI_WINDOWS_PYTHON_ROOT', str(ROOT))}):
    from ui import classic_compact_map_messages_pilot_original as pilot


class ClassicCompactMapMessagesPilotTests(unittest.TestCase):
    def test_exact_frozen_build_and_control_witness(self):
        case, = pilot.read_json(pilot.CASES)['cases']
        _, _, source, rng, prefix, controls = pilot.boundary(case['input'])
        self.assertEqual(source['cache_checkpoints'], 12)
        self.assertEqual(rng['readback'], {'crt': 1, 'game': 1})
        self.assertEqual(len(prefix), 8)
        world = prefix[-1]['world']
        self.assertEqual(tuple(len(world[key]) for key in ('players', 'bases', 'units')), (7, 6, 10))
        self.assertEqual(prefix[-1]['locations']['tile_xy'], [30, 20])
        self.assertEqual(controls, {'M': [511, 418, 531, 438], 'I': [511, 486, 531, 506]})
        with self.assertRaises(ProtocolError):
            pilot.boundary(dict(case['input'], build_checkpoint='unknown'))

    def test_live_faces_must_match_frozen_compact_controls(self):
        expected = {'M': [511, 418, 531, 438], 'I': [511, 486, 531, 506]}
        with patch.object(pilot.build.hud, 'bounds', side_effect=list(expected.values())):
            self.assertEqual(pilot.button_faces(None, expected)['M']['bounds'], expected['M'])
        with patch.object(pilot.build.hud, 'bounds', return_value=[510, 418, 531, 438]):
            with self.assertRaises(pilot.VisionError):
                pilot.button_faces(None, expected)

    def test_unknown_text_preserves_measured_band_without_inventing_label(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest('Synthetic framebuffer test needs Pillow')
        image = Image.new('RGB', (800, 600))
        color = (60, 148, 124)
        draw = ImageDraw.Draw(image)
        draw.rectangle((293, 420, 491, 428), fill=color)
        draw.rectangle((293, 435, 325, 443), fill=color)
        with patch.object(pilot.compact, 'text', side_effect=[
                {'label': 'SYNTHETIC'}, pilot.VisionError('unreadable')]):
            rows = pilot.lines(image, None, (269, 415, 500, 508), {color})
        self.assertEqual([row['bounds'] for row in rows], [[293, 420, 492, 429], [293, 435, 326, 444]])
        self.assertIsNone(rows[1]['label'])

    def test_popup_requires_three_exact_captions_and_containing_face_paint(self):
        rows = [{'label': 'ZOOM TO MESSAGE', 'bounds': [413, 429, 513, 440]},
                {'label': 'ERASE MESSAGE', 'bounds': [413, 457, 500, 466]},
                {'label': 'ZOOM AND ERASE', 'bounds': [413, 483, 504, 493]}]
        with patch.object(pilot, 'lines', return_value=rows), \
                patch.object(pilot.witness.popup, 'bounds', side_effect=[[402, 425, 525, 445], [402, 451, 525, 472], [402, 479, 525, 499]]):
            self.assertEqual(pilot.popup_witness(None, None)['sampled_popup_bounds'], [402, 425, 525, 499])
        with patch.object(pilot, 'lines', return_value=[rows[0], rows[2]]):
            with self.assertRaises(pilot.VisionError):
                pilot.popup_witness(None, None)

    def test_dismissal_rejects_remaining_popup_even_when_ocr_is_unavailable(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest('Synthetic framebuffer test needs Pillow')
        image = Image.new('RGB', (800, 600))
        color = next(iter(pilot.witness.CHOICE_COLOR))
        image.putpixel((410, 430), color)
        popup = {'rows': [{'bounds': [410, 430, 412, 431],
                           'glyph_sha256': pilot.sha256(bytes([1, 0])).hexdigest()}]}
        with patch.object(pilot, 'popup_rows', return_value=[]) as rows:
            with self.assertRaisesRegex(pilot.VisionError, 'glyph paint remains'):
                pilot.require_dismissed(image, None, popup)
            image.putpixel((410, 430), (0, 0, 0))
            pilot.require_dismissed(image, None, popup)
            rows.return_value = [{'label': 'ERASE MESSAGE'}]
            with self.assertRaisesRegex(pilot.VisionError, 'popup remains'):
                pilot.require_dismissed(image, None, popup)

    def test_m_tooltip_requires_exact_measured_text_frame_and_glyph(self):
        root = {'label': 'SHOW EVENTS WHICH HAVE OCCURRED THIS TURN', 'bounds': [402, 404, 640, 418]}
        glyph = {'bounds': [406, 407, 636, 416]}
        with patch.object(pilot, 'hud_tooltips', return_value=[(402, 404, 640, 418)]) as frames, \
                patch.object(pilot.tips, 'tooltip_elements', return_value=[root, glyph]):
            self.assertEqual(pilot.verified_m_tooltip(None, None, None, required=True)['glyph_bounds'], glyph['bounds'])
            glyph['bounds'] = [405, 407, 636, 416]
            with self.assertRaises(pilot.VisionError):
                pilot.verified_m_tooltip(None, None, None)
            frames.return_value = []
            self.assertIsNone(pilot.verified_m_tooltip(None, None, None))
            with self.assertRaises(pilot.VisionError):
                pilot.verified_m_tooltip(None, None, None, required=True)

    def test_turn_label_checks_visible_pixels_without_repainting_covered_part(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest('Synthetic framebuffer test needs Pillow')
        baseline = Image.new('RGB', (800, 600))
        color = pilot.build.hud.ORANGE_TEXT
        baseline.putpixel((625, 411), color)
        baseline.putpixel((651, 411), color)
        image = baseline.copy()
        image.putpixel((625, 411), (255, 255, 255))
        bounds = [620, 407, 680, 421]
        obstruction = [402, 404, 640, 418]
        observed = pilot.exposed_turn_label(image, baseline, bounds, obstruction)
        self.assertEqual(observed['visible_glyph_bounds'], [651, 411, 652, 412])
        self.assertEqual(image.getpixel((625, 411)), (255, 255, 255))
        image.putpixel((651, 411), (0, 0, 0))
        with self.assertRaises(pilot.VisionError):
            pilot.exposed_turn_label(image, baseline, bounds, obstruction)

    def test_pointer_parking_uses_verified_original_driver_position(self):
        with patch.object(pilot.tips, 'move') as move, \
                patch.object(pilot.tips, 'input_position', return_value=[10, 10]) as read_position:
            pilot.park_pointer(None)
            move.assert_called_once_with(None, [10, 10])
            read_position.return_value = [521, 428]
            with self.assertRaises(ProtocolError):
                pilot.park_pointer(None)


class ClassicCompactMapMessageObservationTest(unittest.TestCase):
    def test_exact_original_switch_tooltip_and_popup_dismissal(self):
        root = Path(__file__).parent / 'ui'
        suite = read_json(root / 'cases/classic-compact-map-messages-pilot.json')
        record = read_json(root / 'observations/smac-gog-classic-compact-map-messages.json')
        case, = suite['cases']
        output = validate_observations(record, suite)[case['id']]
        self.assertEqual((record['repeat'], output['stop_reason']), (2, 'popup_opened_and_dismissed'))
        points = {row['id']: row for row in output['trace']}
        before, info, message, popup, dismissed = points.values()
        for row in (info, message, popup, dismissed):
            self.assertEqual((row['world'], row['camera'], row['tiles']),
                             (before['world'], before['camera'], before['tiles']))
        self.assertEqual((info['input_viewport_point'], message['input_viewport_point']), ([521, 496], [521, 428]))
        self.assertIsNone(info['paint']['build_lines'])
        self.assertEqual(before['paint']['build_lines'], message['paint']['build_lines'])
        self.assertEqual(dismissed['paint']['build_lines'], message['paint']['build_lines'])
        for row in (message, dismissed):
            self.assertEqual(row['paint']['tooltip'], {'bounds': [402, 404, 640, 418],
                'glyph_bounds': [406, 407, 636, 416], 'label': 'SHOW EVENTS WHICH HAVE OCCURRED THIS TURN'})
            self.assertEqual(row['paint']['qualified_turn_label']['qualification'], 'tooltip-obstructed')
        self.assertEqual([r['label'] for r in popup['paint']['rows']],
                         ['ZOOM TO MESSAGE', 'ERASE MESSAGE', 'ZOOM AND ERASE'])
