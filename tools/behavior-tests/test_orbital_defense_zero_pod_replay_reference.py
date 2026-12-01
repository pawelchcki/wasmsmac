"""Check the recorded original Orbital Attack View zero-pod guard without game assets."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import orbital_defense_zero_pod_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-orbital-defense-zero-pod-replay.json')


class OrbitalDefenseZeroPodReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_pinned_original_save_and_uninterrupted_audit(self):
        ref = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(ref['engine_version'], 'wine-11.20')
        self.assertEqual(ref['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(ref['replay_source'], self.fixture['save'])
        self.assertEqual(ref['source_seal'], self.fixture['source_seal'])
        self.assertEqual(ref['uninterrupted_audit'], self.fixture['uninterrupted_audit'])
        self.assertEqual(contract.elements(self.output['load']['selector'])['file-row']['bounds'], [359, 230, 664, 246])
        contract.validate(self.output, self.fixture)

    def test_denial_has_actual_action_and_modal_acknowledgment(self):
        point = self.points['denied']
        message = contract.elements(point)
        self.assertEqual(point['modal'], 2)
        self.assertEqual(message['notice-title']['bounds'], [428, 298, 592, 308])
        self.assertEqual(message['notice-message']['bounds'], [388, 325, 843, 337])
        self.assertEqual(message['notice-message']['label'], contract.NOTICE)
        self.assertEqual(message['ok']['bounds'], [182, 454, 840, 474])
        self.assertEqual(self.points['lab-focused']['pointer_input']['click_viewport_point'], [510, 487])
        self.assertEqual(point['pointer_input']['click_viewport_point'], [511, 464])

    def test_both_target_rows_remain_focused_through_round_trip(self):
        start = contract.elements(self.points['attack-opened'])
        self.assertFalse(start['hive-target']['selected'])
        self.assertNotIn('lab-target', start)
        focus = contract.elements(self.points['hive-focused'])
        self.assertTrue(focus['hive-target']['selected'])
        self.assertFalse(focus['lab-target']['selected'])
        for key in ('lab-focused', 'acknowledged', 'attack-reopened'):
            items = contract.elements(self.points[key])
            self.assertTrue(items['hive-target']['selected'] and items['lab-target']['selected'])
            self.assertEqual(items['attack']['bounds'], [265, 477, 759, 497])

    def test_ground_state_and_all_satellite_cells_hold(self):
        ground = self.output['ground']
        self.assertEqual(ground['native_counts'], {'factions': 7, 'cities': 41, 'actors': 300, 'tiles': 1600})
        self.assertEqual({point['ground_sha256'] for point in self.points.values()}, {ground['native_payload_sha256']})
        before, after = (self.points[key] for key in ('summary-before', 'summary-after'))
        self.assertEqual(before['satellite_rows'], after['satellite_rows'])
        self.assertEqual(contract.elements(before)['faction-1-defense']['bounds'], [668, 126, 685, 135])
        self.assertEqual(contract.elements(after)['faction-2-hydroponics']['bounds'], [368, 175, 373, 184])
        self.assertEqual(len([v for v in after['locations']['elements'] if v['id'].startswith('faction-')]), 42)
        self.assertEqual(self.points['returned-map']['modal'], 0)
        self.assertEqual(self.points['loaded-map']['locations'], self.points['returned-map']['locations'])

    def test_mutated_guard_world_or_visible_ui_fails(self):
        for phase, mutate in (
            ('denied', lambda point: point.update(modal=1)),
            ('summary-after', lambda point: point['satellite_rows'][1]['counters'].update(hydroponics=4)),
            ('attack-reopened', lambda point: contract.elements(point)['lab-target'].update(selected=False)),
            ('returned-map', lambda point: point.update(ground_sha256='0' * 64)),
        ):
            with self.subTest(phase=phase):
                output = deepcopy(self.output)
                mutate(next(point for point in output['trace'] if point['id'] == phase))
                with self.assertRaises(ProtocolError):
                    contract.validate(output, self.fixture)

    def test_location_index_includes_measured_orbital_controls_and_ground_sites(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for label, rect, phase in (
            ('HIVE', [13, 599, 236, 619], 'hive-focused'),
            ('SKY HYDROPONICS LAB', [788, 599, 1011, 619], 'attack-reopened'),
            ('OK', [182, 454, 840, 474], 'denied'),
        ):
            self.assertTrue(any(row['checkpoint'] == phase and row.get('label') == label and
                                row.get('bounds') == rect and row['viewport_size'] == [1024, 768] for row in index))
        self.assertTrue(any(row['checkpoint'] == 'denied' and row.get('point') == [511, 464] for row in index))
        self.assertTrue(any(row.get('point') == [14, 60] and row['space'] == 'original-map-tile' for row in index))
        clicks = [row for row in index if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        expected = {
            f'/observations/0/output/trace/{i}/pointer_input/click_viewport_point': (
                stage['id'], stage['pointer_input']['click_viewport_point'])
            for i, stage in enumerate(self.output['trace']) if 'pointer_input' in stage
        }
        self.assertEqual(len(clicks), 11)
        self.assertEqual({row['pointer']: (row['checkpoint'], row['point']) for row in clicks}, expected)
        self.assertTrue(all(row['viewport_size'] == [1024, 768] for row in clicks))


if __name__ == '__main__':
    unittest.main()
