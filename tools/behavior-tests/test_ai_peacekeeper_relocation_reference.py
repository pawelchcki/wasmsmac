"""Asset-free checks for the original Peacekeeper Formers relocation and Road and Forest work."""

from copy import deepcopy
import hashlib
import unittest

from protocol import ProtocolError
from state_trace import ai_peacekeeper_relocation_contract as contract
from state_trace import ai_stock_scout_removals_contract as removal
from test_ai_peacekeeper_formers_reference import SENSOR_CASES, SENSOR_RECORD, STOCK_CASES, read_worlds


REFERENCE = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-peacekeeper-relocation.json'
REMOVAL_RECORD = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-stock-scout-removals.json'


class OriginalPeacekeeperRelocationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.states = read_worlds(REFERENCE, contract.CASES)
        cls.stock_record, cls.stock = read_worlds(contract.PREFIX_RECORD, STOCK_CASES)
        cls.worlds = list(cls.states.values())
        cls.result = cls.worlds[-1]['peacekeeper_relocation']
        cls.events = cls.result['events']
        cls.actors = contract.settled(cls.worlds)

    def test_exact_fresh_pair_matches_archived_stock_and_sensor_boundaries(self):
        metadata = self.record['reference']
        self.assertEqual((self.record['repeat'], self.stock_record['repeat'], metadata['profile']),
                         (2, 2, contract.PROFILE))
        self.assertEqual(metadata['prefix_sha256'], hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        for key in ('map_sha256', 'executable_sha256'):
            self.assertEqual(metadata[key], self.stock_record['reference'][key])
        _, sensor = read_worlds(SENSOR_RECORD, SENSOR_CASES)
        _, scout = read_worlds(REMOVAL_RECORD, removal.CASES)
        for label in ('year-2122', 'year-2126', 'year-2127', 'year-2128'):
            matched = sensor[label] if label == 'year-2122' else scout[label]
            observed = {key: self.states[label][key] for key in contract.WORLD_KEYS}
            self.assertEqual(observed, self.stock[label])
            self.assertEqual(observed, {key: matched[key] for key in contract.WORLD_KEYS})
        self.assertEqual(contract.normalize(self.worlds, self.events, self.result['definitions']), self.result)

    def test_three_original_moves_precede_one_call_road(self):
        movement = [row for row in self.events if row['turn'] == 22]
        self.assertEqual(tuple(row['kind'] for row in movement), contract.MOVEMENT_PHASES)
        visits = [row['actor'] for row in movement if row['kind'] == 'unit-action-return']
        self.assertEqual([(row['tile'], row['spent']) for row in visits],
                         [([14, 58], 1), ([14, 60], 2), ([16, 60], 5)])
        self.assertEqual([row['tile'] for row in self.actors], [[14, 56]] + [[16, 60]] * 6)
        road = [row for row in self.events if row['turn'] == 23]
        self.assertEqual((road[2]['action'], road[2]['mode'], road[3]['action'], road[3]['result']), (5, 1, 5, 1))
        self.assertEqual((road[2]['actor']['items'], road[3]['actor']['items']), (0x00101002, 0x00101006))
        self.assertEqual((road[2]['actor']['tile'], road[3]['actor']['tile']), ([16, 60], [16, 60]))

    def test_native_forest_work_preserves_actor_through_compaction(self):
        self.assertEqual(len(self.events), 32)
        entered = [row for row in self.events if row['kind'] == 'terraform-entry' and row['action'] == 4]
        returned = [row for row in self.events if row['kind'] == 'terraform-return' and row['action'] == 4]
        self.assertEqual([(row['turn'], row['action'], row['mode'], row['actor']['work']) for row in entered],
                         [(24, 4, 1, 0), (25, 4, 1, 2), (26, 4, 1, 4), (27, 4, 1, 6)])
        self.assertEqual([(row['turn'], row['actor']['slot'], row['actor']['work'], row['result']) for row in returned],
                         [(24, 9, 2, 0), (25, 9, 4, 0), (26, 5, 6, 0), (27, 4, 0, 1)])
        self.assertEqual([(row['slot'], row['owner'], row['design']) for row in self.actors],
                         [(slot, 7, 1) for slot in (9, 9, 9, 9, 9, 5, 4)])

    def test_forest_completion_preserves_existing_sensor(self):
        self.assertEqual(self.result['definitions'], {
            'road': {'id': 5, 'name': 'Road', 'item_bit': 4},
            'forest': {'id': 4, 'name': 'Forest', 'item_bit': 0x200000},
        })
        baseline = self.worlds[0]['terrain']['tiles']
        for index, world in enumerate(self.worlds):
            grid = {tuple(row[1:3]): row for row in contract.census.recover_terrain(baseline, world['terrain'])}
            sensor = grid[14, 56]
            work = grid[16, 60]
            self.assertEqual((sensor[6:8], work[6:8]), ([128, 7], [128, 7]))
            self.assertTrue(sensor[9] & 0x80000000)
            self.assertEqual(bool(work[9] & 0x4), index >= 2)
            self.assertEqual(bool(work[9] & 0x200000), index == 6)
        final_work = [row for row in self.events if row['kind'] == 'terraform-return'][-1]['actor']
        self.assertEqual((final_work['items'], final_work['order'], final_work['work'], final_work['spent']),
                         (0x00301006, 0, 0, 3))

    def test_all_actor_locations_and_measured_viewport(self):
        baseline = self.worlds[0]['terrain']['tiles']
        for world in self.worlds:
            self.assertEqual((len(world['players']), len(world['bases'])), (7, 7))
            self.assertEqual(set(world['native_diplomacy']['relationships']), contract.OWNERS)
            self.assertEqual(world['native_diplomacy']['modal'], 0)
            grid = {tuple(row[1:3]): row for row in contract.census.recover_terrain(baseline, world['terrain'])}
            self.assertEqual(len(grid), 1600)
            for domain in ('bases', 'units'):
                expected = {row['id']: {'tile': [row['x'], row['y']], 'visibility_mask': grid[row['x'], row['y']][6]}
                            for row in world[domain]}
                self.assertEqual(world['native_entity_locations'][domain], expected)
            view = world['presentation']
            self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
            self.assertEqual({key: row['bounds'] for key, row in view['elements'].items()}, {
                'mission-year': [789, 729, 890 if world['turn'] == 24 else 889, 738],
                'turn-complete': [839, 579, 957, 589],
                'gaia-city': [488, 235, 569, 246],
                'gaian-unit': [48, 642, 94, 651],
            })
            self.assertTrue(all(row['measurement'] == 'glyph-pixels' for row in view['elements'].values()))

    def test_rejects_wrong_work_mode_slot_and_settled_counter(self):
        for changed in ('mode', 'slot', 'counter'):
            with self.subTest(changed=changed):
                events, worlds = deepcopy(self.events), deepcopy(self.worlds)
                if changed == 'mode':
                    next(row for row in events if row['kind'] == 'terraform-entry')['mode'] = 0
                elif changed == 'slot':
                    events[-1]['actor']['slot'] = 5
                else:
                    worlds[3]['relocation_work']['counter'] = 4
                with self.assertRaises(ProtocolError):
                    contract.normalize(worlds, events, self.result['definitions'])


if __name__ == '__main__':
    unittest.main()
