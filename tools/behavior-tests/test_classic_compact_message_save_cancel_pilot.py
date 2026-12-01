"""Asset-free checks for the original Classic Save Cancel message branch."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from protocol import ProtocolError

ROOT = Path(__file__).resolve().parent
with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': os.environ.get(
        'SMAC_UI_WINDOWS_PYTHON_ROOT', str(ROOT))}):
    from ui import classic_compact_message_save_cancel_pilot_original as pilot


class ClassicCompactMessageSaveCancelPilotTests(unittest.TestCase):
    def test_exact_accepted_selector_binds_the_original_cancel_face(self):
        _, replay = pilot.accepted_selector()
        self.assertEqual(list(replay), ['before-buttons', 'after-I', 'intact-after-M', 'save-selector'])
        self.assertIsNotNone(replay['intact-after-M']['paint']['build_lines'])
        selector = replay['save-selector']['paint']
        self.assertEqual(pilot.cancel_face(selector)['label'], 'CANCEL')
        self.assertNotEqual(pilot.cancel_face(selector)['bounds'], selector['controls']['ok']['bounds'])
        with self.assertRaises(pilot.VisionError):
            pilot.cancel_face({'controls': {'cancel': selector['controls']['ok']}})

    def test_save_byte_set_rejects_files_added_or_changed_under_auto(self):
        with TemporaryDirectory(dir=ROOT) as folder_name:
            directory = Path(folder_name)
            (directory / 'AUTO').mkdir()
            (directory / 'TRACE.SAV').write_bytes(b'synthetic input')
            auto = directory / 'AUTO' / 'TURN.SAV'
            auto.write_bytes(b'synthetic auto')
            expected = pilot.save_inventory(directory)
            self.assertEqual(sorted(expected), ['AUTO/TURN.SAV', 'TRACE.SAV'])
            pilot.verify_inventory(directory, expected)
            auto.write_bytes(b'changed')
            with self.assertRaises(ProtocolError):
                pilot.verify_inventory(directory, expected)
            auto.write_bytes(b'synthetic auto')
            (directory / 'REEF.SAV').write_bytes(b'unexpected write')
            with self.assertRaises(ProtocolError):
                pilot.verify_inventory(directory, expected)

    def test_return_requires_save_footer_to_clear(self):
        selector = {'controls': {'ok': {'label': 'OK'}, 'cancel': {'label': 'CANCEL'}}}
        with patch.object(pilot.save_route.compact.SETUP, 'button', side_effect=[
                pilot.VisionError('OK unavailable'), {'label': 'CANCEL'}]):
            with self.assertRaisesRegex(pilot.VisionError, 'footer still paints'):
                pilot.require_selector_closed(None, None, selector)
        with patch.object(pilot.save_route.compact.SETUP, 'button', side_effect=pilot.VisionError('no button')):
            pilot.require_selector_closed(None, None, selector)

    def test_three_original_first_map_variants_share_only_the_qualified_result(self):
        fixture = ROOT / 'ui/observations/smac-gog-classic-compact-save-cancel-first-map-variants.json'
        self.assertEqual(pilot.save_route.digest(fixture),
                         '8e60a6bd9a7fbbe87287b5acbcfc29c920af92457b36dd45a24fa5e01ecf0b20')
        samples = pilot.read_json(fixture)['first_map_variants']
        self.assertEqual([len(sample['rows']) for sample in samples], [5, 4, 0])
        self.assertEqual(samples[0]['rows'][:4], samples[1]['rows'])
        self.assertEqual(samples[0]['rows'][4]['label'], 'PLANETARY COUNCIL VOTES:')
        self.assertEqual(samples[0]['rows'][4]['bounds'], [274, 470, 389, 477])
        control = {'bounds': [511, 418, 531, 438]}
        for sample in samples:
            paint = {'map': {'build_lines': sample['build_lines'], 'status_rows': sample['rows'],
                             'controls': {'M': control}}}
            self.assertEqual(pilot.qualify_cancelled_map(paint),
                             {'save_selector_closed': True, 'build_lines': None, 'm_control': control})
        with self.assertRaises(pilot.VisionError):
            pilot.qualify_cancelled_map({'map': {'build_lines': {'line': 'synthetic'}, 'controls': {'M': control}}})
