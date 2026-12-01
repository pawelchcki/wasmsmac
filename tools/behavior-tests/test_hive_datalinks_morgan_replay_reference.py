"""Asset-free checks for the original TRACE640 Datalinks and Morgan branch."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import hive_datalinks_morgan_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-hive-datalinks-morgan-replay.json')


class HiveDatalinksMorganReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_fresh_original_source_and_route(self):
        metadata = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['primary_seal'], self.fixture['primary_seal'])
        self.assertEqual(sum('input' in point for point in self.points.values()), 5)
        self.assertEqual([key for key, point in self.points.items() if 'acknowledgment' in point],
                         ['solar-flares', 'datalinks-built'])
        contract.validate(self.output, self.fixture)

    def test_original_project_installation_precedes_settled_clock_and_next_project(self):
        before, notice, after = (self.points[key] for key in ('MY2745', 'datalinks-built', 'MY2746'))
        self.assertEqual([point['native_turn'] for point in (before, notice, after)], [645, 645, 646])
        self.assertEqual([point['project_location_slot'] for point in (before, notice, after)], [-1, 0, 0])
        self.assertEqual([(point['cities'][0]['project'], point['cities'][0]['minerals'])
                          for point in (before, notice, after)], [(-81, 293), (-81, 1), (151, 2)])
        self.assertEqual(notice['acknowledgment'], {'control': 'ok', 'click_viewport_point': [511, 498]})

    def test_morgan_observed_empty_tile_retains_peacekeeper_city(self):
        before = self.points['MY2743']
        self.assertEqual([(unit['owner_slot'], unit['name']) for unit in before['city_tile_units']],
                         [(7, 'AAA Shard Squad')])
        for stage in ('solar-flares', 'MY2744', 'MY2745', 'datalinks-built', 'MY2746'):
            point = self.points[stage]
            self.assertEqual(point['city_tile_units'], [])
            base = point['cities'][1]
            self.assertEqual((base['native_slot'], base['tile_xy'], base['owner_slot'], base['population'], base['project']),
                             (1, [37, 53], 7, 15, 449))
        self.assertEqual(self.points['datalinks-built']['cities'][1]['minerals'], 0)
        self.assertEqual(self.points['MY2746']['cities'][1]['minerals'], 19)

    def test_wrong_project_assignment_or_forced_capture_is_rejected(self):
        wrong = deepcopy(self.output)
        wrong['trace'][-2]['project_location_slot'] = -1
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][-1]['cities'][1]['owner_slot'] = 2
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_location_index_includes_both_original_notices_and_rival_city(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for key, box in (('solar-flares', [182, 422, 840, 442]), ('datalinks-built', [182, 488, 840, 508])):
            row, = (element for element in index if element['checkpoint'] == key and element.get('bounds') == box)
            self.assertEqual(row['label'], 'OK')
            self.assertEqual(row['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'datalinks-built' and row.get('point') == [1, 3] for row in index))
        self.assertTrue(any(row['checkpoint'] == 'MY2746' and row.get('point') == [37, 53] for row in index))


if __name__ == '__main__':
    unittest.main()
