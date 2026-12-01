"""Asset-free checks for the separate original Classic Zoom to Message branch."""

from copy import deepcopy
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from compare import read_json, validate_observations
from protocol import ProtocolError

ROOT = Path(__file__).resolve().parent
with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': os.environ.get(
        'SMAC_UI_WINDOWS_PYTHON_ROOT', str(ROOT))}):
    from ui import classic_compact_zoom_to_message_pilot_original as pilot


class ClassicCompactZoomToMessagePilotTests(unittest.TestCase):
    def setUp(self):
        self.map = {
            'build_lines': {'line': {'label': 'SYNTHETIC', 'bounds': [30, 40, 50, 50]}},
            'status_rows': [{'bounds': [28, 40, 52, 50], 'glyph_sha256': 'synthetic-paint'}],
        }

    def test_caption_text_and_glyph_evidence_are_independent(self):
        changed = deepcopy(self.map)
        changed['status_rows'][0]['glyph_sha256'] = 'different-glyphs'
        report = pilot.caption_comparison(self.map, changed)
        self.assertTrue(report['matches_baseline_text_and_bounds'])
        self.assertFalse(report['matching_caption_band_paint'])
        changed['status_rows'].clear()
        self.assertIsNone(pilot.caption_comparison(self.map, changed)['matching_caption_band_paint'])
        self.assertTrue(pilot.caption_comparison(self.map, self.map)['matching_caption_band_paint'])

    def test_city_and_map_results_are_projected_as_observed(self):
        steps = [
            {'id': 'before-buttons', 'paint': self.map},
            {'id': 'build-caption-click', 'camera': {'target_tile_xy': [30, 20]}},
            {'id': 'action-result', 'chosen_row': {'label': 'ZOOM TO MESSAGE'},
             'camera': {'target_tile_xy': [32, 20]}, 'paint': {'surface': 'bunker-city'}},
            {'id': 'city-ok-result', 'camera': {'target_tile_xy': [32, 20]},
             'paint': {'surface': 'map', 'map': {'build_lines': None, 'status_rows': []}}},
            {'id': 'verify-with-M', 'camera': {'target_tile_xy': [32, 20]},
             'paint': {'surface': 'map', 'map': self.map}},
        ]
        report = pilot.summarize({'trace': steps})
        self.assertNotIn('caption', report['action-result'])
        self.assertTrue(report['action-result']['camera_changed_from_popup'])
        self.assertIsNone(report['city-ok-result']['caption']['verified_build_lines'])
        self.assertTrue(report['verify-with-M']['caption']['matching_caption_band_paint'])
        steps[2]['chosen_row']['label'] = 'ERASE MESSAGE'
        with self.assertRaises(ProtocolError):
            pilot.summarize({'trace': steps})

    def test_declared_case_only_requests_zoom_to_message(self):
        case, = pilot.read_json(pilot.CASES)['cases']
        self.assertEqual(case['input'], {'action': 'ZOOM TO MESSAGE'})


class ClassicCompactZoomToMessageObservationTest(unittest.TestCase):
    def test_exact_original_zoom_retains_the_original_build_announcement(self):
        root = Path(__file__).parent / 'ui'
        suite = read_json(root / 'cases/classic-compact-zoom-to-message-pilot.json')
        record = read_json(root / 'observations/smac-gog-classic-compact-zoom-to-message.json')
        case, = suite['cases']
        output = validate_observations(record, suite)[case['id']]
        self.assertEqual((record['repeat'], len(output['trace'])), (2, 7))
        points = {row['id']: row for row in output['trace']}
        popup = points['build-caption-click']
        result = points['action-result']
        self.assertEqual((result['input_viewport_point'], result['paint']['surface']), ([454, 434], 'bunker-city'))
        self.assertEqual(result['paint']['city']['city']['tile_xy'], [30, 20])
        baseline = points['before-buttons']['paint']['build_lines']
        for name in ('city-ok-result', 'verify-with-M'):
            self.assertEqual(points[name]['paint']['map']['build_lines'], baseline)
            self.assertTrue(output['observed_comparison'][name]['caption']['matches_baseline_text_and_bounds'])
        for name in ('action-result', 'city-ok-result', 'verify-with-M'):
            self.assertEqual((points[name]['world'], points[name]['camera']['target_tile_xy']), (popup['world'], [30, 20]))
            self.assertFalse(output['observed_comparison'][name]['camera_changed_from_popup'])
