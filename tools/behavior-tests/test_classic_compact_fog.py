"""Check the private Classic Fog of War's frozen prefix and guarded input."""

import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from compare import read_json
from protocol import ProtocolError


# The inherited Windows input module resolves this at import. These tests
# exercise only frozen records and mock input, so no Windows runtime is used.
with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': str(Path(__file__).parent)}):
    from ui import classic_compact_fog_original as pilot


class ClassicCompactFogTests(unittest.TestCase):
    def setUp(self):
        _, self.source, self.boundary = pilot.frozen_boundary()
        case, = read_json(pilot.CASES)['cases']
        self.spec = case['input']

    def test_prefix_stops_at_first_confirmed_save(self):
        source_case, = read_json(pilot.CLASSIC.saved.CASES)['cases']
        count = self.spec['source_checkpoints']
        self.assertEqual(self.spec['source_case'], source_case['id'])
        self.assertEqual(count, self.source['save_checkpoints'])
        self.assertEqual(source_case['input']['launch_checkpoints'], self.source['launch_checkpoints'])
        steps = source_case['input']['steps'][:count]
        self.assertEqual([step['id'] for step in steps if step.get('save_confirmed')], [steps[-1]['id']])
        self.assertEqual(self.boundary['camera']['target_tile_xy'], [28, 22])

    def test_opening_and_footer_clicks_use_frozen_viewport_paint(self):
        driver = Mock()
        steps = {step['id']: step for step in self.spec['steps']}
        for phase in ('draft-on', 'committed-on', 'restored'):
            with self.subTest(phase=phase):
                step = steps[phase]
                self.assertEqual(pilot.preferences.perform(driver, step, self.boundary), step['point'])
                driver.click.assert_called_with(*step['point'])
        driver.reset_mock()
        bad = dict(steps['draft-on'], point=[323, 22])
        with self.assertRaises(ProtocolError):
            pilot.preferences.perform(driver, bad, self.boundary)
        driver.click.assert_not_called()

    def test_panel_guard_accepts_only_the_requested_fog_state(self):
        frozen = self.boundary['paint']
        with patch.object(pilot.preferences, 'panel', return_value=frozen):
            self.assertIs(pilot.read_panel(None, None, False, frozen), frozen)
            with self.assertRaises(pilot.VISION_ERROR):
                pilot.read_panel(None, None, True, frozen)
        toggled = dict(frozen, rows=[dict(row, checked=True) if row['label'] == pilot.FOG else row
                                    for row in frozen['rows']])
        with patch.object(pilot.preferences, 'panel', return_value=toggled):
            self.assertIs(pilot.read_panel(None, None, True, frozen), toggled)

    def test_samples_preserve_bounds_and_hash_observed_bytes(self):
        image = Mock()
        image.crop.side_effect = lambda box: Mock(tobytes=lambda: bytes((box[0] // 80, box[1])))
        samples = pilot.paint_samples(image)
        self.assertEqual(len(samples), 20)
        self.assertEqual(samples[0]['bounds'], [0, 0, 80, 80])
        self.assertEqual(samples[-1]['bounds'], [720, 80, 800, 144])
        self.assertEqual(len({sample['rgb_sha256'] for sample in samples}), 20)

    def test_exact_original_toggle_changes_sampled_map_and_restores_it(self):
        suite = pilot.read_json(pilot.CASES)
        archive = pilot.read_json(pilot.UI / 'observations/smac-gog-classic-compact-fog.json')
        output, = pilot.validate_observations(archive, suite).values()
        self.assertEqual(archive['repeat'], 2)
        self.assertEqual(archive['reference']['adapter_sha256'], pilot.fingerprint())
        self.assertEqual((output['space'], output['size']), ('viewport-pixels-top-left', [800, 600]))
        trace = {step['id']: step for step in output['trace']}
        baseline = trace['before']
        for step in trace.values():
            self.assertEqual(step['world'], baseline['world'])
            self.assertEqual(step['camera'], baseline['camera'])
        for label, checked in [('open-off', False), ('draft-on', True), ('reopen-on', True),
                               ('draft-off', False), ('reopen-off', False)]:
            row, = [item for item in trace[label]['paint']['rows'] if item['label'] == pilot.FOG]
            self.assertEqual(row['checkbox_bounds'], [306, 13, 324, 31] if checked else [307, 14, 323, 30])
            self.assertIs(row['checked'], checked)
        initial = baseline['paint']['samples']
        active = trace['committed-on']['paint']
        changed = [observed['bounds'] for original, observed in zip(initial, active['samples'], strict=True)
                   if observed['rgb_sha256'] != original['rgb_sha256']]
        self.assertEqual(active['changed_sample_bounds'], changed)
        self.assertEqual(len(changed), 11)
        self.assertEqual(changed[0], [80, 0, 160, 80])
        self.assertEqual(changed[-1], [400, 80, 480, 144])
        for label in ('committed-off', 'restored'):
            self.assertEqual(trace[label]['paint']['samples'], initial)
            self.assertEqual(trace[label]['paint']['changed_sample_bounds'], [])
