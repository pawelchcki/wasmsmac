"""Asset-free tests for the ordinary original Peacekeeper Sensor Array order."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_first_research_targets_contract as opening
from state_trace import ai_peacekeeper_sensor_contract as contract
from state_trace import ai_spartan_expansion_contract as census


REFERENCE = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-peacekeeper-sensor.json'
STOCK_CASES = contract.DIRECTORY / 'cases/ai-rival-expansion-stock.json'


def read_worlds(reference, cases):
    suite = read_json(cases)
    record = read_json(reference)
    case, = suite['cases']
    return record, {row['id']: row['state'] for row in validate_observations(record, suite)[case['id']]['checkpoints']}


class OriginalPeacekeeperSensorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.states = read_worlds(REFERENCE, contract.CASES)
        cls.older, cls.stock = read_worlds(contract.PREFIX_RECORD, STOCK_CASES)
        cls.worlds = list(cls.states.values())
        cls.result = cls.worlds[-1]['peacekeeper_sensor']
        cls.events = cls.result['events']

    def test_repeat_two_same_stock_worlds_and_natural_actor_prefix(self):
        source = self.record['reference']
        self.assertEqual((self.record['repeat'], self.older['repeat'], source['profile']), (2, 2, contract.PROFILE))
        self.assertEqual(source['prefix_sha256'], hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        for key in ('map_sha256', 'executable_sha256'):
            self.assertEqual(source[key], self.older['reference'][key])
        for label, world in self.states.items():
            self.assertEqual({key: world[key] for key in opening.WORLD_KEYS}, self.stock[label])
            self.assertEqual(set(world['research']), contract.OWNERS)
        prior, first = self.stock['year-2114'], self.stock['year-2115']
        self.assertEqual(prior['bases'][6]['project'], {'id': 1, 'name': 'formers'})
        self.assertFalse(any(unit['owner'] == 'player:7' and unit['prototype_id'] == 1 for unit in prior['units']))
        newborn, = [unit for unit in first['units'] if unit['owner'] == 'player:7' and unit['prototype_id'] == 1]
        self.assertEqual((newborn['native_slot'], newborn['home_native_slot'], newborn['x'], newborn['y']), (9, 6, 14, 58))

    def test_actual_ai_order_store_precedes_original_work_call(self):
        self.assertEqual(len(self.events), 26)
        entry, assignment, movement, work = self.events[:4]
        self.assertEqual([row['kind'] for row in (entry, assignment, movement, work)],
                         ['unit-action-entry', 'ai-assignment', 'enemy-move-return', 'terraform-entry'])
        self.assertEqual([row['order'] for row in (entry, assignment, movement, work)], [24, 13, 13, 13])
        self.assertEqual((work['action'], work['mode'], work['slot'], work['owner'], work['x'], work['y']), (9, 1, 9, 7, 14, 56))
        self.assertEqual(contract.normalize(self.worlds, self.events, self.result['action']), self.result)

    def test_four_original_work_calls_produce_unsigned_sensor_bit_only_on_last_return(self):
        returns = [row for row in self.events if row['kind'] == 'terraform-return']
        self.assertEqual([(row['turn'], row['work'], row['spent'], row['result']) for row in returns],
                         [(18, 2, 3, 0), (19, 4, 3, 0), (20, 6, 3, 0), (21, 0, 3, 1)])
        self.assertEqual([row['items'] for row in returns], [0x00100006] * 3 + [0x80100006])
        self.assertEqual(returns[-1]['items'] ^ returns[0]['items'], self.result['action']['item_bit'])
        cleared = [row for row in self.events if row['kind'] == 'work-order-clear']
        self.assertEqual([(row['order'], row['work'], row['items']) for row in cleared], [(0, 0, 0x00100006)])
        self.assertEqual(self.result['action']['name'], 'Sensor Array')

    def test_raw_home_values_change_and_original_viewport_has_no_modal(self):
        self.assertEqual([contract.actor(world)['home_native_slot'] for world in self.worlds], [5, 2, 1, 1, 1])
        self.assertEqual([(row['turn'], row['home']) for row in self.events if row['kind'] == 'unit-action-entry'],
                         [(18, 2), (19, 1), (20, 1), (21, 1)])
        for world in self.worlds:
            self.assertEqual(world['native_diplomacy']['modal'], 0)
            self.assertEqual(set(world['native_diplomacy']['relationships']), contract.OWNERS)
            tile = world['sensor_native']['target_tile_record']
            self.assertEqual((tile[1:3], tile[6], tile[7]), ([14, 56], 128, 7))

    def test_native_map_and_five_visible_world_frames(self):
        baseline = self.worlds[0]['terrain']['tiles']
        for world in self.worlds:
            self.assertEqual((len(world['players']), len(world['bases'])), (7, 7))
            tiles = census.recover_terrain(baseline, world['terrain'])
            index = {tuple(row[1:3]): row for row in tiles}
            self.assertEqual(len(index), 1600)
            self.assertEqual(world['sensor_native']['target_tile_record'], index[14, 56])
            for domain in ('bases', 'units'):
                expected = {row['id']: {'tile': [row['x'], row['y']],
                                        'visibility_mask': index[row['x'], row['y']][6]} for row in world[domain]}
                self.assertEqual(world['native_entity_locations'][domain], expected)
            view = world['presentation']
            self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
            self.assertEqual({key: row['bounds'] for key, row in view['elements'].items()}, {
                'mission-year': [789, 729, 890 if world['turn'] == 20 else 889, 738],
                'turn-complete': [839, 579, 957, 589],
                'gaia-city': [488, 235, 569, 246],
                'gaian-unit': [48, 642, 94, 651],
            })

    def test_rejects_an_unobserved_early_sensor_and_wrong_actor(self):
        for index, key, value in ((5, 'items', 0x80100006), (1, 'slot', 8)):
            with self.subTest(key=key):
                events = deepcopy(self.events)
                events[index][key] = value
                with self.assertRaises(ProtocolError):
                    contract.normalize(self.worlds, events, self.result['action'])


if __name__ == '__main__':
    unittest.main()
