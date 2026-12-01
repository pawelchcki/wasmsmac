"""Asset-free checks for the guarded Classic message persistence pilot."""

from copy import deepcopy
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from compare import read_json, validate_observations
from protocol import ProtocolError

ROOT = Path(__file__).resolve().parent
with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': os.environ.get(
        'SMAC_UI_WINDOWS_PYTHON_ROOT', str(ROOT))}):
    from ui import classic_compact_message_save_load_pilot_original as pilot


class ClassicCompactMessageSaveLoadPilotTests(unittest.TestCase):
    def setUp(self):
        self.map = {
            'build_lines': {'line': {'label': 'SYNTHETIC', 'bounds': [30, 40, 50, 50]}},
            'status_rows': [{'bounds': [28, 40, 52, 50], 'glyph_sha256': 'synthetic-paint'}],
        }

    def test_only_the_intact_verified_baseline_authorizes_save(self):
        pilot.require_intact(self.map, self.map)
        for paint in ({'build_lines': None}, {'build_lines': {'different': {}}}):
            with self.assertRaises(pilot.VisionError):
                pilot.require_intact(paint, self.map)
        with self.assertRaises(pilot.VisionError):
            pilot.require_intact({'build_lines': None}, {'build_lines': None})

    def test_fresh_load_requires_one_regular_exact_byte_copy(self):
        with TemporaryDirectory(dir=ROOT) as folder:
            directory = Path(folder)
            target = directory / 'REEF.SAV'
            expected = sha256(b'synthetic save').hexdigest()
            target.write_bytes(b'synthetic save')
            pilot.check_unique_save(target, expected)
            extra = directory / 'TRACE.SAV'
            extra.write_bytes(b'different save')
            with self.assertRaises(ProtocolError):
                pilot.check_unique_save(target, expected)
            extra.unlink()
            target.write_bytes(b'changed')
            with self.assertRaises(ProtocolError):
                pilot.check_unique_save(target, expected)

    def test_fresh_before_and_after_m_evidence_is_separate_and_nullable(self):
        loaded = {'build_lines': None, 'status_rows': []}
        after = deepcopy(self.map)
        after['status_rows'][0]['glyph_sha256'] = 'different-glyphs'
        trace = [
            {'id': 'intact-after-M', 'paint': self.map},
            {'id': 'fresh-map', 'paint': {'map': loaded}},
            {'id': 'fresh-after-M', 'paint': {'map': after}},
        ]
        observed = pilot.comparison(trace)
        self.assertIsNone(observed['fresh-map']['verified_build_lines'])
        self.assertIsNone(observed['fresh-map']['matching_caption_band_paint'])
        self.assertTrue(observed['fresh-after-M']['matches_baseline_text_and_bounds'])
        self.assertFalse(observed['fresh-after-M']['matching_caption_band_paint'])

    def test_one_declared_case_uses_the_calibrated_dedicated_path(self):
        case, = pilot.read_json(pilot.CASES)['cases']
        self.assertEqual(f"{case['input']['drive']}:\\{case['input']['filename']}", pilot.save_route.PRIVATE_FILENAME)


class ClassicCompactMessageSaveLoadObservationTest(unittest.TestCase):
    def test_exact_fresh_original_load_shows_no_earlier_build_caption(self):
        root = Path(__file__).parent / 'ui'
        fixture = root / 'observations/smac-gog-classic-compact-message-save-load.json'
        suite = read_json(root / 'cases/classic-compact-message-save-load-pilot.json')
        record = read_json(fixture)
        case, = suite['cases']
        output = validate_observations(record, suite)[case['id']]
        points = {row['id']: row for row in output['trace']}
        self.assertEqual((record['repeat'], len(points), output['load_process']), (2, 10, 'fresh'))
        self.assertTrue(output['source']['bytes_preserved'])
        self.assertEqual(output['terrain_census']['tile_count'], 1152)
        before = points['intact-after-M']
        self.assertEqual(before['paint']['build_lines']['build-line2']['label'], 'PATROL.')
        self.assertIsNone(points['saved-map']['paint']['build_lines'])
        self.assertTrue(points['saved-map']['paint']['status_rows'])
        for name in ('fresh-map', 'fresh-after-M'):
            row = points[name]
            self.assertEqual((row['world'], row['camera']['target_tile_xy']), (before['world'], [30, 20]))
            self.assertIsNone(row['paint']['map']['build_lines'])
            self.assertEqual(row['paint']['map']['status_rows'], [])
            self.assertFalse(output['caption_comparison'][name]['matches_baseline_text_and_bounds'])
        self.assertEqual(points['fresh-after-M']['input_viewport_point'], [521, 428])
