"""Asset-free verification for the original post-notice TRACE660 replay."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import third_solar_flares_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-third-solar-flares-replay.json')


class ThirdSolarFlaresReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.trace = cls.output['trace']

    def test_exact_fresh_original_load_source_and_route(self):
        meta = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(meta['engine_version'], 'wine-11.20')
        self.assertEqual(meta['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(meta['replay_source'], self.fixture['save'])
        self.assertEqual(meta['primary_seal'], self.fixture['primary_seal'])
        contract.validate(self.output, self.fixture)

    def test_two_normal_turns_follow_already_settled_load(self):
        first, second, final = self.trace
        self.assertEqual([(point['native_turn'], point['modal']) for point in self.trace], [(661, 0), (662, 0), (663, 0)])
        self.assertEqual([point['uninterrupted']['phase'] for point in self.trace], ['pending-notice', 'settled', 'settled'])
        for point, target in ((first, 662), (second, 663)):
            self.assertEqual(point['turn_input'], {'control': 'turn-complete-label', 'click_viewport_point': [890, 584],
                                                  'toward_native_turn': target})
        self.assertNotIn('turn_input', final)

    def test_stored_intake_readbacks_and_observed_phase_offset(self):
        self.assertEqual([point['flare_word'] for point in self.trace], [1, 2, 0])
        self.assertEqual([point['stored_energy_by_faction'] for point in self.trace],
                         [[3, 118, 0, 0, 0, 0, 41], [9, 118, 0, 0, 0, 0, 41], [3, 369, 0, 0, 0, 0, 132]])
        self.assertEqual([point['faction_credits']['player:1'] for point in self.trace], [225, 232, 236])
        for point in self.trace:
            self.assertEqual(point['uninterrupted']['stored_energy_by_faction'], point['stored_energy_by_faction'])
        rows = [{row['native_slot']: row for row in point['city_intakes']} for point in self.trace]
        self.assertEqual([cities[45]['energy'] for cities in rows], [3, 9, 3])
        self.assertEqual([cities[1]['energy'] for cities in rows], [4, 4, 18])
        self.assertEqual([cities[4]['energy'] for cities in rows], [31, 31, 99])
        self.assertEqual([len(point['units']) for point in self.trace], [139, 142, 139])

    def test_native_city_roster_and_all_treasury_slots(self):
        sites = contract.city_sites(self.trace[0]['city_intakes'])
        self.assertEqual(len(sites), 46)
        for point in self.trace:
            self.assertEqual(contract.city_sites(point['city_intakes']), sites)
            self.assertEqual(set(point['faction_credits']), {f'player:{slot}' for slot in range(1, 8)})
            self.assertTrue(point['uninterrupted']['same_owner_and_tile_by_slot'])
            self.assertEqual(len({unit['native_slot'] for unit in point['units']}), len(point['units']))
        self.assertEqual(sites[45], (1, [0, 38]))

    def test_missing_city_or_mismatched_energy_sum_is_rejected(self):
        wrong = deepcopy(self.output)
        wrong['trace'][1]['city_intakes'].pop()
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][2]['stored_energy_by_faction'][1] += 1
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_location_index_includes_native_city_camera_and_turn_click(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'MY2763' and row.get('point') == [0, 38] and
                            row['space'] == 'original-map-tile' for row in index))
        self.assertTrue(any(row['checkpoint'] == 'MY2762' and row.get('point') == [890, 584] and
                            row['space'] == 'viewport-pixels-top-left' for row in index))
        self.assertTrue(any(row['checkpoint'] == 'MY2761' and row['space'] == 'original-map-camera-pixel-origin'
                            for row in index))


if __name__ == '__main__':
    unittest.main()
