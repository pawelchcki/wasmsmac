"""Asset-free checks for the original MY2666 Solar Flares replay."""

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
from state_trace import ai_late_solar_flares_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-late-solar-flares.json')


def by_city(point):
    return {(row['native_slot'], row['owner_slot'], tuple(row['tile_xy'])): row['energy']
            for row in point['city_intakes']}


def by_faction(energies):
    totals = Counter()
    for (_, owner, _), energy in energies.items():
        totals[owner] += energy
    return totals


class LateSolarFlaresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_pinned_original_two_fresh_trace560_loads(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['primary_seal'], self.fixture['primary_seal'])
        contract.validate(self.output, self.fixture)

    def test_original_alert_distinguishes_pending_from_settled_year(self):
        notice, settled = (self.points[key] for key in ('flare-announcement-MY2666', 'MY2666'))
        self.assertEqual((notice['native_turn'], settled['native_turn'], notice['modal'], settled['modal']),
                         (566, 566, 1, 0))
        self.assertEqual(notice['input'], {'control': 'ok', 'click_viewport_point': [511, 432]})
        paint = {element['id']: element for element in notice['locations']['elements']}
        self.assertEqual(paint['title']['label'], 'CHIEF PLANETOLOGIST')
        self.assertEqual(paint['ok']['bounds'], [182, 422, 840, 442])

    def test_original_flare_word_progression(self):
        self.assertEqual([point['flare_word'] for point in self.points.values()], [0, 0, 0, 0, 0, 1, 1, 2, 0])
        self.assertEqual([len(point['city_intakes']) for point in self.points.values()], [41] * 5 + [42] * 4)

    def test_matched_city_energy_readbacks_differ_by_faction(self):
        sources = ('flare-announcement-MY2666', 'MY2666', 'MY2667', 'MY2668')
        pending, settled, gaian, hive = [by_city(self.points[key]) for key in sources]
        self.assertEqual(len(pending), 42)
        self.assertEqual(pending.keys(), settled.keys())
        self.assertEqual(pending.keys(), gaian.keys())
        self.assertEqual(pending.keys(), hive.keys())
        self.assertEqual([by_faction(row) for row in (pending, settled, gaian, hive)],
                         [{1: 6, 2: 98, 7: 104}, {1: 6, 2: 98, 7: 138},
                          {1: 18, 2: 98, 7: 103}, {1: 6, 2: 294, 7: 322}])
        for owner, before, after, count in ((1, settled, gaian, 2), (2, gaian, hive, 34), (7, gaian, hive, 1)):
            self.assertEqual(sum(after[key] == 3 * before[key] for key in before if key[1] == owner), count)

    def test_native_treasury_readbacks_cover_all_seven_factions(self):
        actual = [(point['faction_credits']['player:1'], point['faction_credits']['player:2'],
                   point['faction_credits']['player:7'])
                  for point in (self.points[stage] for stage in ('flare-announcement-MY2666', 'MY2666', 'MY2667', 'MY2668'))]
        self.assertEqual(actual, [(283, 1050, 321), (287, 1050, 321), (297, 1045, 359), (303, 1060, 385)])
        self.assertTrue(all(len(point['faction_credits']) == 7 for point in self.points.values()))

    def test_duplicate_city_or_missing_year_is_rejected(self):
        duplicate = deepcopy(self.output)
        cities = duplicate['trace'][-1]['city_intakes']
        cities.append(cities[0])
        with self.assertRaises(ProtocolError):
            contract.validate(duplicate, self.fixture)
        missing = deepcopy(self.output)
        missing['trace'].pop()
        with self.assertRaises(ProtocolError):
            contract.validate(missing, self.fixture)

    def test_original_alert_and_city_points_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        button, = (item for item in index if item['checkpoint'] == 'flare-announcement-MY2666'
                   and item['label'] == 'OK' and item.get('bounds') == [182, 422, 840, 442])
        self.assertEqual(button['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'MY2668' and row.get('point') == [19, 67]
                            and row['space'] == 'original-map-tile' for row in index))


if __name__ == '__main__':
    unittest.main()
