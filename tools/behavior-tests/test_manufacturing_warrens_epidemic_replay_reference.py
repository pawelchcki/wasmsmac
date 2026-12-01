"""Asset-free verification for the original TRACE760 Manufacturing Warrens notice."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import manufacturing_warrens_epidemic_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-manufacturing-warrens-epidemic-replay.json')


class ManufacturingWarrensEpidemicReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_fresh_original_load_and_source_seal(self):
        reference = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['replay_source'], self.fixture['save'])
        self.assertEqual(reference['primary_seal'], self.fixture['primary_seal'])
        contract.validate(self.output, self.fixture)

    def test_real_notice_radius_original_ok_and_camera_target(self):
        before, pending, after = (self.points[key] for key in ('MY2869', 'epidemic-notice', 'after-epidemic'))
        self.assertEqual([(point['native_turn'], point['modal']) for point in (before, pending, after)],
                         [(769, 0), (770, 1), (770, 0)])
        self.assertEqual(before['camera']['target_tile_xy'], [4, 38])
        self.assertEqual(pending['camera']['target_tile_xy'], [29, 13])
        self.assertEqual(pending['painted_radius_squares'], 3)
        self.assertEqual(pending['origin_installed_facility_ids'], [4, 6])
        elements = {item['id']: item for item in pending['locations']['elements']}
        self.assertEqual(elements['origin-message']['bounds'], [389, 293, 837, 308])
        self.assertEqual(elements['reported-radius']['bounds'], [388, 313, 810, 328])
        self.assertIn('HOSPITALS', elements['facility-exception']['label'])
        self.assertEqual(elements['radius-description']['bounds'], [389, 353, 717, 368])
        self.assertEqual(elements['ok']['bounds'], [182, 422, 840, 442])
        self.assertEqual(pending['acknowledgment']['click_viewport_point'], [511, 432])

    def test_all_46_city_populations_and_locations(self):
        def populations(identity):
            return {slot: row['population'] for slot, row in contract.cities(self.points[identity]).items() if 'population' in row}

        early, during = (populations(key) for key in ('MY2869', 'epidemic-notice'))
        self.assertEqual(len(early), 46)
        self.assertEqual({slot: (early[slot], during[slot]) for slot in early if early[slot] != during[slot]},
                         {20: (8, 7), 23: (6, 3), 29: (6, 3), 34: (6, 7), 39: (7, 3), 42: (7, 4)})
        origin = contract.cities(self.points['epidemic-notice'])[29]
        self.assertEqual((origin['name'], origin['owner_slot'], origin['tile_xy']), ('Manufacturing Warrens', 2, [29, 13]))
        self.assertEqual(populations('after-epidemic'), populations('MY2870'))
        self.assertTrue(all(len(point['cities']) == 46 for point in self.points.values()))

    def test_population_comparison_and_exact_later_scope(self):
        for key in ('MY2869', 'epidemic-notice', 'after-epidemic', 'MY2870', 'MY2871'):
            self.assertEqual(self.points[key]['uninterrupted_city_comparison'],
                             {'same_slots_owners_tiles': True, 'different_population_slots': []})
        for key in ('after-epidemic', 'MY2870', 'MY2871'):
            roster = contract.cities(self.points[key])
            self.assertEqual(sum('population' in row for row in roster.values()), 45)
            self.assertEqual(roster[40], {'native_slot': 40, 'owner_slot': 2, 'tile_xy': [0, 20], 'name': "Worker's Nest"})
        latest = self.points['MY2871']
        self.assertNotIn('player:2', latest['faction_credits'])
        self.assertEqual(latest['factions'][1]['research_target'], 88)
        self.assertNotIn('research_accumulated', latest['factions'][1])

    def test_wrong_radius_or_missing_city_is_rejected(self):
        wrong = deepcopy(self.output)
        wrong['trace'][9]['painted_radius_squares'] = 4
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][10]['cities'].pop(2)
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_original_location_index_includes_notice_click_and_city_tile(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        radius, = (row for row in index if row['checkpoint'] == 'epidemic-notice'
                   and (row.get('label') or '').startswith('ALL BASES WITHIN 3 SQUARES'))
        self.assertEqual(radius['bounds'], [388, 313, 810, 328])
        self.assertEqual(radius['viewport_size'], [1024, 768])
        for checkpoint, xy in (('epidemic-notice', [511, 432]), ('MY2869', [890, 584]),
                               ('MY2870', [29, 13]), ('MY2871', [0, 20])):
            self.assertTrue(any(row['checkpoint'] == checkpoint and row.get('point') == xy for row in index))


if __name__ == '__main__':
    unittest.main()
