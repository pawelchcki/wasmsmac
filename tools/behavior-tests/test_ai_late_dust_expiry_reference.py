"""Asset-free checks for the original MY2692 dust-cloud abatement."""

from collections import Counter
from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_late_dust_expiry_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-late-dust-expiry.json')


class LateDustExpiryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_pinned_original_two_fresh_trace590_loads(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['primary_seal'], self.fixture['primary_seal'])
        contract.validate(self.output, self.fixture)

    def test_actual_dust_expiry_notice_and_settlement(self):
        self.assertEqual(list(self.points), ['loaded', 'dust-abated-MY2692', 'MY2692'])
        before, pending, after = self.points.values()
        self.assertEqual([point['native_turn'] for point in self.points.values()], [591, 592, 592])
        self.assertEqual([point['modal'] for point in self.points.values()], [0, 1, 0])
        self.assertEqual([point['dust_word'] for point in self.points.values()], [1, 0, 0])
        paint = {element['id']: element for element in pending['locations']['elements']}
        self.assertEqual(paint['title']['label'], 'CHIEF PLANETOLOGIST')
        self.assertTrue(paint['report-1']['label'].startswith('DUST CLOUDS HAVE ABATED'))
        self.assertEqual(paint['report-2']['label'], 'NORMAL.')
        self.assertEqual(paint['ok']['bounds'], [182, 422, 840, 442])
        self.assertEqual(pending['input'], {'control': 'ok', 'click_viewport_point': [511, 432]})
        self.assertEqual(before['city_intakes'][0]['tile_xy'], after['city_intakes'][0]['tile_xy'])

    def test_all_faction_slots_and_native_city_intakes(self):
        points = list(self.points.values())
        self.assertEqual([len(point['city_intakes']) for point in points], [39, 40, 40])
        cities = [{(city['owner_slot'], *city['tile_xy']) for city in point['city_intakes']} for point in points]
        self.assertEqual(cities[1] - cities[0], {(2, 4, 14)})
        self.assertEqual(cities[1], cities[2])
        for point in points:
            self.assertEqual([slot['native_slot'] for slot in point['factions'] if slot['alive']], [1, 2, 7])
            self.assertEqual(len(point['faction_credits']), 7)
            self.assertEqual(sum(point['native_unit_counts']), 124)

    def test_stored_city_energy_is_observed_at_each_boundary(self):
        totals = []
        for point in self.points.values():
            sums = Counter()
            for city in point['city_intakes']:
                sums[city['owner_slot']] += city['energy']
            totals.append(sums)
        self.assertEqual(totals, [{1: 4, 2: 24, 7: 43}, {1: 4, 2: 24, 7: 43}, {1: 6, 2: 24, 7: 53}])

    def test_duplicate_city_or_unexpected_year_is_rejected(self):
        duplicate = deepcopy(self.output)
        cities = duplicate['trace'][-1]['city_intakes']
        cities.append(cities[0])
        with self.assertRaises(ProtocolError):
            contract.validate(duplicate, self.fixture)
        changed = deepcopy(self.output)
        changed['trace'][-1]['native_turn'] += 1
        with self.assertRaises(ProtocolError):
            contract.validate(changed, self.fixture)

    def test_index_preserves_notice_hitbox_and_native_city_points(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        button, = (item for item in index if item['checkpoint'] == 'dust-abated-MY2692'
                   and item['label'] == 'OK' and item.get('bounds') == [182, 422, 840, 442])
        self.assertEqual(button['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'MY2692' and row.get('point') == [4, 14]
                            and row['space'] == 'original-map-tile' for row in index))


if __name__ == '__main__':
    unittest.main()
