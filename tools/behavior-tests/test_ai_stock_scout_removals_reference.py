"""Asset-free tests for the stock original Scout removal and compaction trace."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_spartan_expansion_contract as census
from state_trace import ai_stock_scout_removals_contract as contract


REFERENCE = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-stock-scout-removals.json'
STOCK_CASES = contract.DIRECTORY / 'cases/ai-rival-expansion-stock.json'


def read_worlds(reference, cases):
    suite, record = read_json(cases), read_json(reference)
    case, = suite['cases']
    return record, {row['id']: row['state'] for row in validate_observations(record, suite)[case['id']]['checkpoints']}


class OriginalStockScoutRemovalsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.states = read_worlds(REFERENCE, contract.CASES)
        cls.older, cls.stock = read_worlds(contract.PREFIX_RECORD, STOCK_CASES)
        cls.worlds = list(cls.states.values())
        cls.result = cls.worlds[-1]['scout_removals']
        cls.events = cls.result['events']

    def test_two_originals_retain_exact_stock_world_and_complete_roster(self):
        metadata = self.record['reference']
        self.assertEqual((self.record['repeat'], self.older['repeat'], metadata['profile']), (2, 2, contract.PROFILE))
        self.assertEqual(metadata['prefix_sha256'], hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        for key in ('map_sha256', 'executable_sha256'):
            self.assertEqual(metadata[key], self.older['reference'][key])
        self.assertEqual([len(world['units']) for world in self.worlds], [12, 8, 7])
        for label, world in self.states.items():
            self.assertEqual({key: world[key] for key in contract.WORLD_KEYS}, self.stock[label])
            self.assertEqual(set(world['native_diplomacy']['relationships']), contract.OWNERS)

    def test_original_owner_scope_locations_and_raw_comparison_operands(self):
        self.assertEqual(len(self.events), 38)
        self.assertEqual(contract.normalize(self.worlds, self.events), self.result)
        rows = [event for event in self.events if event['kind'] == 'removal-gate']
        self.assertEqual([(row['turn'], row['active'], row['actor']['slot'], row['actor']['x'], row['actor']['y'])
                          for row in rows], [(26, 2, 1, 34, 2), (26, 3, 1, 5, 7), (26, 4, 1, 30, 52),
                                             (26, 7, 3, 7, 59), (27, 6, 2, 3, 13)])
        for row in rows:
            unit = row['actor']
            self.assertEqual((unit['home'], unit['spent'], unit['damage'], unit['order']), (-1, 0, 0, 0))
            self.assertEqual((row['preceding_check_result'], row['unit_byte'], row['altitude']), (0, 47, 3))
        self.assertEqual([(row['visibility_mask'], row['territory_owner']) for row in rows],
                         [(4, 2), (8, 2), (16, 4), (128, 7), (64, 6)])

    def test_removal_return_compacts_exact_survivors_before_dispatch(self):
        pairs = [(row, self.events[index+1]) for index, row in enumerate(self.events) if row['kind'] == 'remove-entry']
        self.assertEqual([(entry['unit_count'], returned['unit_count']) for entry, returned in pairs],
                         [(12, 11), (11, 10), (10, 9), (9, 8), (8, 7)])
        for entry, returned in pairs:
            slot = entry['actor']['slot']
            self.assertEqual(returned['inventory'], contract.compact(entry['inventory'], slot))
        for index, row in enumerate(self.events):
            if row['kind'] == 'destroy-return':
                following = self.events[index+1]
                self.assertEqual((following['kind'], following['active'], following['unit_count']),
                                 ('faction-dispatch', row['active'], row['unit_count']))
        self.assertEqual(self.result['observed_battle_entries'], 0)

    def test_settled_counts_and_starting_rover_survive_the_observed_scope(self):
        originals = [(u['owner'], u['prototype_id']) for u in self.worlds[0]['units'] if u['home_native_slot'] == -1]
        self.assertEqual(len(originals), 7)
        survivors = [[(u['owner'], u['prototype']) for u in world['units'] if u['home_native_slot'] == -1]
                     for world in self.worlds[1:]]
        self.assertEqual(survivors, [
            [('player:1', 'scout-patrol'), ('player:5', 'scout-rover'), ('player:6', 'scout-patrol')],
            [('player:1', 'scout-patrol'), ('player:5', 'scout-rover')],
        ])
        self.assertEqual([r['prior_settled_slot'] for r in self.result['removals']], [1, 2, 3, 6, 2])

    def test_original_viewport_and_native_actor_world_positions(self):
        baseline = self.worlds[0]['terrain']['tiles']
        for world in self.worlds:
            tiles = census.recover_terrain(baseline, world['terrain'])
            index = {tuple(row[1:3]): row for row in tiles}
            self.assertEqual(len(index), 1600)
            self.assertEqual(world['native_diplomacy']['modal'], 0)
            for domain in ('bases', 'units'):
                expected = {row['id']: {'tile': [row['x'], row['y']],
                                        'visibility_mask': index[row['x'], row['y']][6]} for row in world[domain]}
                self.assertEqual(world['native_entity_locations'][domain], expected)
            view = world['presentation']
            self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
            self.assertEqual({key: row['bounds'] for key, row in view['elements'].items()}, {
                'mission-year': [789, 729, 889, 738],
                'turn-complete': [839, 579, 957, 589],
                'gaia-city': [488, 235, 569, 246],
                'gaian-unit': [48, 642, 94, 651],
            })

    def test_rejects_changed_original_gate_or_survivor(self):
        for changed_kind, changed_value in (('removal-gate', 1), ('remove-return', 33)):
            with self.subTest(kind=changed_kind):
                events = deepcopy(self.events)
                row = next(row for row in events if row['kind'] == changed_kind)
                if changed_kind == 'removal-gate':
                    row['preceding_check_result'] = changed_value
                else:
                    row['inventory'][1]['x'] = changed_value
                with self.assertRaises(ProtocolError):
                    contract.normalize(self.worlds, events)


if __name__ == '__main__':
    unittest.main()
