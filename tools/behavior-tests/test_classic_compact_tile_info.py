"""Offline checks for the private Classic tile-info pilot."""

import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from protocol import ProtocolError


# The inherited input transport resolves this path at import. No Windows
# runtime or driver is used by these tests.
with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': os.environ.get(
        'SMAC_UI_WINDOWS_PYTHON_ROOT', str(Path(__file__).parent))}):
    from ui import classic_compact_tile_info_original as pilot


class ClassicCompactTileInfoTests(unittest.TestCase):
    def setUp(self):
        case, = pilot.read_json(pilot.CASES)['cases']
        self.spec = case['input']
        _, self.source, self.opening, self.east, self.transcript = pilot.frozen_boundary(self.spec)

    def test_exact_frozen_invocation_and_live_row_click(self):
        self.assertEqual(self.spec['context'], {'right_click': [600, 164], 'tile_xy': [32, 20]})
        self.assertEqual(self.source['save_checkpoints'], 5)
        step = self.spec['activation']
        row, = [row for row in self.east['paint']['rows'] if row.get('label') == step['menu_row']]
        self.assertEqual(row['bounds'], [399, 292, 601, 306])
        driver = Mock()
        self.assertEqual(pilot.CROSS.perform(driver, step, self.east), [460, 300])
        driver.click.assert_called_once_with(460, 300)
        driver.reset_mock()
        with self.assertRaises(ProtocolError):
            pilot.CROSS.perform(driver, dict(step, point=[460, 306]), self.east)
        driver.click.assert_not_called()

    def test_open_context_blocks_tile_hud_capture(self):
        with patch.object(pilot.CROSS, 'surface', return_value=self.east['paint']['bounds']), \
                patch.object(pilot, 'read_hud_result') as hud:
            with self.assertRaisesRegex(pilot.VisionError, 'context is still visible'):
                pilot.read_result(None, None, self.east, self.transcript, [32, 20])
            hud.assert_not_called()

    def test_closed_context_reads_the_original_hud(self):
        with patch.object(pilot.CROSS, 'surface', side_effect=pilot.VisionError('context gone')), \
                patch.object(pilot, 'read_hud_result', return_value={'surface': 'tile-hud'}) as hud:
            result = pilot.read_result(None, None, self.east, self.transcript, [32, 20])
            self.assertEqual(result, {'surface': 'tile-hud'})
            hud.assert_called_once_with(None, None, [32, 20])

    def test_native_world_guard_and_camera_observation(self):
        world = self.opening['world']
        opening_camera = self.opening['camera']
        changed_camera = dict(opening_camera, target_tile_xy=[32, 20])
        with patch.object(pilot.CLASSIC.saved.scenario, 'state', return_value=world) as state, \
                patch.object(pilot.camera, 'read_camera', return_value=changed_camera):
            with self.assertRaises(pilot.VisionError):
                pilot.read_checkpoint(None, None, world, Mock(), opening_camera)
            result = pilot.read_checkpoint(None, None, world, lambda: {})
            self.assertEqual(result['camera'], changed_camera)
            state.return_value = {}
            with self.assertRaises(ProtocolError):
                pilot.read_checkpoint(None, None, world, Mock())

    def test_exact_original_tile_info_paints_the_target_in_the_hud(self):
        suite = pilot.read_json(pilot.CASES)
        recorded = pilot.read_json(pilot.UI / 'observations/smac-gog-classic-compact-tile-info.json')
        output, = pilot.validate_observations(recorded, suite).values()
        self.assertEqual(recorded['repeat'], 2)
        self.assertEqual(recorded['reference']['adapter_sha256'], pilot.fingerprint())
        self.assertEqual((output['space'], output['size']), ('viewport-pixels-top-left', [800, 600]))
        opening, east, observed = output['trace']
        self.assertEqual((opening['id'], east['id'], observed['id']), ('map', 'east', 'tile-info'))
        self.assertEqual(east['input_viewport_point'], [600, 164])
        self.assertEqual(observed['input_viewport_point'], [460, 300])
        self.assertEqual(observed['camera'], opening['camera'])
        self.assertEqual(observed['camera']['target_tile_xy'], [28, 22])
        self.assertEqual(observed['world'], opening['world'])
        view = observed['paint']
        self.assertEqual((view['surface'], view['tile_xy']), ('tile-hud', [32, 20]))
        self.assertEqual([(line['label'], line['bounds']) for line in view['text']], [
            ('OCEAN SHELF', [146, 457, 206, 464]), ('GEPTH: 844M', [147, 468, 206, 477]),
            ('MINERALS BONUS', [147, 479, 217, 486]), ('{32 , 20)', [194, 516, 232, 525]),
        ])
