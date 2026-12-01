"""Asset-free checks for the Classic compact landmark Confirm pilot."""

from copy import deepcopy
import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from compare import read_json, validate_observations
from protocol import ProtocolError

with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': os.environ.get(
        'SMAC_UI_WINDOWS_PYTHON_ROOT', str(Path(__file__).parent))}):
    from ui import classic_compact_name_landmark_confirm_pilot_original as pilot


class NameLandmarkConfirmPilotTests(unittest.TestCase):
    def test_exact_fresh_original_name_and_readback_at_same_tile(self):
        path = (Path(__file__).with_name('ui') / 'observations/smac-gog-classic-compact-name-landmark-confirm.json')
        suite = read_json(pilot.CASES)
        record = read_json(path)
        self.assertEqual(record['repeat'], 2)
        output, = validate_observations(record, suite).values()
        self.assertEqual(output['accepted_prefix_sha256'], suite['cases'][0]['input']['prefix_sha256'])
        self.assertEqual((output['size'], output['space']), ([800, 600], 'viewport-pixels-top-left'))
        trace = {row['id']: row for row in output['trace']}
        self.assertEqual(len(trace), 13)
        self.assertEqual(trace['blank-field']['paint']['field'], {'state': 'blank'})
        draft = trace['typed-draft']['paint']['field']
        selected = trace['retained-name']['paint']['field']
        self.assertEqual((draft['state'], selected['state']), ('draft', 'selected'))
        self.assertEqual(draft['text'], {'label': 'BLUE REEF', 'bounds': [227, 129, 299, 140]})
        self.assertEqual(selected['text'], draft['text'])
        confirm, cancelled = (trace[key] for key in ('confirmed-map', 'reopen-cancelled'))
        marker = {'label': 'BLUE REEF', 'bounds': [399, 235, 466, 244]}
        self.assertEqual(confirm['paint']['marker'], marker)
        self.assertEqual(cancelled['paint']['marker'], marker)
        self.assertEqual(confirm['input_viewport_point'], [288, 169])
        self.assertEqual(confirm['camera']['target_tile_xy'], [32, 20])
        for field in ('world', 'terrain', 'camera'):
            self.assertEqual(confirm[field], cancelled[field])

    def test_exact_archive_digest_is_checked_before_protocol_parse(self):
        path = Mock()
        path.read_bytes.return_value = b'wrong record'
        case, = pilot.read_json(pilot.CASES)['cases']
        with patch.object(pilot, 'read_json') as parse:
            with self.assertRaisesRegex(ProtocolError, 'exact accepted Cancel archive'):
                pilot.accepted_prefix(path, case['input']['prefix_sha256'])
            parse.assert_not_called()

    def test_measured_prefix_rejects_changed_frame_world_camera_or_terrain(self):
        expected = {'paint': {'field_frame_bounds': [10, 20, 200, 30]}, 'world': {'unit': 1},
                    'camera': {'target_tile_xy': [32, 20]}, 'terrain': {'tile_count': 1152}}
        pilot.verify_prefix(deepcopy(expected), expected)
        for field in expected:
            changed = deepcopy(expected)
            changed[field] = {}
            with self.subTest(field=field), self.assertRaises(pilot.VisionError):
                pilot.verify_prefix(changed, expected)

    def test_live_field_distinguishes_blank_draft_and_selected_readback(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest('Synthetic framebuffer test needs Pillow')
        image = Image.new('RGB', (800, 600), (11, 12, 13))
        draw = ImageDraw.Draw(image)
        draw.line((310, 127, 310, 142), fill=pilot.compact.DRAFT)
        self.assertEqual(pilot.field_value(image, None, None), {'state': 'blank'})
        draw.rectangle((227, 130, 300, 137), fill=pilot.compact.DRAFT)
        with self.assertRaises(pilot.VisionError):
            pilot.field_value(image, None, None)
        with patch.object(pilot.compact.SETUP, 'text', return_value={'label': 'BLUE REEF'}) as text:
            self.assertEqual(pilot.field_value(image, None, 'BLUE REEF')['state'], 'draft')
            self.assertEqual(text.call_args.args[2], (224, 129, 310, 140))
        draw.rectangle((225, 126, 313, 143), fill=pilot.compact.SELECTION)
        draw.rectangle((227, 130, 300, 137), fill=(0, 0, 0))
        with patch.object(pilot.compact.SETUP, 'text', return_value={'label': 'BLUE REEF'}) as text:
            self.assertEqual(pilot.field_value(image, None, 'BLUE REEF')['state'], 'selected')
            self.assertEqual(text.call_args.args[3], {(0, 0, 0)})

    def test_marker_reader_requires_a_unique_new_glyph_band(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest('Synthetic framebuffer test needs Pillow')
        before = Image.new('RGB', (800, 600))
        ImageDraw.Draw(before).rectangle((390, 202, 410, 210), fill=pilot.WHITE)
        current = before.copy()
        draw = ImageDraw.Draw(current)

        def text(image, _ocr, region, _colors, expected):
            self.assertEqual(image.getpixel((398, 205)), (0, 0, 0))
            return {'label': expected, 'bounds': list(region)}

        with patch.object(pilot.compact.SETUP, 'text', side_effect=text):
            with self.assertRaises(pilot.VisionError):
                pilot.marker_paint(current, before, None, 'BLUE REEF')
            draw.rectangle((390, 235, 460, 243), fill=pilot.WHITE)
            self.assertEqual(pilot.marker_paint(current, before, None, 'BLUE REEF')['bounds'][1], 235)
            draw.rectangle((390, 260, 460, 268), fill=pilot.WHITE)
            with self.assertRaises(pilot.VisionError):
                pilot.marker_paint(current, before, None, 'BLUE REEF')
