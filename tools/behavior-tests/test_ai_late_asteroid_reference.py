"""Asset-free checks for the original MY2682 asteroid replay."""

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
from state_trace import ai_late_asteroid_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-late-asteroid.json')


class LateAsteroidTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_pinned_original_two_fresh_trace580_loads(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['primary_seal'], self.fixture['primary_seal'])
        contract.validate(self.output, self.fixture)

    def test_actual_asteroid_alert_and_acknowledgment(self):
        notice, settled = (self.points[key] for key in ('asteroid-announcement-MY2682', 'MY2682'))
        self.assertEqual((notice['native_turn'], settled['native_turn'], notice['modal'], settled['modal']),
                         (582, 582, 1, 0))
        self.assertEqual(notice['input'], {'control': 'ok', 'click_viewport_point': [511, 432]})
        paint = {element['id']: element for element in notice['locations']['elements']}
        self.assertEqual(paint['title']['label'], 'CHIEF PLANETOLOGIST')
        self.assertIn('UNIVERSITY BASE', paint['report-1']['label'])
        self.assertEqual(paint['ok']['bounds'], [182, 422, 840, 442])

    def test_dust_countdown_and_native_actor_roster(self):
        points = list(self.points.values())
        self.assertEqual([point['dust_word'] for point in points], [0, 10, 10, 9])
        self.assertEqual([len(point['city_intakes']) for point in points], [43, 39, 39, 39])
        self.assertEqual([len(point['units']) for point in points[:-1]], [139, 122, 121])
        self.assertEqual(points[-1]['native_unit_counts'], [2, 7, 90, 0, 0, 0, 0, 22])
        for point in points:
            self.assertEqual([slot['native_slot'] for slot in point['factions'] if slot['alive']], [1, 2, 7])
            self.assertEqual(len(point['faction_credits']), 7)

    def test_four_hive_city_locations_absent_by_notice(self):
        def cities(point):
            return {(city['owner_slot'], *city['tile_xy']) for city in point['city_intakes']}

        prior, pending, settled, final = [cities(point) for point in self.points.values()]
        self.assertEqual(prior - pending, {(2, 8, 8), (2, 12, 8), (2, 13, 13), (2, 15, 5)})
        self.assertEqual(pending, settled)
        self.assertEqual(settled, final)

    def test_consecutive_native_terrain_fields_and_coordinates(self):
        pending, settled, final = (self.points[key] for key in ('asteroid-announcement-MY2682', 'MY2682', 'MY2683'))
        terrain = pending['terrain_changes']
        self.assertEqual(len(terrain), 456)
        self.assertEqual(sum('contour' in row['fields'] for row in terrain), 24)
        self.assertEqual(len(set(tuple(row['tile_xy']) for row in terrain)), 456)
        self.assertEqual(len(settled['terrain_changes']), 1)
        self.assertEqual(final['terrain_changes_summary'], {'tile_count': 45, 'field_counts': {'items': 45, 'occupant_slot': 4}})
        self.assertTrue(any(row['tile_xy'] == [11, 7] and 'contour' in row['fields'] for row in terrain))

    def test_stored_city_energy_stays_separate_from_dust_word(self):
        totals = []
        for point in self.points.values():
            sums = Counter()
            for city in point['city_intakes']:
                sums[city['owner_slot']] += city['energy']
            totals.append(sums)
        self.assertEqual(totals, [{1: 6, 2: 103, 7: 100}, {1: 6, 2: 81, 7: 100},
                                  {1: 4, 2: 81, 7: 89}, {1: 4, 2: 22, 7: 37}])

    def test_duplicate_actor_or_missing_year_is_rejected(self):
        duplicate = deepcopy(self.output)
        units = duplicate['trace'][-2]['units']
        units.append(units[0])
        with self.assertRaises(ProtocolError):
            contract.validate(duplicate, self.fixture)
        missing = deepcopy(self.output)
        missing['trace'].pop()
        with self.assertRaises(ProtocolError):
            contract.validate(missing, self.fixture)

    def test_index_preserves_notice_hitbox_and_removed_city_point(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        button, = (item for item in index if item['checkpoint'] == 'asteroid-announcement-MY2682'
                   and item['label'] == 'OK' and item.get('bounds') == [182, 422, 840, 442])
        self.assertEqual(button['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'loaded' and row.get('point') == [12, 8] and
                            row['space'] == 'original-map-tile' for row in index))
        self.assertTrue(any(row['checkpoint'] == 'asteroid-announcement-MY2682' and row.get('point') == [12, 8] and
                            row['space'] == 'original-map-tile' for row in index))


if __name__ == '__main__':
    unittest.main()
