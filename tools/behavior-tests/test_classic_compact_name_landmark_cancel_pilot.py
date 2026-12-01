"""Asset-free checks for the original Classic compact landmark pilot."""

import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from compare import read_json, validate_observations
from protocol import ProtocolError

with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': os.environ.get(
        'SMAC_UI_WINDOWS_PYTHON_ROOT', str(Path(__file__).parent))}):
    from ui import classic_compact_name_landmark_cancel_pilot_original as pilot


class NameLandmarkCancelPilotTests(unittest.TestCase):
    def test_two_original_runs_cancel_at_the_same_view_cursor(self):
        path = (Path(__file__).with_name('ui') / 'observations/smac-gog-classic-compact-name-landmark-cancel.json')
        record = read_json(path)
        self.assertEqual(record['repeat'], 2)
        output, = validate_observations(record, read_json(pilot.CASES)).values()
        self.assertEqual((output['size'], output['space'], output['stop_reason']),
                         ([800, 600], 'viewport-pixels-top-left', 'cancelled'))
        trace = output['trace']
        self.assertEqual(len(trace), 8)
        menu, dialog, settled = trace[-3:]
        self.assertEqual([row['id'] for row in (menu, dialog, settled)], ['map-commands', 'name-dialog', 'cancelled-view'])
        self.assertEqual(menu['paint']['command']['bounds'], [139, 486, 390, 500])
        self.assertEqual(dialog['paint']['field_frame_bounds'], [176, 122, 622, 151])
        self.assertEqual(dialog['paint']['controls']['CANCEL']['bounds'], [401, 159, 619, 179])
        self.assertEqual(settled['input_viewport_point'], [510, 169])
        self.assertEqual(dialog['camera'], settled['camera'])
        self.assertEqual(settled['camera']['target_tile_xy'], [32, 20])
        self.assertEqual(dialog['world'], settled['world'])
        self.assertEqual(dialog['terrain'], settled['terrain'])
        self.assertEqual(settled['terrain']['tile_count'], 1152)

    def test_frozen_sources_bind_view_cursor_and_name_row(self):
        case, = pilot.read_json(pilot.CASES)['cases']
        _, source, points, index = pilot.boundary(case['input'])
        self.assertEqual(source['save_checkpoints'], 5)
        self.assertEqual(points['east-cursor']['camera']['target_tile_xy'], [32, 20])
        self.assertEqual(index, 17)
        with self.assertRaises(ProtocolError):
            pilot.boundary(dict(case['input'], tile_xy=[31, 21]))

    def test_live_row_must_be_verified_and_dark_row_is_unavailable(self):
        with patch.object(pilot.compact.SETUP, 'text', side_effect=[
                pilot.VisionError('light not present'), {'label': 'NAME LANDMARK', 'bounds': [150, 242, 240, 253]}]):
            row = pilot.command_row(None, None, [139, 1, 362, 337], 17, 'NAME LANDMARK')
        self.assertFalse(row['available'])
        self.assertEqual(row['bounds'], [139, 239, 362, 253])
        with self.assertRaises(pilot.VisionError):
            pilot.command_row(None, None, [139, 1, 362, 225], 17, 'NAME LANDMARK')

    def test_cancel_control_must_have_contained_glyph(self):
        def text(_image, _ocr, region, _colors, label):
            return {'label': label, 'bounds': list(region)}

        with patch.object(pilot.compact.SETUP, 'text', side_effect=text), \
                patch.object(pilot.compact, 'bounds', side_effect=lambda _im, face, _colors: list(face)):
            dialog = pilot.read_dialog(None, None)
        driver = Mock()
        self.assertEqual(pilot.click(driver, dialog['controls']['CANCEL']['bounds']), [525, 169])
        driver.click.assert_called_once_with(525, 169)
        with patch.object(pilot.compact.SETUP, 'text', side_effect=text), \
                patch.object(pilot.compact, 'bounds', return_value=[150, 156, 200, 179]):
            with self.assertRaises(pilot.VisionError):
                pilot.read_dialog(None, None)

    def test_census_fingerprint_binds_native_fields(self):
        terrain = {(32, 20): (1, 2, 0, 0, 0, False), (30, 20): (1, 2, 0, 0, 0, True)}
        record = pilot.census_record(terrain, [32, 20])
        self.assertEqual(record['tile_count'], 2)
        self.assertEqual(record, pilot.census_record(dict(reversed(list(terrain.items()))), [32, 20]))
        terrain[(32, 20)] = (1, 2, 0, 0, 16, False)
        self.assertNotEqual(record['fields_sha256'], pilot.census_record(terrain, [32, 20])['fields_sha256'])
