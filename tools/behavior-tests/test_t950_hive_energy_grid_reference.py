"""Check the recorded original Sparta Command Planetary Energy Grid route without assets."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import t950_hive_energy_grid_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-t950-hive-energy-grid.json')


class Trace950HiveEnergyGridTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_pinned_original_reload_and_repeat(self):
        reference = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['replay_source'], self.fixture['save'])
        for field in ('source_seal', 'source_world', 'source_authorization'):
            self.assertEqual(reference[field], self.fixture[field])
        contract.validate(self.output, self.fixture)

    def test_completion_registry_precedes_observed_project_change(self):
        phases = ('MY3051', 'MY3052', 'MY3053', 'MY3054', 'notice-955-1', 'notice-955-2', 'MY3055')
        points = [self.points[key] for key in phases]
        self.assertEqual([p['city']['minerals'] for p in points], [1, 67, 165, 304, 52, 52, 52])
        self.assertEqual([p['city']['project'] for p in points], [-106, -106, -106, -106, -106, -26, -26])
        self.assertEqual([p['project']['location_slot'] for p in points], [-1, -1, -1, -1, 1, 1, 1])
        source, complete = [p['registry_locations'] for p in (points[0], points[-1])]
        self.assertEqual([(i, before, after) for i, (before, after) in enumerate(zip(source, complete, strict=True))
                          if before != after], [(36, -1, 1)])
        self.assertEqual(points[-1]['city']['project_label'], 'pressure-dome')
        city = points[-1]['project']['assignment']
        self.assertEqual((city['owner_slot'], city['native_slot'], city['tile_xy']), (2, 1, [32, 20]))

    def test_pending_notice_locations_and_native_calendar(self):
        point = self.points['notice-955-1']
        ui = contract.elements(point)
        self.assertEqual((point['native_turn'], point['toward_native_turn'], point['modal']), (954, 955, 1))
        self.assertEqual(ui['title']['bounds'], [428, 192, 592, 202])
        self.assertEqual(ui['project-quotation']['bounds'], [389, 219, 844, 394])
        self.assertEqual(ui['notice']['bounds'], [389, 459, 788, 474])
        self.assertEqual(ui['ok']['bounds'], [182, 488, 840, 508])
        self.assertEqual(point['pointer_input'], {'control': 'ok', 'click_viewport_point': [511, 498]})

    def test_every_settled_checkpoint_keeps_native_roster_and_actual_turn_control(self):
        maps = [p for p in self.output['trace'] if p['id'].startswith('MY')]
        self.assertEqual([p['native_counts']['cities'] for p in maps], [40] * 5)
        self.assertEqual([p['native_counts']['actors'] for p in maps], [367, 371, 379, 385, 395])
        self.assertEqual([(p['research'][1]['target_id'], p['research'][1]['accumulated']) for p in maps],
                         [(88, v) for v in (1742, 4410, 1896, 4724, 1744)])
        for point in maps[:-1]:
            self.assertEqual(point['pointer_input'], {'control': 'turn-complete-label', 'click_viewport_point': [890, 584]})
        self.assertNotIn('pointer_input', maps[-1])

    def test_location_index_includes_original_modal_and_native_build_site(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'notice-955-1' and row.get('bounds') == [182, 488, 840, 508] and
                            row.get('viewport_size') == [1024, 768] for row in index))
        self.assertTrue(any(row['checkpoint'] == 'MY3055' and row.get('point') == [32, 20] and
                            row['space'] == 'original-map-tile' for row in index))
        clicks = [row for row in index if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        self.assertEqual(len(clicks), 10)
        self.assertEqual({row['checkpoint']: row['point'] for row in clicks}, {
            stage['id']: stage['pointer_input']['click_viewport_point']
            for stage in self.points.values() if 'pointer_input' in stage
        })
        self.assertEqual({row['space'] for row in clicks}, {'viewport-pixels-top-left'})

    def test_changed_installation_order_or_site_fails(self):
        for phase, change in (
                ('notice-955-1', lambda point: point['project'].update(location_slot=-1)),
                ('notice-955-1', lambda point: point['notice_city'].update(tile_xy=[17, 13])),
                ('notice-955-2', lambda point: point['city'].update(project=-106)),
                ('MY3055', lambda point: point['city'].update(minerals=0))):
            with self.subTest(phase=phase):
                modified = deepcopy(self.output)
                change(next(p for p in modified['trace'] if p['id'] == phase))
                with self.assertRaises(ProtocolError):
                    contract.validate(modified, self.fixture)


if __name__ == '__main__':
    unittest.main()
