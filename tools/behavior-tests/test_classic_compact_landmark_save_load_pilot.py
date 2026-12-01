"""Asset-free checks for Classic landmark save and fresh load safety."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from compare import validate_observations
from protocol import ProtocolError

ROOT = Path(__file__).resolve().parent
with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': os.environ.get(
        'SMAC_UI_WINDOWS_PYTHON_ROOT', str(ROOT))}):
    from ui import classic_compact_landmark_save_load_pilot_original as pilot


def draw_private_filename(draw, blue):
    # Synthetic pixels encode the reported strokes, not an original image.
    draw.line((255, 300, 255, 308), fill=blue)
    draw.line((256, 308, 260, 308), fill=blue)
    draw.point([(262, 302), (262, 308)], fill=blue)
    draw.line((264, 300, 264, 301), fill=blue)
    draw.line((265, 302, 265, 306), fill=blue)
    draw.line((266, 307, 266, 308), fill=blue)
    for x in range(268, 324, 5):
        draw.line((x, 300, x, 308), fill=blue)


class LandmarkSaveLoadPilotTests(unittest.TestCase):
    def test_exact_absolute_wine_path_and_mount_are_required(self):
        # Keep synthetic files inside the checkout.
        with TemporaryDirectory(dir=ROOT) as folder:
            owned = Path(folder)
            saves = owned / 'game' / 'saves'
            saves.mkdir(parents=True)
            prefix = owned / 'prefix'
            (prefix / 'dosdevices').mkdir(parents=True)
            driver = SimpleNamespace(work=owned, executable=saves.parent / 'terran.exe',
                                     env={'WINEPREFIX': str(prefix)})
            mount, host, entered = pilot.mapped_destination(driver, {'drive': 'L', 'filename': 'REEF.SAV'})
            self.assertEqual(entered, 'L:\\REEF.SAV')
            self.assertEqual(host, saves / 'REEF.SAV')
            pilot.guard_destination(mount, host, entered, entered)
            with self.assertRaises(pilot.VisionError):
                pilot.guard_destination(mount, host, entered, 'REEF.SAV')
            host.write_bytes(b'occupied')
            with self.assertRaises(ProtocolError):
                pilot.guard_destination(mount, host, entered, entered)
            host.unlink()
            mount.unlink()
            mount.symlink_to(owned, target_is_directory=True)
            with self.assertRaises(ProtocolError):
                pilot.guard_destination(mount, host, entered, entered)

    def test_unknown_confirm_digest_stops_before_archive_parse(self):
        case, = pilot.read_json(pilot.CASES)['cases']
        with patch.object(pilot, 'digest', return_value='wrong'), patch.object(pilot, 'read_json') as parse:
            with self.assertRaises(ProtocolError):
                pilot.confirmation_record(None, case['input'])
            parse.assert_not_called()

    def test_missing_ocr_is_not_enough_to_claim_absence(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest('Synthetic framebuffer test needs Pillow')
        before = Image.new('RGB', (20, 20))
        after = before.copy()
        bounds = [4, 4, 12, 12]
        self.assertEqual(pilot.require_blank_marker(after, before, bounds)['state'], 'absent_in_sample')
        after.putpixel((8, 8), pilot.confirm.WHITE)
        with self.assertRaises(pilot.VisionError):
            pilot.require_blank_marker(after, before, bounds)

    def test_root_save_layout_uses_actual_saves_folder_and_filename(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest('Synthetic framebuffer test needs Pillow')
        image = Image.new('RGB', (800, 600), (0, 0, 0))
        draw = ImageDraw.Draw(image)
        colors = pilot.files.files
        icon_color = min(pilot.CLASSIC.saved.stock.files.ICONS)
        draw.rectangle((246, 2, 551, 289), fill=colors.NAVY)
        draw.rectangle((268, 248, 330, 257), fill=colors.BLUE)
        draw.rectangle((268, 270, 314, 280), fill=colors.BLUE)
        draw.rectangle((251, 269, 265, 280), fill=icon_color)
        draw.rectangle((250, 294, 549, 313), outline=colors.BLUE)
        filename = 'TRACE.SAV'

        def text(_image, _ocr, region, _colors, expected):
            if expected == 'SAVES' and region[1] == 270:
                return {'label': expected, 'bounds': [268, 270, 315, 281]}
            if region == (266, 298, 326, 312) and expected == 'REEF.SAV':
                return {'label': expected, 'bounds': [266, 300, 324, 309]}
            if region[1] == 298 and expected == filename:
                return {'label': filename, 'bounds': [254, 300, 321, 312]}
            raise pilot.VisionError('Synthetic unmatched glyph')

        def button(_image, _ocr, region):
            return {'label': 'OK' if region[0] == 249 else 'CANCEL', 'bounds': region}

        with patch.object(pilot.compact.SETUP, 'text', side_effect=text), \
                patch.object(pilot.compact.SETUP, 'button', side_effect=button):
            original = pilot.save_layout(image, None, 'TRACE.SAV')
            self.assertEqual(original['saves_folder']['label']['label'], 'SAVES')
            self.assertEqual(original['saves_folder']['icon_bounds'], [251, 269, 266, 281])
            with self.assertRaises(pilot.VisionError):
                pilot.save_layout(image, None, 'L:\\REEF.SAV')
            filename = 'L:\\REEF.SAV'
            draw.rectangle((251, 295, 548, 312), fill=colors.NAVY)
            draw_private_filename(draw, colors.BLUE)
            typed = pilot.save_layout(image, None, filename)
            self.assertEqual(typed['field']['text']['label'], filename)
            draw.rectangle((251, 269, 265, 280), fill=colors.NAVY)
            with self.assertRaisesRegex(pilot.VisionError, 'painted SAVES folder'):
                pilot.save_layout(image, None, filename)

    def test_clear_uses_end_and_exactly_one_backspace_per_old_character(self):
        driver = SimpleNamespace(env={'DISPLAY': ':test'})
        with patch.object(pilot.subprocess, 'run') as command:
            pilot.clear_filename(driver)
        command.assert_called_once_with(
            ['xdotool', 'key', '--clearmodifiers', '--delay', '75', 'End']
            + ['BackSpace'] * len(pilot.CLASSIC.FILE),
            env=driver.env, check=True, timeout=10,
        )

    def test_empty_field_allows_caret_but_rejects_residual_and_far_glyphs(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest('Synthetic framebuffer test needs Pillow')
        colors = pilot.files.files
        image = Image.new('RGB', (800, 600), colors.NAVY)
        draw = ImageDraw.Draw(image)
        bounds = [250, 294, 550, 314]
        empty = pilot.empty_filename(image, bounds, colors)
        self.assertEqual(empty, {'state': 'empty', 'sample_bounds': [253, 298, 547, 312]})
        draw.line((254, 298, 254, 311), fill=colors.BLUE)
        self.assertEqual(pilot.empty_filename(image, bounds, colors), empty)
        for rect in ((262, 300, 267, 310), (459, 300, 466, 310)):
            draw.rectangle(rect, fill=colors.BLUE)
            with self.assertRaises(pilot.VisionError):
                pilot.empty_filename(image, bounds, colors)
            draw.rectangle(rect, fill=colors.NAVY)

    def test_painted_path_verifies_prefix_and_rejects_colon_diagonal_caret_or_extra_ink(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest('Synthetic framebuffer test needs Pillow')
        colors = pilot.files.files
        image = Image.new('RGB', (800, 600), colors.NAVY)
        draw_private_filename(ImageDraw.Draw(image), colors.BLUE)
        expected = r'L:\REEF.SAV'
        bounds = [250, 294, 550, 314]
        basename = {'label': 'REEF.SAV', 'bounds': [266, 300, 324, 309]}
        with patch.object(pilot.compact.SETUP, 'text', return_value=basename) as text:
            plain = pilot.private_path_paint(image, None, bounds, expected)
            text.assert_called_once_with(image, None, (266, 298, 326, 312), {colors.BLUE}, 'REEF.SAV')
            caret = image.copy()
            ImageDraw.Draw(caret).line((326, 298, 326, 311), fill=colors.BLUE)
            self.assertEqual(pilot.private_path_paint(caret, None, bounds, expected), plain)
            for x, y, color in ((262, 302, colors.NAVY), (265, 305, colors.NAVY),
                                (326, 304, colors.NAVY), (327, 304, colors.BLUE),
                                (511, 304, colors.BLUE)):
                changed = caret.copy()
                changed.putpixel((x, y), color)
                with self.subTest(x=x, y=y), self.assertRaises(pilot.VisionError):
                    pilot.private_path_paint(changed, None, bounds, expected)
            with self.assertRaises(pilot.VisionError):
                pilot.private_path_paint(image, None, bounds, r'L:\OTHER.SAV')

    def test_load_filename_reads_wider_crop_and_measures_narrow_glyph(self):
        palette = pilot.files.files
        row = [256, 278, 561, 294]
        glyph = [282, 282, 338, 291]
        filename = 'REEF.SAV'

        def text(_image, _ocr, region, colors, expected):
            if expected == 'REEF.SAV':
                self.assertEqual((region, colors), ((275, 276, 345, 296), {palette.NAVY}))
                return {'label': filename, 'bounds': [275, 276, 345, 296]}
            return {'label': expected, 'bounds': list(region)}

        def bounds(_image, region, _colors):
            if region == (254, 278, 564, 300):
                return row
            if region == (279, 279, 394, 294):
                return glyph
            return list(region)

        def button(_image, _ocr, region):
            return {'label': 'OK' if region[0] == 257 else 'CANCEL', 'bounds': list(region)}

        with patch.object(pilot.compact.SETUP, 'text', side_effect=text), \
                patch.object(palette, 'bounds', side_effect=bounds), \
                patch.object(pilot.compact.SETUP, 'button', side_effect=button):
            observed = pilot.load_landmark_view(None, None, 'REEF.SAV')
            self.assertEqual(observed['selected_file'],
                             {'label': 'REEF.SAV', 'bounds': row, 'glyph_bounds': glyph, 'selected': True})
            filename = 'REEF.SAY'
            with self.assertRaisesRegex(pilot.VisionError, 'differs from REEF.SAV'):
                pilot.load_landmark_view(None, None, 'REEF.SAV')
            filename = 'REEF.SAV'
            glyph = [282, 272, 338, 291]
            with self.assertRaisesRegex(pilot.VisionError, 'outside the selected row'):
                pilot.load_landmark_view(None, None, 'REEF.SAV')

    def test_initial_tile_readout_does_not_override_native_camera(self):
        glyphs = [{'label': 'UNEXPLORED', 'bounds': [146, 457, 207, 464]},
                  {'label': '(0, 0)', 'bounds': [194, 516, 223, 525]}]
        with patch.object(pilot.compact.SETUP, 'text', side_effect=glyphs):
            observed = pilot.transient_tile_hud(None, None)
        self.assertEqual(observed, {'terrain': glyphs[0], 'coordinates': glyphs[1],
                                    'qualification': 'unselected_readout'})
        with patch.object(pilot.compact.SETUP, 'text', side_effect=[pilot.VisionError('unreadable'), glyphs[1]]):
            observed = pilot.transient_tile_hud(None, None)
        self.assertIsNone(observed['terrain'])
        self.assertEqual(observed['qualification'], 'unqualified')

    def test_direct_map_route_records_mode_and_unavailable_command(self):
        mode = {'label': 'VIEW MAP'}
        command = {'label': 'NAME LANDMARK', 'available': False}
        with patch.object(pilot.MENU, 'root_headers', return_value=[]), \
                patch.object(pilot.MENU, 'child_surface', return_value=[139, 248, 390, 584]), \
                patch.object(pilot.common, 'command_row',
                             side_effect=[pilot.VisionError('not Move Units'), mode, command]):
            observed = pilot.direct_landmark_commands(None, None, 17, 'NAME LANDMARK')
        self.assertEqual(observed['mode_row'], mode)
        self.assertFalse(observed['command']['available'])


class LandmarkSaveLoadObservationTests(unittest.TestCase):
    def test_exact_fresh_original_retains_both_map_and_reopened_landmark(self):
        path = ROOT / 'ui/observations/smac-gog-classic-compact-landmark-save-load.json'
        record = pilot.read_json(path)
        suite = pilot.read_json(pilot.CASES)
        case, = suite['cases']
        observed = validate_observations(record, suite)[case['id']]
        points = {row['id']: row for row in observed['trace']}
        self.assertEqual((record['repeat'], len(points), observed['load_process'], observed['result']),
                         (2, 20, 'fresh', 'retained'))
        self.assertTrue(observed['source']['bytes_preserved'])
        saved, loaded = (points[k] for k in ('saved-map', 'fresh-loaded'))
        self.assertEqual((saved['world'], saved['terrain'], saved['camera']),
                         (loaded['world'], loaded['terrain'], loaded['camera']))
        self.assertEqual(loaded['camera']['target_tile_xy'], [32, 20])
        self.assertEqual(loaded['paint']['route'], 'target-camera')
        self.assertEqual(loaded['paint']['map']['marker'],
                         {'state': 'present', 'paint': {'label': 'BLUE REEF', 'bounds': [399, 235, 466, 244]}})
        self.assertEqual(loaded['paint']['map']['transient_tile_hud']['qualification'], 'unqualified')
        selector = points['fresh-load-selector']['paint']
        self.assertEqual(selector['selected_file']['glyph_bounds'], [282, 282, 338, 291])
        self.assertEqual(points['fresh-reopened-name']['paint']['field'],
                         {'state': 'selected', 'text': {'label': 'BLUE REEF', 'bounds': [227, 129, 299, 140]}})
