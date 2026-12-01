"""Check the recorded original TRACE930 Yang hover and hail without installed assets."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import t930_yang_commlink_hail_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-t930-yang-commlink-hail.json')


class Trace930YangHailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_fresh_original_save_and_repeated_prefix(self):
        ref = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(ref['engine_version'], 'wine-11.20')
        self.assertEqual(ref['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(ref['replay_source'], self.fixture['save'])
        self.assertEqual(ref['commlink_prefix'], self.fixture['commlink_prefix'])
        self.assertEqual(self.output['baseline_comparison'], {'same_reloaded_ground_as_quit_case': True,
                                                               'same_reloaded_open_contacts_as_quit_case': True})
        contract.validate(self.output, self.fixture)

    def test_hover_first_and_single_actual_click_leave_the_same_highlight(self):
        opened, hovered, result = (self.points[name] for name in ('commlink-open', 'yang-hovered', 'hail-result'))
        first, second, third = (contract.elements(state) for state in (opened, hovered, result))
        self.assertEqual(opened['pointer_motion'], {'control': 'yang', 'hover_viewport_point': [924, 373]})
        self.assertEqual(hovered['pointer_input'], {'control': 'yang', 'click_viewport_point': [924, 373]})
        self.assertFalse(first['yang']['highlighted'])
        self.assertEqual(second['yang'], third['yang'])
        self.assertTrue(third['yang']['highlighted'])
        self.assertEqual(second['yang-row-highlight'], third['yang-row-highlight'])
        self.assertEqual(third['yang-row-highlight']['bounds'], [887, 363, 1024, 381])

    def test_sampled_call_controls_are_idle_and_single_click_closes_commlink(self):
        self.assertEqual(self.output['hail_readback'], {
            'minimum_elapsed_ms': 6000, 'sampled_diplomacy_controls': [{**contract.IDLE, 'contacts_visible': True}]})
        self.assertEqual(self.points['hail-result']['pointer_input'],
                         {'control': 'commlink', 'click_viewport_point': [961, 539]})
        self.assertFalse(self.points['returned-map']['contacts_visible'])
        self.assertEqual({point['native_turn'] for point in self.points.values()}, {931})
        self.assertEqual({point['ground_sha256'] for point in self.points.values()},
                         {self.output['ground']['native_payload_sha256']})

    def test_wrong_click_or_late_modal_invalidates_the_record(self):
        for phase, change in (
            ('yang-hovered', lambda point: point['pointer_input'].update(click_viewport_point=[890, 373])),
            ('hail-result', lambda point: point['diplomacy_controls'].update(session=1)),
            ('returned-map', lambda point: point.update(contacts_visible=True)),
        ):
            with self.subTest(phase=phase):
                modified = deepcopy(self.output)
                change(next(p for p in modified['trace'] if p['id'] == phase))
                with self.assertRaises(ProtocolError):
                    contract.validate(modified, self.fixture)

    def test_location_index_includes_hover_click_and_native_actor(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for key in ('yang-hovered', 'hail-result'):
            self.assertTrue(any(row['checkpoint'] == key and row.get('bounds') == [887, 363, 1024, 381] and
                                row['viewport_size'] == [1024, 768] and row['element_state']['highlighted'] for row in index))
        clicks = [row for row in index if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        self.assertEqual([(row['checkpoint'], row['point']) for row in clicks], [
            ('loaded-map', [961, 539]), ('yang-hovered', [924, 373]), ('hail-result', [961, 539]),
        ])
        (hover,) = [row for row in index if row['pointer'].endswith('/pointer_motion/hover_viewport_point')]
        self.assertEqual((hover['checkpoint'], hover['point']), ('commlink-open', [924, 373]))
        unit = next(row for row in self.output['ground']['units'] if row['owner'] == 1)
        self.assertTrue(any(row.get('actor') == {'kind': 'unit', 'owner_slot': 1, 'native_slot': unit['runtime_id']} and
                            row.get('point') == [unit['x'], unit['y']] for row in index))


if __name__ == '__main__':
    unittest.main()
