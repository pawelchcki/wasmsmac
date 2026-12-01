"""Asset-free checks for the original tour and its painted guide reader."""

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from compare import read_json, validate_observations
from protocol import ProtocolError
from ui import classic_compact_drone_riot_continue_pilot_original as pilot

ROOT = Path(__file__).resolve().parent


class DroneRiotContinuePrefixTests(unittest.TestCase):
    def setUp(self):
        case, = read_json(pilot.CASES)['cases']
        self.spec = case['input']
        _, _, output = pilot.load_prefix(ROOT, self.spec)
        self.first = next(point for point in output['trace'] if point['id'] == 'result')

    def test_exact_accepted_first_page_binds_original_continue_face(self):
        self.assertEqual(pilot.verify_checkpoint(self.first, self.first, first=True), [24, 179, 222, 199])
        scope, right, narrow = pilot.scopes_for(self.first)
        self.assertEqual(scope['guide'], [8, 0, 446, 600])
        self.assertIn(12, scope['left_columns'])
        self.assertIn(437, scope['right_columns'])
        self.assertIn(362, right['left_columns'])
        self.assertIn(790, right['right_columns'])
        self.assertIn(462, narrow["left_columns"])
        self.assertIn(786, narrow["right_columns"])
        with self.assertRaises(ProtocolError):
            pilot.load_prefix(ROOT, dict(self.spec, prefix_case='wrong'))

    def test_two_original_runs_finish_after_seven_continue_actions(self):
        archive = ROOT / 'ui/observations/smac-gog-classic-compact-drone-riot-continue.json'
        record = read_json(archive)
        self.assertEqual(record['repeat'], 2)
        output, = validate_observations(record, read_json(pilot.CASES)).values()
        self.assertEqual((output['size'], output['space'], output['stop_reason']),
                         ([800, 600], 'viewport-pixels-top-left', 'returned-map'))
        trace = output['trace']
        self.assertEqual(len(trace), 12)
        acted = [stage for stage in trace if stage.get('action') == 'CONTINUE']
        self.assertEqual(len(acted), 7)
        self.assertEqual([stage['surface'] for stage in acted], ['guide'] * 6 + ['tour-ended-city'])
        self.assertEqual(acted[0]['input_viewport_point'], [123, 189])
        self.assertEqual([stage['guide']['bounds'] for stage in acted[:-1]],
                         [[12, 77, 437, 270], [362, 67, 787, 175], [12, 76, 437, 218],
                          [12, 67, 437, 209], [12, 428, 437, 587], [462, 462, 787, 587]])
        self.assertEqual(acted[-2]['city_tabs']['selected_tab'], 'RESOURCE')
        self.assertEqual((trace[-1]['id'], trace[-1]['action']), ('returned-map', 'OK'))
        self.assertTrue(all(stage['world'] == trace[0]['world'] for stage in trace))

    def test_changed_world_camera_or_continue_face_fails_first_page_guard(self):
        for key in ('world', 'camera', 'paint'):
            changed = deepcopy(self.first)
            changed[key] = {}
            with self.subTest(key=key), self.assertRaises(pilot.VisionError):
                pilot.verify_checkpoint(changed, self.first, first=True)
        changed = deepcopy(self.first)
        button = pilot.element(changed['paint'], 'continue-tour')
        button['bounds'][0] += 1
        with self.assertRaises(pilot.VisionError):
            pilot.verify_checkpoint(changed, self.first, first=True)


class DroneRiotContinueReaderTests(unittest.TestCase):
    @staticmethod
    def control(text):
        glyph = {'text': text, 'reading': 'ocr-consensus'} if text else {'reading': 'unavailable'}
        bounds = [110, 40, 190, 58] if text == 'END TOUR' else [20, 40, 100, 58]
        return {'bounds': bounds, 'glyph': glyph}

    def test_only_unique_verified_controls_can_receive_input(self):
        self.assertEqual(pilot.choose_control({'controls': [self.control('CONTINUE'), self.control('END TOUR')]})
                         ['label'], 'CONTINUE')
        self.assertIsNone(pilot.choose_control({'controls': [self.control('CONTINUE')] * 2}))
        self.assertIsNone(pilot.choose_control({'controls': [self.control('END TOUR'), self.control(None)]}))
        self.assertEqual(pilot.choose_control({'controls': [self.control('CLOSE')]})['label'], 'CLOSE')

    def test_synthetic_text_bounds_and_button_faces_are_measured(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest('Synthetic framebuffer test needs Pillow')
        blue, face, outline, black = (92, 124, 188), (28, 80, 99), (49, 78, 44), (0, 0, 0)
        palette = SimpleNamespace(BLUE=blue, NORMAL={face}, SELECTED=set(), OUTLINE=outline, BLACK=black)
        image = Image.new('RGB', (800, 600), (13, 23, 36))
        draw = ImageDraw.Draw(image)
        # Synthetic paint models a taller, relocated guide. These pixels are
        # test data, independent of any captured original frame.
        draw.rectangle((12, 76, 437, 274), outline=outline)
        for y in range(99, 233, 17):
            draw.rectangle((30, y, 150, y + 6), fill=blue)
        draw.rectangle((246, 218, 295, 224), fill=pilot.HIGHLIGHT)
        draw.rectangle((24, 242, 221, 261), fill=face)
        draw.rectangle((226, 242, 423, 261), fill=face)
        draw.rectangle((90, 248, 150, 255), fill=black)
        draw.rectangle((295, 248, 355, 255), fill=black)
        # UI-colored distractors outside the measured rails cannot be clicked.
        draw.rectangle((24, 279, 221, 298), fill=face)
        scope = {'guide': [8, 0, 446, 600], 'left_columns': range(10, 19), 'right_columns': range(431, 440)}

        def mock_ocr(_image, _ocr, bounds, _colors, _scales):
            if bounds[1] == 116:
                raise pilot.VisionError('Synthetic unreadable line')
            if bounds[1] > 240:
                return ('CONTINUE' if bounds[0] < 200 else 'END TOUR'), bounds
            return 'SYNTHETIC LINE', bounds

        with patch.object(pilot, 'text_from_palette', side_effect=mock_ocr):
            guide = pilot.read_placed_guide(image, None, (scope,), palette)
        self.assertEqual(guide['bounds'], [12, 76, 438, 275])
        self.assertEqual(len(guide['lines']), 8)
        self.assertEqual(guide['lines'][1]['reading'], 'unavailable')
        self.assertGreater(guide['lines'][-1]['bounds'][1], 209)
        self.assertEqual(pilot.choose_control(guide)['bounds'], [24, 242, 222, 262])
        self.assertEqual(guide['controls'][1]['glyph']['bounds'], [295, 248, 356, 256])

    def test_right_guide_is_measured_over_city_paint_and_ambiguity_is_rejected(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest('Synthetic framebuffer test needs Pillow')
        blue, face, outline, black = (92, 124, 188), (28, 80, 99), (49, 78, 44), (0, 0, 0)
        palette = SimpleNamespace(BLUE=blue, NORMAL={face}, SELECTED=set(), OUTLINE=outline, BLACK=black)
        image = Image.new('RGB', (800, 600), (13, 23, 36))
        draw = ImageDraw.Draw(image)
        # City colors and a panel occupy part of the guide's screen area.
        draw.rectangle((12, 181, 437, 293), outline=outline)
        draw.rectangle((42, 190, 160, 196), fill=blue)
        draw.rectangle((24, 265, 221, 284), fill=face)
        draw.rectangle((90, 271, 150, 278), fill=black)
        draw.rectangle((360, 64, 792, 179), fill=(13, 23, 36), outline=outline)
        for y in range(83, 135, 16):
            draw.rectangle((380, y, 745, y + 6), fill=blue)
        draw.rectangle((375, 147, 572, 166), fill=face)
        draw.rectangle((577, 147, 774, 166), fill=face)
        draw.rectangle((425, 153, 486, 160), fill=black)
        draw.rectangle((644, 153, 705, 160), fill=black)
        first = {'paint': {'elements': [{'id': 'guide', 'bounds': [12, 54, 438, 209]}]}}
        scopes = pilot.scopes_for(first)

        def mock_ocr(_image, _ocr, bounds, colors, _scales):
            if colors == {black}:
                return {425: 'CONTINUE', 644: 'END TOUR'}.get(bounds[0], city_label), bounds
            return 'SYNTHETIC TEXT', bounds

        # Give the inherited left search genuine-looking rails and text so
        # only the classified original-style footer breaks the tie.
        city_label = 'RESOURCE'
        with patch.object(pilot, 'text_from_palette', side_effect=mock_ocr):
            self.assertEqual(pilot.read_guide(image, None, scopes[0], palette,
                                                  pilot.guide_rail_pairs(image, scopes[0], {outline})[0])['controls'][0]['glyph']['text'],
                             'RESOURCE')
            guide = pilot.read_placed_guide(image, None, scopes, palette)
            self.assertEqual(guide['bounds'], [360, 64, 793, 180])
            self.assertEqual(pilot.choose_control(guide)['bounds'], [375, 147, 573, 167])
            self.assertEqual(guide['lines'][-1]['bounds'], [380, 131, 746, 138])
            city_label = 'CLOSE'
            with self.assertRaises(pilot.AmbiguousGuide):
                pilot.read_placed_guide(image, None, scopes, palette)

    def test_lower_left_guide_wins_over_secondary_hud_paint(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest('Synthetic framebuffer test needs Pillow')
        blue, face, outline, black = (92, 124, 188), (28, 80, 99), (49, 78, 44), (0, 0, 0)
        palette = SimpleNamespace(BLUE=blue, NORMAL={face}, SELECTED=set(), OUTLINE=outline, BLACK=black)
        image = Image.new('RGB', (800, 600), (13, 23, 36))
        draw = ImageDraw.Draw(image)
        # Same horizontal placement, distinct vertical rails, similar HUD faces.
        for top, bottom, footer in ((125, 275, 242), (423, 595, 555)):
            draw.rectangle((10, top, 442, bottom), outline=outline)
            draw.rectangle((32, top + 23, 290, top + 31), fill=blue)
            draw.rectangle((24, footer, 221, footer + 21), fill=face)
            draw.rectangle((226, footer, 423, footer + 21), fill=face)
            draw.rectangle((94, footer + 5, 151, footer + 14), fill=black)
            draw.rectangle((295, footer + 5, 355, footer + 14), fill=black)
        first = {'paint': {'elements': [{'id': 'guide', 'bounds': [12, 54, 438, 209]}]}}
        scopes = pilot.scopes_for(first)

        def mock_ocr(_image, _ocr, bounds, colors, _scales):
            if colors != {black}:
                return 'SYNTHETIC TEXT', bounds
            if bounds[1] < 400:
                return ('RESOURCE' if bounds[0] < 200 else 'PSYCH'), bounds
            return ('CONTINUE' if bounds[0] < 200 else 'END TOUR'), bounds

        with patch.object(pilot, 'text_from_palette', side_effect=mock_ocr):
            guide = pilot.read_placed_guide(image, None, scopes, palette)
        self.assertEqual(len(pilot.guide_rail_pairs(image, scopes[0], {outline})), 2)
        self.assertEqual(guide['bounds'], [10, 423, 443, 596])
        self.assertEqual(pilot.choose_control(guide)['bounds'], [24, 555, 222, 577])
        self.assertEqual(guide['controls'][1]['bounds'], [226, 555, 424, 577])

    def test_narrow_right_footer_does_not_bind_to_wide_city_rail(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest('Synthetic framebuffer test needs Pillow')
        blue, face, outline, black = (92, 124, 188), (28, 80, 99), (49, 78, 44), (0, 0, 0)
        palette = SimpleNamespace(BLUE=blue, NORMAL={face}, SELECTED=set(), OUTLINE=outline, BLACK=black)
        image = Image.new('RGB', (800, 600), (13, 23, 36))
        draw = ImageDraw.Draw(image)
        draw.rectangle((462, 454, 786, 597), outline=outline)
        draw.line((362, 454, 362, 597), fill=outline)
        draw.rectangle((480, 478, 743, 485), fill=blue)
        for left, right in ((475, 624), (629, 773)):
            draw.rectangle((left, 557, right, 577), fill=face)
            draw.rectangle((left + 30, 562, right - 30, 571), fill=black)
        first = {'paint': {'elements': [{'id': 'guide', 'bounds': [12, 54, 438, 209]}]}}
        scopes = pilot.scopes_for(first)
        self.assertTrue(pilot.guide_rail_pairs(image, scopes[1], {outline}))

        def mock_ocr(_image, _ocr, bounds, colors, _scales):
            if colors == {black}:
                return ('CONTINUE' if bounds[0] < 625 else 'END TOUR'), bounds
            return 'SYNTHETIC TEXT', bounds

        with patch.object(pilot, 'text_from_palette', side_effect=mock_ocr):
            guide = pilot.read_placed_guide(image, None, scopes, palette)
        self.assertEqual(guide['bounds'], [462, 454, 787, 598])
        self.assertEqual(pilot.choose_control(guide)['bounds'], [475, 557, 625, 578])

    def test_city_tabs_preserve_measured_psych_and_unavailable_glyph(self):
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest('Synthetic framebuffer test needs Pillow')
        black, focus = (0, 0, 0), (12, 128, 40)
        city = SimpleNamespace(
            CITY=SimpleNamespace(TAB_LABELS=('RESOURCE', 'SUPPORT', 'PSYCH'),
                                 original_city=SimpleNamespace(city=SimpleNamespace(SELECTED_TAB={focus}))),
            VIEW=SimpleNamespace(rules=SimpleNamespace(BLACK=black)),
        )
        image = Image.new('RGB', (800, 600), (13, 23, 36))
        draw = ImageDraw.Draw(image)
        draw.rectangle((223, 239, 265, 246), fill=black)
        draw.rectangle((483, 241, 531, 249), fill=black)
        draw.point((470, 244), fill=focus)
        with patch.object(pilot, 'text_from_palette',
                          side_effect=lambda _im, _ocr, bounds, _colors, _scales:
                          ('PSYCH' if bounds[0] == 483 else 'RESOURCE', bounds)):
            observed = pilot.read_city_tabs(image, None, city)
        self.assertEqual(observed['selected_tab'], 'PSYCH')
        self.assertEqual(observed['tabs'][1]['reading'], 'unavailable')
        self.assertEqual(observed['tabs'][2]['glyph']['bounds'], [483, 241, 532, 250])
