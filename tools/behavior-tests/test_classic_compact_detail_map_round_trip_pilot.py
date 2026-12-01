"""Asset-free scope and control guard tests for the original Detail Map pilot."""

import os
import unittest
from unittest.mock import patch

from PIL import Image

from compare import read_json, validate_observations
from protocol import ProtocolError, probe_request

with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': '/nonexistent'}):
    from ui import classic_compact_detail_map_round_trip_pilot_original as pilot


class ClassicCompactDetailMapRoundTripPilotTests(unittest.TestCase):
    def test_exact_pane_extraction_excludes_tooltip_and_toolbar(self):
        image = Image.new('RGB', (800, 600))
        opening = pilot.content_bytes(image)
        image.putpixel((740, 544), (255, 255, 255))
        image.putpixel((763, 574), (255, 255, 255))
        self.assertEqual(opening, pilot.content_bytes(image))
        image.putpixel((556, 432), (1, 2, 3))
        changed = pilot.content_bytes(image)
        self.assertNotEqual(opening['pane'], changed['pane'])
        self.assertEqual(opening['terrain'], changed['terrain'])
        for bad in (Image.new('RGB', (799, 600)), Image.new('RGBA', (800, 600))):
            with self.assertRaises(ProtocolError):
                pilot.content_bytes(bad)

    def test_crop_equality_requires_terminal_settle_and_no_tooltip_overlap(self):
        image = Image.new('RGB', (800, 600))
        before = pilot.content_bytes(image)
        image.putpixel((660, 480), (1, 2, 3))
        after = pilot.content_bytes(image)
        self.assertEqual(pilot.content_projection(before, after, before, [])['status'], 'content-not-settled')
        self.assertEqual(pilot.content_projection(after, after, before, [[730, 540, 795, 554]])['status'],
                         'tooltip-overlaps-content')
        changed = pilot.content_projection(after, after, before, [[730, 544, 795, 558]])
        returned = pilot.content_projection(before, before, before, [])
        self.assertEqual(changed['status'], 'settled')
        self.assertEqual(returned['status'], 'settled')
        for crop in pilot.CROPS:
            self.assertFalse(changed['crops'][crop]['matches_opening'])
            self.assertTrue(returned['crops'][crop]['matches_opening'])
            self.assertNotEqual(changed['crops'][crop]['rgb_sha256'], returned['crops'][crop]['rgb_sha256'])

    def test_second_click_requires_accepted_glyph_and_matching_live_tooltip(self):
        click, = validate_observations(read_json(pilot.hover.CLICK_ARCHIVE),
                                       read_json(pilot.toolbar.CASES)).values()
        hover, = validate_observations(read_json(pilot.HOVER_ARCHIVE), read_json(pilot.hover.CASES)).values()
        spec = probe_request(read_json(pilot.CASES))['cases'][0]['input']
        self.assertEqual(spec['samples'], hover['sample_plan'])
        self.assertEqual(spec['source_case'], click['source']['case'])
        branch = click['branches'][pilot.CONTROL]
        glyphs = branch['after_click']['paint']['toolbar_glyph_bounds']
        tooltip = hover['branches'][pilot.CONTROL]['hover']['tooltip']
        point = branch['input']['point']
        event = pilot.second_target(glyphs, glyphs, point, tooltip, tooltip)
        self.assertEqual(event, {'kind': 'left-click', 'control': 'map-display', 'point': [763, 574],
                                 'painted_bounds': [733, 559, 773, 589], 'tooltip_witness': tooltip})
        self.assertIsNone(pilot.second_target(glyphs, glyphs, point, None, tooltip))
        self.assertIsNone(pilot.second_target(glyphs, glyphs, point, {**tooltip, 'label': None}, tooltip))
        self.assertIsNone(pilot.second_target(glyphs, glyphs, [773, 574], tooltip, tooltip))
        self.assertIsNone(pilot.second_target(branch['opening']['toolbar_glyph_bounds'], glyphs,
                                              point, tooltip, tooltip))
