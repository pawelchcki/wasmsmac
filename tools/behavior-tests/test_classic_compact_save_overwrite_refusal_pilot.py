"""Asset-free refusal and file safety checks for the compact Classic pilot."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from protocol import ProtocolError

ROOT = Path(__file__).resolve().parent
with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': os.environ.get(
        'SMAC_UI_WINDOWS_PYTHON_ROOT', str(ROOT))}):
    from ui import classic_compact_save_overwrite_refusal_pilot_original as pilot


class ClassicCompactSaveOverwriteRefusalPilotTests(unittest.TestCase):
    def test_refusal_is_distinct_from_the_affirmative_face(self):
        for labels in (('OK', 'CANCEL'), ('YES', 'NO')):
            left = {'bounds': [160, 180, 400, 200], 'glyph': {'text': labels[0]}}
            right = {'bounds': [403, 180, 640, 200], 'glyph': {'text': labels[1]}}
            self.assertIs(pilot.refusal_face([left, right]), right)
            with self.assertRaises(pilot.VisionError):
                pilot.refusal_face([right, left])
            with self.assertRaises(pilot.VisionError):
                pilot.refusal_face([left, dict(right, bounds=[390, 180, 640, 200])])

    def test_warning_requires_painted_same_file_prompt(self):
        warning = {'label': 'WARNING', 'bounds': [300, 103, 360, 116]}
        prompt = {'label': 'REEF.SAV ALREADY EXISTS. OVERWRITE?', 'bounds': [223, 134, 520, 149]}
        buttons = [
            {'bounds': [160, 155, 400, 175], 'glyph': {'text': 'OK'}},
            {'bounds': [403, 155, 640, 175], 'glyph': {'text': 'CANCEL'}},
        ]
        with patch.object(pilot.overwrite.stock.paint, 'shell', return_value=[149, 90, 650, 200]), \
                patch.object(pilot.prefix, 'lines', return_value=[warning, prompt]), \
                patch.object(pilot.guide, 'read_controls', return_value=buttons):
            result = pilot.warning_paint(None, None, None, 'REEF.SAV', r'L:\REEF.SAV')
            self.assertEqual(result['measured_shell'], [149, 90, 650, 200])
            self.assertEqual(result['prompt'], prompt)
            self.assertIs(result['refusal'], buttons[1])
            prompt['label'] = 'OTHER.SAV ALREADY EXISTS. OVERWRITE?'
            with self.assertRaises(pilot.VisionError):
                pilot.warning_paint(None, None, None, 'REEF.SAV', r'L:\REEF.SAV')

    def test_hash_and_owner_mapping_must_remain_exact(self):
        with TemporaryDirectory(dir=ROOT) as folder_name:
            directory = Path(folder_name)
            saves = directory / 'saves'
            saves.mkdir()
            path = saves / 'REEF.SAV'
            path.write_bytes(b'original synthetic save')
            mapping = directory / 'l:'
            mapping.symlink_to(saves, target_is_directory=True)
            expected = pilot.save_route.digest(path)
            pilot.guard_existing(mapping, path, expected)
            path.write_bytes(b'overwritten')
            with self.assertRaises(ProtocolError):
                pilot.guard_existing(mapping, path, expected)
            path.write_bytes(b'original synthetic save')
            mapping.unlink()
            mapping.symlink_to(directory, target_is_directory=True)
            with self.assertRaises(ProtocolError):
                pilot.guard_existing(mapping, path, expected)

    def test_accepted_warm_original_binds_calibrated_dedicated_path(self):
        _, spec, trace = pilot.accepted_warm()
        case, = pilot.read_json(pilot.CASES)['cases']
        self.assertEqual(spec, case['input'])
        self.assertEqual(trace['save-path']['paint']['field']['text']['label'], r'L:\REEF.SAV')

    def test_prefill_is_unresolved_after_independent_save_shell_check(self):
        palette = pilot.save_route.files.files
        sampled = {'text': 'REEF.SAY', 'bounds': [250, 297, 550, 314],
                   'reading': 'ocr-consensus',
                   'mask_sha256': 'c2368820ad19074e3d5af457be261021607001907423af0aa48f2cf616a1182d'}

        def palette_bounds(_image, scope, _colors):
            return {
                (248, 292, 552, 316): [250, 294, 550, 314],
                (245, 2, 554, 292): [246, 2, 553, 290],
                (249, 3, 270, 289): [252, 5, 266, 44],
            }[scope]

        controls = [{'label': 'OK', 'bounds': [251, 320, 398, 340]},
                    {'label': 'CANCEL', 'bounds': [401, 320, 548, 340]}]
        with patch.object(palette, 'bounds', side_effect=palette_bounds), \
                patch.object(pilot.prefix.compact, 'button', side_effect=controls), \
                patch.object(pilot.guide, 'glyph_measurement', return_value=sampled) as read:
            observed = pilot.repeat_selector(None, None)
        read.assert_called_once_with(None, None, (250, 294, 550, 316), {palette.BLUE})
        self.assertEqual(observed['field']['prefill'], {'path_identity': 'unresolved', 'blue_paint': sampled})

        with patch.object(palette, 'bounds', side_effect=pilot.VisionError('list unavailable')), \
                patch.object(pilot.guide, 'glyph_measurement') as read:
            with self.assertRaises(pilot.VisionError):
                pilot.repeat_selector(None, None)
            read.assert_not_called()

    def test_reopened_field_clear_never_uses_ocr_length(self):
        field = {'bounds': [250, 294, 550, 314], 'prefill': {'path_identity': 'unresolved'}}
        with patch.object(pilot.prefix, 'click', return_value=[400, 304]) as click, \
                patch.object(pilot.save_route, 'key') as key:
            self.assertEqual(pilot.clear_reopened_field(None, field), [400, 304])
        click.assert_called_once_with(None, field['bounds'])
        key.assert_called_once_with(None, 'End', *(['BackSpace'] * 32))

    def test_observer_guards_cannot_be_passed_as_positional_arguments(self):
        import ast

        tree = ast.parse(Path(pilot.__file__).read_text(encoding='utf-8'))
        observer, = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == 'observe']
        self.assertEqual([arg.arg for arg in observer.args.kwonlyargs],
                         ['point', 'accepted_checkpoint', 'expected_camera', 'qualify_seed'])
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == 'observe']
        for call in calls:
            with self.subTest(checkpoint=call.args[0].value):
                self.assertEqual(len(call.args), 2)
        cleared, = [call for call in calls if call.args[0].value == 'second-field-empty']
        self.assertEqual({keyword.arg: keyword.value.id for keyword in cleared.keywords},
                         {'point': 'field_point', 'expected_camera': 'initial_camera'})

    def test_seed_boundary_keeps_controls_without_matching_transient_paint(self):
        _, _, exact_prefix = pilot.accepted_warm()
        self.assertIn('save-path', exact_prefix)
        self.assertNotIn('saved-map', exact_prefix)
        controls = {'M': {'bounds': [511, 418, 531, 438]}, 'I': {'bounds': [511, 486, 531, 506]}}
        first = {'controls': controls, 'status_rows': [{'label': 'SYNTHETIC INFORMATION'}],
                 'build_lines': None, 'tooltip': None}
        second = {**first, 'status_rows': [], 'tooltip': {'label': 'SYNTHETIC TOOLTIP'}}
        self.assertEqual(pilot.qualified_seed_map(first), pilot.qualified_seed_map(second))
        self.assertEqual(pilot.qualified_seed_map(first),
                         {'surface': 'map', 'controls': controls, 'dedicated_seed_verified': True})
        self.assertEqual(first['status_rows'], [{'label': 'SYNTHETIC INFORMATION'}])

    def test_only_the_proven_unreadable_return_prefill_mask_is_excluded(self):
        from copy import deepcopy

        first_hash = '47c480fe23668b14fc6941c81ec21de607331206355d8a0f138151a0346a879b'
        second_hash = '215d5213c560ba4e9d13e4bd0f2c0e3490b370d1a180dbdadfbc7b12dd93cf9f'
        blue = {'bounds': [250, 294, 550, 314], 'reading': 'unavailable', 'mask_sha256': first_hash}
        first = {'surface': 'save-selector', 'selector': {
            'field': {'bounds': [250, 294, 550, 314],
                      'prefill': {'path_identity': 'unresolved', 'blue_paint': blue}},
            'controls': {'cancel': {'label': 'CANCEL'}},
        }}
        second = deepcopy(first)
        second['selector']['field']['prefill']['blue_paint']['mask_sha256'] = second_hash
        self.assertEqual(pilot.qualify_refusal_return(first), pilot.qualify_refusal_return(second))
        expected = deepcopy(first)
        del expected['selector']['field']['prefill']['blue_paint']['mask_sha256']
        self.assertEqual(pilot.qualify_refusal_return(first), expected)
        self.assertEqual(blue['mask_sha256'], first_hash)
        for changes in ({'bounds': [251, 294, 550, 314]},
                        {'reading': 'ocr-consensus', 'text': 'SYNTHETIC'}):
            other = deepcopy(second)
            other['selector']['field']['prefill']['blue_paint'].update(changes)
            self.assertEqual(pilot.qualify_refusal_return(other), other)
        self.assertEqual(pilot.qualify_refusal_return({'surface': 'map'}), {'surface': 'map'})

    def test_reopened_save_qualifies_only_the_two_witnessed_unresolved_readings(self):
        from copy import deepcopy

        first = {'field': {'bounds': [250, 294, 550, 314], 'prefill': {
            'path_identity': 'unresolved', 'blue_paint': {
                'bounds': [250, 297, 550, 314], 'reading': 'ocr-consensus',
                'text': 'REEF.SAY', 'mask_sha256': 'synthetic-first',
            },
        }}, 'controls': {'cancel': {'label': 'CANCEL'}}, 'file_list_bounds': [246, 2, 553, 290]}
        second = deepcopy(first)
        second['field']['prefill']['blue_paint'] = {
            'bounds': [250, 297, 550, 314], 'reading': 'unavailable', 'mask_sha256': 'synthetic-second',
        }
        projected = pilot.qualify_reopened_save(first)
        self.assertEqual(projected, pilot.qualify_reopened_save(second))
        expected = deepcopy(first)
        expected['field']['prefill']['blue_paint'] = {'bounds': [250, 297, 550, 314]}
        self.assertEqual(projected, expected)
        self.assertEqual(first['field']['prefill']['blue_paint']['text'], 'REEF.SAY')
        second['field']['prefill']['blue_paint']['bounds'][0] = 251
        self.assertNotEqual(pilot.qualify_reopened_save(second), projected)
        changed = deepcopy(first)
        changed['field']['prefill']['blue_paint']['text'] = 'SOMETHING ELSE'
        self.assertEqual(pilot.qualify_reopened_save(changed), changed)
        first['field']['prefill']['path_identity'] = 'verified'
        self.assertEqual(pilot.qualify_reopened_save(first), first)
