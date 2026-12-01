"""Asset-free guard tests for the separate original Detail Map second click."""

from hashlib import sha256
from pathlib import Path
import os
import unittest
from unittest.mock import patch

from compare import read_json, validate_observations
from protocol import probe_request

with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': '/nonexistent'}):
    from ui import classic_compact_detail_map_second_click_pilot_original as pilot


class ClassicCompactDetailMapSecondClickPilotTests(unittest.TestCase):
    def setUp(self):
        history, = validate_observations(read_json(pilot.HISTORY), read_json(pilot.v1.CASES)).values()
        final = history['stages'][-1]
        self.glyphs = final['toolbar_glyph_bounds']
        self.point = final['inputs'][0]['point']
        self.sample = {'toolbar_glyph_bounds': self.glyphs, 'frames': [final['tooltip']['tooltip']['bounds']]}

    def test_retained_tooltip_and_no_tooltip_both_permit_same_click(self):
        for sample in (self.sample, {**self.sample, 'frames': []}):
            event, reason = pilot.second_target([sample, sample], self.glyphs, self.point)
            self.assertIsNone(reason)
            self.assertEqual(event, {'kind': 'left-click', 'control': 'map-display',
                                     'point': [763, 574], 'painted_bounds': [733, 559, 773, 589]})

    def test_obstruction_or_bad_paint_prevents_second_click(self):
        blocked = {**self.sample, 'frames': [[730, 565, 795, 580]]}
        for samples, point, expected_reason in (
            ([blocked, self.sample], self.point, 'second-target-tooltip-obstructed'),
            ([self.sample, blocked], self.point, 'second-target-tooltip-obstructed'),
            ([self.sample, self.sample], [773, 574], 'second-target-paint-unavailable'),
            ([self.sample, {**self.sample, 'toolbar_glyph_bounds': {}}], self.point, 'second-target-paint-unstable'),
        ):
            self.assertEqual(pilot.second_target(samples, self.glyphs, point), (None, expected_reason))

    def test_v2_uses_same_fixture_and_leaves_historical_pins_intact(self):
        original = probe_request(read_json(pilot.v1.CASES))['cases'][0]
        second = probe_request(read_json(pilot.CASES))['cases'][0]
        self.assertEqual(second['input'], original['input'])
        self.assertNotEqual(second['id'], original['id'])
        self.assertTrue(second['algorithm'].endswith('.v2'))
        for path, digest in (
            (Path(pilot.v1.__file__), 'f8e126c55cf8c9369a93df3fa2bdfddc6af403504a2f6474fcccd340a1c02841'),
            (pilot.v1.CASES, 'f450f4f27da3d1368856ed93a86639ca500bddec702dd50f75b9f24dbef5e15b'),
            (pilot.HISTORY, '2711a45356e9daecc182375c2c376dfe6b01e6db1e5839219a468e8da9269fa6'),
        ):
            self.assertEqual(sha256(path.read_bytes()).hexdigest(), digest)
