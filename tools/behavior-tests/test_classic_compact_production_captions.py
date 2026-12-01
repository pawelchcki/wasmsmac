"""Offline checks for the original compact Classic production-caption pilot."""

import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from protocol import ProtocolError


# Inherited input code resolves this path at import. Tests use frozen data
# and mocks only, so no Windows runtime is needed.
with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': os.environ.get(
        'SMAC_UI_WINDOWS_PYTHON_ROOT', str(Path(__file__).parent))}):
    from ui import classic_compact_production_captions_original as pilot


class ClassicCompactProductionCaptionsTests(unittest.TestCase):
    def test_exact_original_production_captions_toggle_and_restore(self):
        suite = pilot.read_json(pilot.CASES)
        archive = pilot.read_json(pilot.UI / 'observations/smac-gog-classic-compact-production-captions.json')
        original, = pilot.validate_observations(archive, suite).values()
        self.assertEqual(archive['repeat'], 2)
        self.assertEqual(archive['reference']['adapter_sha256'], pilot.fingerprint())
        self.assertEqual((original['space'], original['size']), ('viewport-pixels-top-left', [800, 600]))
        trace = {step['id']: step for step in original['trace']}
        before = trace['map-before']
        start = before['paint']['captions']
        off = trace['commit-off']['paint']['captions']
        self.assertEqual(trace['commit-on']['paint']['captions'], start)
        self.assertEqual([row for row in off if row['kind'] == 'title'],
                         [row for row in start if row['kind'] == 'title'])
        self.assertEqual([(row['city'], row['ink_pixels'], row['ink_bounds']) for row in off if row['kind'] == 'project'],
                         [('Bunker 118', 0, None), ('Ironholm', 2, [236, 234, 238, 236])])
        for step in trace.values():
            self.assertEqual(step['world'], before['world'])
            self.assertEqual(step['camera'], before['camera'])
        for phase, checked in [('open-on', True), ('draft-off', False), ('reopen-off', False), ('draft-on', True)]:
            row, = [item for item in trace[phase]['paint']['rows'] if item['label'] == pilot.PRODUCTION]
            self.assertIs(row['checked'], checked)
            self.assertEqual(row['checkbox_bounds'], [306, 133, 324, 151] if checked else [307, 134, 323, 150])

    def setUp(self):
        case, = pilot.read_json(pilot.CASES)['cases']
        self.spec = case['input']
        _, self.source, self.map, self.panel = pilot.frozen_boundary(self.spec)

    def test_frozen_profile_and_target_caption_regions(self):
        self.assertEqual(self.source['save_checkpoints'], 5)
        self.assertEqual(self.map['camera']['target_tile_xy'], [28, 22])
        row, = [row for row in self.panel['paint']['rows'] if row['label'] == pilot.PRODUCTION]
        self.assertTrue(row['checked'])
        self.assertEqual(row['checkbox_bounds'], [306, 133, 324, 151])
        regions = pilot.caption_regions(self.map['paint']['cities'])
        self.assertEqual(len(regions), 5)
        self.assertEqual([(r['city'], r['sample_bounds']) for r in regions if r['kind'] == 'project'], [
            ('Bunker 118', [478, 197, 577, 208]), ('Ironholm', [142, 225, 241, 236]),
        ])

    def test_live_toggle_and_ok_use_measured_faces(self):
        steps = {step['id']: step for step in self.spec['steps']}
        driver = Mock()
        for phase in ('draft-off', 'commit-off'):
            step = steps[phase]
            self.assertEqual(pilot.preferences.perform(driver, step, self.panel), step['point'])
            driver.click.assert_called_with(*step['point'])
        driver.reset_mock()
        with self.assertRaises(ProtocolError):
            pilot.preferences.perform(driver, dict(steps['draft-off'], point=[315, 151]), self.panel)
        driver.click.assert_not_called()

    def test_checkbox_guard_does_not_allow_base_names_to_change(self):
        frozen = self.panel['paint']
        changed = dict(frozen, rows=[dict(row, checked=False) if row['label'] == pilot.PRODUCTION else row
                                    for row in frozen['rows']])
        with patch.object(pilot.preferences, 'panel', return_value=changed) as live:
            self.assertIs(pilot.read_panel(None, None, False, frozen), changed)
            live.assert_called_with(None, None, 'map', names=True)
            with self.assertRaises(pilot.VisionError):
                pilot.read_panel(None, None, True, frozen)
            live.return_value = dict(changed, rows=[
                dict(row, checked=False) if row['label'] == 'SHOW BASE NAMES.' else row
                for row in changed['rows']
            ])
            with self.assertRaises(pilot.VisionError):
                pilot.read_panel(None, None, False, frozen)

    def test_caption_measurement_distinguishes_removed_shifted_and_restored_ink(self):
        region = {'sample_bounds': [100, 200, 103, 202]}
        opening = bytes([1, 0, 0, 0, 1, 0])
        removed = pilot.measure_caption(region, bytes(6), opening)
        shifted = pilot.measure_caption(region, bytes([0, 1, 0, 0, 0, 1]), opening)
        restored = pilot.measure_caption(region, opening, opening)
        self.assertIsNone(removed['ink_bounds'])
        self.assertEqual(removed['ink_pixels'], 0)
        self.assertEqual(shifted['ink_bounds'], [101, 200, 103, 202])
        self.assertEqual(shifted['ink_pixels'], restored['ink_pixels'])
        self.assertEqual(shifted['matching_opening_ink_pixels'], 0)
        self.assertEqual(restored['matching_opening_ink_pixels'], 2)
        self.assertNotEqual(shifted['ink_mask_sha256'], restored['ink_mask_sha256'])
