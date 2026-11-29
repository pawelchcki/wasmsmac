"""Asset-free tests of original two-city Hive production after founding."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_new_hive_city_contract as contract


REFERENCE = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-new-hive-city.json'
FOUNDING_CASES = contract.DIRECTORY / 'cases/ai-rival-founding.json'


def read_worlds(reference, cases):
    suite, record = read_json(cases), read_json(reference)
    case, = suite['cases']
    points = validate_observations(record, suite)[case['id']]['checkpoints']
    return record, {point['id']: point['state'] for point in points}


class OriginalHiveTwoCityProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.states = read_worlds(REFERENCE, contract.CASES)
        cls.founding, cls.older = read_worlds(contract.PREFIX_RECORD, FOUNDING_CASES)
        cls.worlds = list(cls.states.values())
        cls.result = cls.worlds[-1]['hive_two_city_production']
        cls.events = cls.result['events']

    def test_both_repeats_preserve_the_frozen_founding_world_and_provenance(self):
        metadata = self.record['reference']
        self.assertEqual((self.record['repeat'], self.founding['repeat'], metadata['profile']), (2, 2, contract.PROFILE))
        self.assertEqual(metadata['prefix_sha256'], hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        for key in ('map_sha256', 'hive_input_sha256', 'executable_sha256'):
            self.assertEqual(metadata[key], self.founding['reference'][key])
        before, older = self.worlds[0], self.older['year-2104']
        for key in ('turn', 'map', 'players', 'bases', 'research'):
            self.assertEqual(before[key], older[key])
        self.assertEqual(before['units'], [dict(unit, id=f"unit-slot:{unit['native_slot']}") for unit in older['units']])
        self.assertEqual([len(world['units']) for world in self.worlds], [7, 8, 9])

    def test_native_production_compares_and_allocations_keep_each_city_separate(self):
        self.assertEqual(len(self.events), 50)
        self.assertEqual(contract.normalize(self.worlds, self.events), self.result)
        compare = [row for row in self.events if row['kind'] == 'mineral-compare']
        self.assertEqual([(r['turn'], r['city_slot'], r['project_id'], r['minerals'], r['required']) for r in compare],
                         [(4, 1, 0, 9, 27), (4, 7, 2, 11, 9), (5, 1, 2, 10, 9), (5, 7, 0, 3, 27)])
        births = [row for row in self.events if row['kind'] == 'allocation-return']
        self.assertEqual([(r['city_slot'], r['minerals'], r['actor']['slot'], r['actor']['home'],
                          r['actor']['x'], r['actor']['y']) for r in births],
                         [(7, 2, 7, 7, 8, 68), (1, 1, 8, 1, 4, 68)])

    def test_original_city_selector_and_growth_roles_are_observed_at_own_sites(self):
        choices = [r for r in self.events if r['kind'] == 'selection-return' and r['turn'] == 4]
        self.assertEqual([(r['city_slot'], r['population'], r['project_id'], r['selected']) for r in choices],
                         [(1, 1, 0, 0), (7, 1, 2, 2), (7, 1, 2, 0), (1, 2, 0, 2)])
        dispatch = [event['cities'] for event in self.events if event['kind'] == 'owner-dispatch']
        self.assertEqual([[(c['city_slot'], c['project_id'], c['population'], c['nutrients']) for c in cities]
                          for cities in dispatch], [[(1, 2, 2, 10), (7, 0, 1, 7)], [(1, 0, 2, 20), (7, 0, 1, 14)]])
        self.assertEqual([world['hive_production_tiles']['7'][9] & 3 for world in self.worlds], [1, 3, 3])
        self.assertEqual([world['hive_production_tiles']['7'][6] for world in self.worlds], [4, 4, 4])

    def test_new_same_design_scouts_actions_retain_distinct_home_and_tile(self):
        before = [row for row in self.events if row['kind'] == 'unit-action-entry']
        after = [row for row in self.events if row['kind'] == 'unit-action-return']
        self.assertEqual([(e['actor']['slot'], e['actor']['home'], e['actor']['order']) for e in before],
                         [(7, 7, 24), (8, 1, 24), (7, 7, 2)])
        for entry, returned in zip(before, after, strict=True):
            self.assertEqual(returned['actor'], dict(entry['actor'], order=2, spent=3))
            self.assertEqual(returned['result'], 1)
        self.assertEqual(self.result['observed_coordinate_writes'], 0)

    def test_world_coordinates_and_original_viewport_receipts(self):
        baseline = self.worlds[0]['terrain']['tiles']
        for world in self.worlds:
            rows = contract.recover_locations(baseline, world['terrain'])
            index = {tuple(row[1:3]): row for row in rows}
            self.assertEqual(len(index), 1600)
            self.assertNotIn('contour', world['terrain']['tile_columns'])
            for capital in world['hive_production_tiles'].values():
                self.assertEqual(capital[4], 66)
                self.assertEqual(index[tuple(capital[1:3])], capital[:4] + capital[5:])
            self.assertEqual(set(world['native_maintenance']['treasuries']), contract.OWNERS)
            self.assertEqual(set(world['native_diplomacy']['relationships']), contract.OWNERS)
            self.assertEqual(world['native_diplomacy']['modal'], 0)
            for domain in ('bases', 'units'):
                expected = {row['id']: {'tile': [row['x'], row['y']],
                                        'visibility_mask': index[row['x'], row['y']][5]} for row in world[domain]}
                self.assertEqual(world['native_entity_locations'][domain], expected)
            view = world['presentation']
            self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
            self.assertEqual({key: row['bounds'] for key, row in view['elements'].items()}, {
                'mission-year': [789, 729, 890 if world['turn'] == 4 else 889, 738],
                'turn-complete': [839, 579, 957, 589],
                'gaia-city': [488, 324, 569, 335],
                'gaian-unit': [37, 642, 106, 651],
            })

    def test_background_contours_are_guarded_within_a_run(self):
        baseline = [row[:4] + [66] + row[4:] for row in self.worlds[0]['terrain']['tiles']]
        another = deepcopy(baseline)
        another[100][4] = 67
        self.assertEqual(contract.location_map(baseline, baseline), contract.location_map(another, another))
        with self.assertRaisesRegex(ProtocolError, 'contour changed within'):
            contract.location_map(baseline, another)

    def test_rejects_wrong_city_allocation_or_settled_native_tile(self):
        changed_events = deepcopy(self.events)
        event = next(row for row in changed_events if row['kind'] == 'allocation-return')
        event['actor']['home'] = 1
        with self.assertRaisesRegex(ProtocolError, 'native city'):
            contract.normalize(self.worlds, changed_events)
        changed_worlds = deepcopy(self.worlds)
        changed_worlds[1]['hive_production_tiles']['7'][9] &= ~2
        with self.assertRaisesRegex(ProtocolError, 'vehicle presence'):
            contract.normalize(changed_worlds, self.events)


if __name__ == '__main__':
    unittest.main()
