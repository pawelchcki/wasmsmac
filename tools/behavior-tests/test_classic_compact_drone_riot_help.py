"""Offline checks for the original compact Classic Drone Riot Details."""

import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from protocol import ProtocolError


# The inherited transport resolves its runtime path at import. These tests
# exercise only frozen references and mock readers.
with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': os.environ.get(
        'SMAC_UI_WINDOWS_PYTHON_ROOT', str(Path(__file__).parent))}):
    from ui import classic_compact_drone_riot_help_original as pilot


class ClassicCompactDroneRiotHelpTests(unittest.TestCase):
    def setUp(self):
        case, = pilot.read_json(pilot.CASES)['cases']
        self.spec = case['input']
        _, self.source, self.prefix, _, self.help = pilot.frozen_boundary(self.spec)
        self.command = self.spec['command']

    def test_frozen_classic_prefix_and_crossfire_witness(self):
        self.assertEqual(self.source['save_checkpoints'], 5)
        self.assertEqual(self.source['launch_checkpoints'], 7)
        menu = next(item for item in self.prefix[0]['locations']['elements'] if item['id'] == 'menu')
        header = next(item for item in self.prefix[1]['locations']['headers'] if item['label'] == 'HELP')
        self.assertEqual(menu['bounds'], [10, 363, 116, 377])
        self.assertEqual(header['bounds'], [5, 325, 134, 342])
        self.assertEqual(self.help['rows'][23]['label'], self.command)
        self.assertEqual(self.help['rows'][23]['bounds'], [139, 323, 361, 337])

    def test_live_row_is_derived_from_paint_and_used_for_the_click(self):
        witness = self.help['rows'][23]
        body = [141, 1, 363, 379]
        command = dict(witness, bounds=[141, 323, 363, 337])
        with patch.object(pilot.compact, 'root_headers', return_value=[]), \
                patch.object(pilot.compact, 'child_surface', return_value=body), \
                patch.object(pilot.compact, 'child_panel', return_value={'rows': [command]}):
            actual = pilot.read_help(None, self.help, self.command)
        driver = Mock()
        self.assertEqual(pilot.click_measured(driver, actual['command']['bounds']), [252, 330])
        driver.click.assert_called_once_with(252, 330)

    def test_incomplete_cascade_never_reaches_row_reader(self):
        with patch.object(pilot.compact, 'root_headers'), \
                patch.object(pilot.compact, 'child_surface', return_value=[139, 1, 361, 365]), \
                patch.object(pilot.compact, 'child_panel') as rows:
            with self.assertRaisesRegex(pilot.VisionError, 'complete row count'):
                pilot.read_help(None, self.help, self.command)
            rows.assert_not_called()

    def test_invalid_click_and_open_cascade_never_reach_city_reader(self):
        driver = Mock()
        with self.assertRaises(ProtocolError):
            pilot.click_measured(driver, [100, 100, 801, 150])
        driver.click.assert_not_called()
        with patch.object(pilot.compact, 'child_surface', return_value=[10, 10, 60, 60]), \
                patch.object(pilot.city, 'city_view') as city_view:
            with self.assertRaisesRegex(pilot.VisionError, 'cascade remains open'):
                pilot.read_result(None, None, {'bounds': [10, 10, 60, 60]}, {})
            city_view.assert_not_called()

    def test_result_uses_original_resource_city_reader(self):
        with patch.object(pilot.compact, 'child_surface', return_value=None), \
                patch.object(pilot.city, 'city_view', return_value={'selected_tab': 'RESOURCE', 'elements': []}) as city_view, \
                patch.object(pilot.paint, 'Paint', return_value=Mock(elements=[{'id': 'guide'}])):
            opening = {'name': 'Sparta Command'}
            self.assertEqual(pilot.read_result(None, None, {'bounds': [10, 10, 60, 60]}, opening),
                             {'selected_tab': 'RESOURCE', 'elements': [{'id': 'guide'}]})
            city_view.assert_called_once_with(None, None, opening, 'RESOURCE')

    def test_exact_original_help_rows_tour_and_return(self):
        suite = pilot.read_json(pilot.CASES)
        archive = pilot.read_json(pilot.UI / 'observations/smac-gog-classic-compact-drone-riot-help.json')
        original, = pilot.validate_observations(archive, suite).values()
        self.assertEqual(archive['repeat'], 2)
        self.assertEqual(archive['reference']['adapter_sha256'], pilot.fingerprint())
        trace = {step['id']: step for step in original['trace']}
        help_menu = trace['help']['paint']
        self.assertEqual(help_menu['frame_bounds'], [139, 0, 361, 380])
        self.assertEqual(len(help_menu['rows']), 27)
        self.assertEqual(help_menu['rows'][23]['bounds'], [139, 323, 361, 337])
        self.assertEqual(help_menu['rows'][23]['label'], 'DRONE RIOT DETAILS')
        result = trace['result']
        self.assertEqual(result['input_viewport_point'], [250, 330])
        self.assertEqual(result['paint']['city']['tile_xy'], [22, 26])
        self.assertEqual(result['paint']['city']['name'], 'Sparta Command')
        guide = {item['id']: item for item in result['paint']['elements']}
        self.assertEqual(guide['continue-tour']['bounds'], [24, 179, 222, 199])
        self.assertEqual(guide['end-tour']['bounds'], [226, 179, 424, 199])
        self.assertEqual(len([name for name in guide if name.startswith('drone-riot-topic-line-')]), 5)
        self.assertEqual(trace['tour-ended']['input_viewport_point'], [325, 189])
        self.assertFalse(any(item['id'] == 'guide' for item in trace['tour-ended']['paint']['elements']))
        self.assertEqual(trace['returned-map']['input_viewport_point'], [499, 364])
        for step in trace.values():
            self.assertEqual(step['world'], trace['map']['world'])
            self.assertEqual(step['camera'], trace['map']['camera'])
