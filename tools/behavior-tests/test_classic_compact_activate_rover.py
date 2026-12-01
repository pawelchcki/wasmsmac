"""Asset-free checks for the Classic compact other-Rover activation pilot."""

import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from protocol import ProtocolError


# Inherited input code resolves the Windows runtime path at import.
# Frozen references and mocks require no installed runtime.
with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': os.environ.get(
        'SMAC_UI_WINDOWS_PYTHON_ROOT', str(Path(__file__).parent))}):
    from ui import classic_compact_activate_rover_original as pilot


class ClassicCompactActivateRoverTests(unittest.TestCase):
    def test_exact_original_context_activation_changes_the_selected_rover_hud(self):
        suite = pilot.read_json(pilot.CASES)
        archive = pilot.read_json(pilot.UI / 'observations/smac-gog-classic-compact-activate-rover.json')
        original, = pilot.validate_observations(archive, suite).values()
        self.assertEqual(archive['repeat'], 2)
        self.assertEqual(archive['reference']['adapter_sha256'], pilot.fingerprint())
        origin, menu, result = original['trace']
        self.assertEqual((origin['id'], menu['id'], result['id']), ('map', 'rover-stack', 'result'))
        self.assertEqual(menu['input_viewport_point'], [337, 159])
        self.assertEqual(result['input_viewport_point'], [395, 266])
        self.assertEqual((result['space'], result['size']), ('viewport-pixels-top-left', [800, 600]))
        for phase in (origin, menu, result):
            self.assertEqual(phase['world'], origin['world'])
            self.assertEqual(phase['camera'], origin['camera'])
        self.assertEqual(origin['camera']['target_tile_xy'], [28, 22])
        self.assertEqual(origin['selection_hud']['hud_matched_roster_slot'], 2)
        selected = result['selection_hud']
        self.assertEqual((selected['hud_matched_roster_slot'], selected['tile_xy']), (6, [26, 20]))
        self.assertEqual(selected['hud_matched_world_actor'], origin['world']['units'][6])
        self.assertEqual(selected['hud_matched_world_actor']['home_slot'], 2)
        self.assertEqual(selected['details']['moves']['label'], 'MOVES: 2')
        self.assertEqual(selected['tile_glyph_bounds'], [194, 516, 232, 525])

    def setUp(self):
        case, = pilot.read_json(pilot.CASES)['cases']
        self.spec = case['input']
        _, self.source, self.opening, self.stack, self.tab, self.transcript = pilot.frozen_boundary(self.spec)
        self.world = self.opening['world']

    def test_exact_frozen_invocation_and_guarded_measured_click(self):
        self.assertEqual(self.source['save_checkpoints'], 5)
        self.assertEqual(self.stack['input_viewport_point'], [337, 159])
        self.assertEqual(self.opening['camera']['target_tile_xy'], [28, 22])
        action = self.spec['activation']
        row, = [row for row in self.stack['paint']['rows'] if row.get('label') == action['menu_row']]
        self.assertEqual((row['bounds'], row['shortcut']), ([338, 259, 540, 273], 'A'))
        driver = Mock()
        self.assertEqual(pilot.CROSS.perform(driver, action, self.stack), [395, 266])
        driver.click.assert_called_once_with(395, 266)
        driver.reset_mock()
        with self.assertRaises(ProtocolError):
            pilot.CROSS.perform(driver, dict(action, point=[395, 273]), self.stack)
        driver.click.assert_not_called()

    def test_same_prototype_distinguished_by_observed_tile_and_home(self):
        loaded = pilot.match_rover(self.world, [28, 22], 'UNITY ROVER', 'BUNKER 118')
        unspent = pilot.match_rover(self.world, self.tab['locations']['tile_xy'], 'UNITY ROVER', 'IRONHOLM')
        self.assertEqual((loaded['slot'], loaded['moves_spent']), (2, 3))
        self.assertEqual((unspent['slot'], unspent['moves_spent']), (6, 0))
        self.assertEqual(unspent['owner'], loaded['owner'])
        with self.assertRaises(pilot.VisionError):
            pilot.match_rover(self.world, [26, 20], 'UNITY ROVER', 'BUNKER 118')
        duplicate = dict(self.world, units=[*self.world['units'], dict(unspent, slot=99)])
        with self.assertRaises(pilot.VisionError):
            pilot.match_rover(duplicate, [26, 20], 'UNITY ROVER', 'IRONHOLM')

    def test_hud_coordinate_reader_preserves_only_known_ocr_alias(self):
        self.assertEqual(pilot.read_tile('(28,22)'), [28, 22])
        self.assertEqual(pilot.read_tile('26,2C'), [26, 20])
        with self.assertRaises(pilot.VisionError):
            pilot.read_tile('28,2C')

    def test_open_popup_blocks_result_readiness(self):
        with patch.object(pilot.CROSS, 'surface', return_value=self.stack['paint']['bounds']) as surface:
            with self.assertRaisesRegex(pilot.VisionError, 'context is still open'):
                pilot.require_menu_closed(None, self.stack, self.transcript)
            surface.assert_called_once_with(None, 338, 12)
            surface.side_effect = pilot.VisionError('context fill absent')
            pilot.require_menu_closed(None, self.stack, self.transcript)
