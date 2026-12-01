"""Check the naturally damaged original aircraft's repair timing and flight."""

from collections import Counter
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'ai-peacekeeper-air-repair'
EXE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
FLIGHT = [[3, 53], [5, 53], [7, 53], [9, 53], [10, 54], [11, 55], [12, 56], [13, 57], [14, 58], [14, 60]]


class PeacekeeperAirRepairTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = read_json(ROOT / f'cases/{SLUG}.json')
        cls.archive = read_json(ROOT / f'observations/smacx-gog-2.0-{SLUG}.json')
        case, = cases['cases']
        cls.fixture = case['input']
        cls.output = validate_observations(cls.archive, cases)[case['id']]

    def test_exact_load_and_home_is_distinct_from_either_occupied_base(self):
        self.assertEqual(self.archive['repeat'], 2)
        metadata = self.archive['reference']
        self.assertEqual(metadata['executable_sha256'], EXE)
        self.assertEqual(metadata['source_save_sha256'], self.fixture['save']['sha256'])
        restored = self.output['load']
        self.assertEqual((restored['initial_native_turn'], restored['summary_native_turn'], restored['original_file']),
                         (1, 461, 'TRACE460.SAV'))
        trace = self.output['trace']
        self.assertEqual([point['year'] for point in trace], self.fixture['years'])
        self.assertTrue(all(trace[0]['comparison_to_primary_campaign']['native_exact'].values()))
        for point, expected in zip(trace, ((39, [1, 53], 4, 0), (37, [1, 53], 4, 2), (36, [14, 60], 0, 0)), strict=True):
            owner = point['peacekeepers']
            self.assertFalse(owner['human'])
            self.assertEqual(owner['prototype']['name'], 'Chaos Needlejet')
            self.assertEqual([owner['prototype'][key] for key in ('slot', 'chassis', 'weapon', 'reactor', 'abilities')],
                             [458, 5, 5, 2, 2])
            actor, = owner['aircraft']
            self.assertEqual(tuple(actor[key] for key in ('runtime_id', 'tile', 'damage', 'order_code')), expected)
            self.assertEqual([actor[key] for key in ('owner', 'prototype_id', 'home_base_id', 'movement_spent', 'work')],
                             [7, 458, 17, 36, 0])
            self.assertEqual(point['primary_aircraft'], [{key: value for key, value in actor.items() if key != 'home_base_id'}])
            queues = {row['base_slot']: row for row in point['world']['queues']}
            self.assertEqual([(point['base_names'][str(slot)], queues[slot]['owner'], queues[slot]['tile'])
                              for slot in (6, 15, 17)],
                             [('U.N. Headquarters', 7, [14, 60]), ('Morgan Collections', 7, [1, 53]),
                              ('U.N. Equality Village', 7, [18, 60])])

    def test_damage_clears_before_dispatch_and_all_three_slot_changes_are_guarded(self):
        events = self.output['events']
        self.assertEqual(len(events), 113)
        damage, = (row for row in events if row['kind'] == 'aircraft-damage-write')
        position = events.index(damage)
        self.assertEqual(position, 8)
        prior, following = events[position - 1], events[position + 1]
        self.assertEqual((damage['turn'], damage['active'], damage['previous_damage'],
                          damage['inside_dispatch'], damage['source']),
                         (462, 7, 4, False, 'indexed-vehicle-damage-byte-store'))
        actor = damage['actor']
        self.assertEqual([actor[key] for key in ('slot', 'tile', 'damage', 'home_base_id', 'movement_spent')],
                         [36, [1, 53], 0, 17, 0])
        self.assertEqual((prior['kind'], prior['aircraft']['slot'], prior['aircraft']['damage']), ('removal-return', 36, 4))
        self.assertEqual((following['kind'], following['actor']), ('aircraft-action-entry', actor))
        pairs = [(events[index], events[index + 1]) for index, row in enumerate(events) if row['kind'] == 'removal-entry']
        self.assertEqual([(entry['victim']['slot'], entry['aircraft']['slot'], leave['aircraft']['slot'])
                          for entry, leave in pairs], [(23, 39, 38), (19, 38, 37), (23, 37, 36)])
        for entry, leave in pairs:
            self.assertEqual(leave['kind'], 'removal-return')
            self.assertFalse(entry['aircraft_is_victim'])
            self.assertEqual((entry['victim']['slot'], entry['unit_count']),
                             (leave['removed_slot'], leave['unit_count'] + 1))
            self.assertEqual(leave['aircraft'], dict(entry['aircraft'], slot=entry['aircraft']['slot'] - 1))

    def test_stationary_round_and_ten_native_flight_assignments(self):
        events = self.output['events']
        self.assertEqual(self.output['outcome'], {'damage_write_count': 1, 'coordinate_write_count': 84,
                                                 'tracked_compactions': 3, 'stationary_dispatch_count': 1,
                                                 'flight_dispatch_count': 10, 'completed_tiles': [{'tile': tile} for tile in FLIGHT]})
        calls = [row for row in events if row['kind'].startswith('aircraft-action-')]
        self.assertEqual([row['kind'] for row in calls], ['aircraft-action-entry', 'aircraft-action-return'] * 11)
        self.assertEqual([row['turn'] for row in calls], [461] * 2 + [462] * 20)
        initial, held, *flight = calls
        self.assertEqual([(row['actor']['tile'], row['actor']['damage'], row['actor']['order']) for row in (initial, held)],
                         [([1, 53], 4, 0), ([1, 53], 4, 2)])
        self.assertEqual([row['actor']['tile'] for row in flight[1::2]], FLIGHT)
        self.assertEqual([row['actor']['movement_spent'] for row in flight[1::2]], [3, 6, 9, 12, 15, 18, 21, 24, 27, 36])
        writes = [row for row in events if row['kind'] == 'aircraft-coordinate-write']
        self.assertTrue(all(row['inside_dispatch'] for row in writes))
        self.assertEqual(Counter(row['write'] for row in writes), {'lift-x': 21, 'lift-y': 21, 'drop-x': 20, 'drop-y': 20, None: 2})
        self.assertEqual([row['actor']['tile'] for row in writes if row['write'] == 'drop-y' and 'tile' in row['actor']], FLIGHT)
        for row in flight + writes:
            self.assertEqual([row['actor'][key] for key in ('slot', 'owner', 'prototype_id', 'home_base_id', 'damage')],
                             [36, 7, 458, 17, 0])

    def test_all_factions_and_measured_map_locations(self):
        trace = self.output['trace']
        for point in trace:
            world = point['world']
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertEqual(set(world['diplomacy']['relationships']), {f'player:{owner}' for owner in range(1, 8)})
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']])
                                  for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile'])
                                  for row in world['entity_locations'][group]])
            painted = {row['id']: row for row in point['locations']['elements']}
            self.assertEqual(painted['mission-year']['label'], f'MISSION YEAR {point["year"]}')
            self.assertEqual(painted['turn-complete']['bounds'], [783, 572, 1016, 595])
        origin = trace[0]['visible_origin']
        self.assertEqual(origin, {'viewport_size': [1024, 768], 'tile': [1, 53], 'base_slot': 15,
                                  'aircraft_slot': 39, 'occupied_tile_viewport_point': [432, 312]})
        city = next(row for row in trace[0]['locations']['elements'] if row['id'] == 'morgan-collections-map-label')
        self.assertEqual((city['label'], city['tile'], city['bounds']), ('MORGAN COLLECTIONS', [1, 53], [380, 331, 484, 342]))
        self.assertEqual(self.output['notices'], [])
        locations = {}
        for kind, path, _, _, space, location in walk_geometry(self.output, ('rectangle', 'point')):
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
            if kind == 'point' and ('visible_origin' in path or 'completed_tiles' in path):
                locations.setdefault(space, []).append(location)
        self.assertEqual(locations[VIEWPORT_SPACE], [[432, 312]])
        self.assertIn([1, 53], locations[MAP_TILE])
        self.assertTrue(all(tile in locations[MAP_TILE] for tile in FLIGHT))


if __name__ == '__main__':
    unittest.main()
