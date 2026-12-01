"""Asset-free checks for guarded Classic build-popup row actions."""

import os
from pathlib import Path
import unittest
from unittest.mock import patch

from compare import read_json, validate_observations
from protocol import ProtocolError

ROOT = Path(__file__).resolve().parent
with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': os.environ.get(
        'SMAC_UI_WINDOWS_PYTHON_ROOT', str(ROOT))}):
    from ui import classic_compact_message_actions_pilot_original as pilot


class ClassicCompactMessageActionsPilotTests(unittest.TestCase):
    def test_only_unique_measured_requested_row_can_receive_input(self):
        erase = {'label': 'ERASE MESSAGE', 'bounds': [413, 457, 500, 466],
                 'sampled_face_bounds': [402, 451, 525, 472]}
        zoom_erase = {'label': 'ZOOM AND ERASE', 'bounds': [413, 483, 504, 493],
                      'sampled_face_bounds': [402, 479, 525, 499]}
        popup = {'rows': [erase, zoom_erase]}
        self.assertIs(pilot.row_input(popup, 'ERASE MESSAGE'), erase)
        self.assertIs(pilot.row_input(popup, 'ZOOM AND ERASE'), zoom_erase)
        with self.assertRaises(pilot.VisionError):
            pilot.row_input({'rows': [erase, erase]}, 'ERASE MESSAGE')
        with self.assertRaises(pilot.VisionError):
            pilot.row_input({'rows': [dict(erase, bounds=[401, 457, 500, 466])]}, 'ERASE MESSAGE')

    def test_prefix_must_be_ordered_and_bind_all_three_rows(self):
        case, = pilot.read_json(pilot.prefix.CASES)['cases']
        trace = [{'id': name} for name in ('before-buttons', 'after-I', 'after-M')]
        popup = {'id': 'build-caption-click',
                 'paint': {'rows': [{'label': label} for label in pilot.prefix.POPUP_CAPTIONS]}}
        trace += [popup, {'id': 'popup-escape'}]
        record = {'size': [800, 600], 'stop_reason': 'popup_opened_and_dismissed', 'trace': trace}
        with patch.object(pilot.prefix, 'trace_record', return_value=({}, {case['id']: record})):
            _, _, accepted = pilot.accepted_popup(None)
            self.assertEqual(list(accepted), ['before-buttons', 'after-I', 'after-M', 'build-caption-click'])
            popup['paint']['rows'].pop(1)
            with self.assertRaises(ProtocolError):
                pilot.accepted_popup(None)

    def test_city_reader_preserves_observed_tab_without_assuming_resource(self):
        observed = {'selected_tab': 'PSYCH'}
        with patch.object(pilot.city, 'city_view', side_effect=[
                pilot.VisionError('not Resource'), pilot.VisionError('not Support'), observed]) as read:
            self.assertIs(pilot.city_surface(None, None, {}), observed)
            self.assertEqual([call.args[-1] for call in read.call_args_list], ['RESOURCE', 'SUPPORT', 'PSYCH'])

    def test_separate_fixtures_request_only_live_erase_branches(self):
        cases = pilot.read_json(pilot.CASES)['cases']
        self.assertEqual([case['input']['action'] for case in cases], ['ERASE MESSAGE', 'ZOOM AND ERASE'])


class ClassicCompactMapMessageActionObservationTest(unittest.TestCase):
    def test_exact_erase_and_original_city_zoom_keep_message_erased(self):
        root = Path(__file__).parent / 'ui'
        suite = read_json(root / 'cases/classic-compact-message-actions-pilot.json')
        record = read_json(root / 'observations/smac-gog-classic-compact-message-actions.json')
        observed = validate_observations(record, suite)
        self.assertEqual(record['repeat'], 2)
        for branch, count in (('erase-message', 6), ('zoom-and-erase', 7)):
            output = observed[f'classic-compact-build-{branch}-800']
            points = {row['id']: row for row in output['trace']}
            original = points['before-buttons']
            self.assertEqual((len(points), output['terrain_census']['tile_count']), (count, 1152))
            for row in points.values():
                self.assertEqual((row['world'], row['camera']['target_tile_xy']), (original['world'], [30, 20]))
            self.assertIsNone(points['verify-with-M']['paint']['map']['build_lines'])
            result = points['action-result']
            if branch == 'erase-message':
                self.assertEqual((result['input_viewport_point'], result['paint']['surface']), ([448, 448], 'map'))
                self.assertIsNone(result['paint']['map']['build_lines'])
            else:
                self.assertEqual((result['input_viewport_point'], result['paint']['surface']), ([449, 461], 'bunker-city'))
                city = result['paint']['city']
                self.assertEqual((city['city']['name'], city['city']['tile_xy'], city['selected_tab']),
                                 ('Bunker 118', [30, 20], 'RESOURCE'))
                close, = [r for r in city['elements'] if r['id'] == 'close-city']
                self.assertEqual(close['bounds'], [410, 354, 588, 374])
                self.assertIsNone(points['city-ok-result']['paint']['map']['build_lines'])
