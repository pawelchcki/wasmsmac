"""Asset-free contracts for the original Classic warm Save message branch."""

import os
from pathlib import Path
import unittest
from unittest.mock import patch

from protocol import ProtocolError

ROOT = Path(__file__).resolve().parent
with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': os.environ.get(
        'SMAC_UI_WINDOWS_PYTHON_ROOT', str(ROOT))}):
    from ui import classic_compact_message_warm_save_pilot_original as pilot


class ClassicCompactMessageWarmSavePilotTests(unittest.TestCase):
    def test_only_accepted_ordered_warm_prefix_is_extracted(self):
        case, = pilot.read_json(pilot.persistence.CASES)['cases']
        names = ('before-buttons', 'after-I', 'intact-after-M', 'save-selector',
                 'save-field-empty', 'save-path', 'saved-map', 'fresh-load-selector')
        record = {'size': [800, 600], 'load_process': 'fresh',
                  'trace': [{'id': name} for name in names]}
        with patch.object(pilot.prefix, 'trace_record', return_value=({}, {case['id']: record})):
            _, spec, observed = pilot.accepted_save(None)
            self.assertEqual(list(observed), list(names[:-1]))
            self.assertEqual(spec, case['input'])
            record['trace'][4]['id'] = 'unverified-field'
            with self.assertRaises(ProtocolError):
                pilot.accepted_save(None)

    def test_status_mode_uses_observed_lines_or_known_information_paint(self):
        intact = {'build_lines': {'first': 'synthetic build'}, 'status_rows': [{'label': 'BUILD'}]}
        info = {'build_lines': None, 'status_rows': [{'label': 'INFORMATION'}]}
        saved = {'build_lines': None, 'status_rows': [{'label': 'SAVE INFORMATION'}]}
        self.assertEqual(pilot.status_mode(intact, intact, saved, info), 'verified-build-announcement')
        self.assertEqual(pilot.status_mode(saved, intact, saved, info), 'matches-observed-information-paint')
        self.assertEqual(pilot.status_mode(info, intact, saved, info), 'matches-observed-information-paint')
        unresolved = {'build_lines': None, 'status_rows': [{'label': None}]}
        self.assertEqual(pilot.status_mode(unresolved, intact, saved, info), 'unqualified-status-paint')
        self.assertEqual(pilot.status_mode(dict(unresolved, status_rows=[]), intact, saved, info),
                         'no-sampled-text-bands')

    def test_declared_case_uses_exact_accepted_private_path(self):
        case, = pilot.read_json(pilot.CASES)['cases']
        original, = pilot.read_json(pilot.persistence.CASES)['cases']
        self.assertEqual(case['input'], original['input'])

    def test_only_saved_map_rejection_writes_field_valued_private_diagnostic(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory(dir=ROOT) as folder_name:
            folder = Path(folder_name)
            path = folder / 'mismatched-checkpoint.json'
            expected = {'id': 'saved-map', 'paint': {'bounds': [1, 2], 'label': 'SYNTHETIC'}}
            accepted = {'id': 'saved-map', 'paint': {'bounds': (1, 2), 'label': 'SYNTHETIC'}}
            pilot.verify_save_checkpoint(expected, accepted, folder)
            self.assertFalse(path.exists())

            with self.assertRaises(pilot.ProtocolError):
                pilot.verify_save_checkpoint(dict(expected, id='save-path'),
                                             {'id': 'save-path', 'paint': {}}, folder)
            self.assertFalse(path.exists())

            rejected = {'id': 'saved-map', 'paint': {'bounds': (1, 3), 'label': 'DIFFERENT'}}
            with self.assertRaisesRegex(pilot.ProtocolError, 'saved-map checkpoint'):
                pilot.verify_save_checkpoint(expected, rejected, folder)
            self.assertEqual(pilot.read_json(path), {
                'checkpoint': 'saved-map',
                'differences': [
                    {'path': '$["paint"]["bounds"][1]', 'expected': 2, 'actual': 3},
                    {'path': '$["paint"]["label"]', 'expected': 'SYNTHETIC', 'actual': 'DIFFERENT'},
                ],
            })
