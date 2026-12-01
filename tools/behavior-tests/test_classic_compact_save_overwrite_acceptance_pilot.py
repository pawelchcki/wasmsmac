"""Asset-free checks for the original compact Classic overwrite acceptance pilot."""

from copy import deepcopy
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from protocol import ProtocolError

ROOT = Path(__file__).resolve().parent
with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': os.environ.get(
        'SMAC_UI_WINDOWS_PYTHON_ROOT', str(ROOT))}):
    from ui import classic_compact_save_overwrite_acceptance_pilot_original as pilot


class ClassicCompactSaveOverwriteAcceptancePilotTests(unittest.TestCase):
    def test_exact_refusal_archive_authorizes_only_the_measured_owned_ok(self):
        _, case, points = pilot.refusal_witness()
        self.assertEqual(case, {'drive': 'L', 'filename': 'REEF.SAV'})
        frozen = points['overwrite-warning']['paint']
        selected = pilot.affirmative_face(frozen, frozen, r'L:\REEF.SAV')
        self.assertEqual(selected['glyph']['text'], 'OK')
        self.assertEqual(selected['bounds'], [239, 149, 397, 169])
        self.assertEqual(frozen['refusal']['glyph']['text'], 'CANCEL')
        self.assertNotEqual(selected, frozen['refusal'])
        with self.assertRaises(ProtocolError):
            pilot.affirmative_face(frozen, frozen, r'C:\REEF.SAV')
        changed = deepcopy(frozen)
        changed['controls'][0]['bounds'][0] += 1
        with self.assertRaises(pilot.VisionError):
            pilot.affirmative_face(changed, frozen, r'L:\REEF.SAV')

    def test_title_and_warning_target_cannot_be_substituted(self):
        _, _, points = pilot.refusal_witness()
        start = points['overwrite-warning']['paint']
        wrong_title = deepcopy(start)
        wrong_title['title']['label'] = 'SAVE'
        with self.assertRaises(pilot.VisionError):
            pilot.affirmative_face(wrong_title, start, r'L:\REEF.SAV')
        wrong_path = deepcopy(start)
        wrong_path['prompt']['label'] = 'REEF.SAV ALREADY EXISTS. OVERWRITE?'
        with self.assertRaises(ProtocolError):
            pilot.affirmative_face(wrong_path, start, r'L:\REEF.SAV')

    def test_native_zoom_and_fresh_camera_outcomes_are_independent(self):
        _, _, points = pilot.refusal_witness()
        old = points['saved-map']['camera']
        changed = dict(old, zoom_factor=2, pixels_per_tile_xy=[112, 56], pixels_per_half_tile_xy=[56, 28],
                       top_left_tile_xy=[22, 12])
        self.assertTrue(pilot.zoom_witness(old, changed))
        self.assertFalse(pilot.zoom_witness(old, old))
        self.assertFalse(pilot.zoom_witness(old, dict(changed, target_tile_xy=[32, 20])))
        self.assertEqual(pilot.fresh_camera_result(old, changed, changed), 'matches-second-camera')
        self.assertEqual(pilot.fresh_camera_result(old, changed, old), 'matches-first-camera')
        self.assertEqual(pilot.fresh_camera_result(old, changed, dict(old, zoom_factor=1)), 'different-camera')
