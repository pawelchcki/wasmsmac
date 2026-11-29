"""Asset-free tests for the original late Morgan queue reversal and defender build."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_morgan_rollover_contract as contract
from state_trace import ai_spartan_expansion_contract as census


REFERENCE = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-morgan-rollover.json'
STOCK_CASES = contract.DIRECTORY / 'cases/ai-rival-expansion-stock.json'


def read_worlds(reference, cases):
    suite, record = read_json(cases), read_json(reference)
    case, = suite['cases']
    points = validate_observations(record, suite)[case['id']]['checkpoints']
    return record, {point['id']: point['state'] for point in points}


class OriginalMorganRolloverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.states = read_worlds(REFERENCE, contract.CASES)
        cls.older, cls.stock = read_worlds(contract.PREFIX_RECORD, STOCK_CASES)
        cls.worlds = list(cls.states.values())
        cls.result = cls.worlds[-1]['morgan_rollover']
        cls.events = cls.result['events']

    def test_repeat_two_and_all_selected_stock_worlds_match_archived_reference(self):
        metadata = self.record['reference']
        self.assertEqual((self.record['repeat'], self.older['repeat'], metadata['profile']), (2, 2, contract.PROFILE))
        self.assertEqual(metadata['prefix_sha256'], hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        for key in ('map_sha256', 'executable_sha256'):
            self.assertEqual(metadata[key], self.older['reference'][key])
        for label, world in self.states.items():
            self.assertEqual({key: world[key] for key in contract.WORLD_KEYS}, self.stock[label])
            self.assertEqual(set(world['native_maintenance']['treasuries']), contract.OWNERS)
            self.assertEqual(set(world['native_diplomacy']['relationships']), contract.OWNERS)

    def test_original_selector_replaces_colony_pod_and_changes_stored_minerals(self):
        proposed, forwarded, committed = self.events[2:5]
        self.assertEqual([row['kind'] for row in (proposed, forwarded, committed)],
                         ['selection-return', 'queue-entry', 'queue-return'])
        self.assertEqual((proposed['project_id'], proposed['selected'], forwarded['selected']), (0, 256, 256))
        self.assertEqual((forwarded['minerals'], committed['minerals']), (19, 18))
        compared = [row for row in self.events if row['kind'] == 'mineral-compare']
        self.assertEqual([(row['turn'], row['project_id'], row['minerals'], row['required']) for row in compared],
                         [(27, 256, 18, 20), (28, 256, 19, 20), (29, 256, 20, 20)])

    def test_mineral_debit_birth_and_signed_facility_queue_are_distinct_native_edges(self):
        self.assertEqual(len(self.events), 41)
        self.assertEqual(contract.normalize(self.worlds, self.events), self.result)
        debit = next(i for i, row in enumerate(self.events) if row['kind'] == 'mineral-debit')
        entry, allocated, _, selection, queue_entry, queue_return = self.events[debit+1:debit+7]
        self.assertEqual((entry['requested_design'], entry['requested_tile'], entry['minerals']), (256, [37, 53], 0))
        self.assertEqual((allocated['actor']['slot'], allocated['actor']['home'], allocated['unit_count']), (7, 3, 8))
        self.assertEqual((selection['selected'], queue_entry['selected'], queue_return['project_id']), (-3, -3, -3))
        self.assertEqual(self.result['queued_project'], {'id': -3, 'name': 'Recycling Tanks', 'installed': False})
        self.assertTrue(all(row['recycling_tanks_installed'] is False for row in self.events))
        self.assertTrue(all(3 not in world['native_maintenance']['installed_facilities'][contract.CAPITAL]
                            for world in self.worlds))

    def test_new_and_older_same_design_actors_keep_distinct_native_tiles(self):
        self.assertEqual([(row['native_slot'], row['x'], row['y'], row['home_native_slot'])
                          for row in contract.sentinels(self.worlds[-1])], [(3, 37, 45, 3), (7, 37, 53, 3)])
        entry, returned = self.events[-2:]
        self.assertEqual((entry['kind'], returned['kind'], entry['actor']['slot'], returned['actor']['slot']),
                         ('unit-action-entry', 'unit-action-return', 7, 7))
        self.assertEqual((returned['actor']['x'], returned['actor']['y'], returned['actor']['order'],
                          returned['actor']['spent'], returned['result']), (37, 53, 2, 3, 1))
        self.assertEqual(self.result['observed_coordinate_writes'], 0)

    def test_all_native_actor_locations_and_original_gaian_viewport_agree(self):
        baseline = self.worlds[0]['terrain']['tiles']
        for world in self.worlds:
            tiles = census.recover_terrain(baseline, world['terrain'])
            index = {tuple(row[1:3]): row for row in tiles}
            self.assertEqual(len(index), 1600)
            self.assertEqual(world['native_diplomacy']['modal'], 0)
            for domain in ('units', 'bases'):
                expected = {row['id']: {'tile': [row['x'], row['y']],
                                        'visibility_mask': index[row['x'], row['y']][6]} for row in world[domain]}
                self.assertEqual(world['native_entity_locations'][domain], expected)
            view = world['presentation']
            self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
            self.assertEqual({key: row['bounds'] for key, row in view['elements'].items()}, {
                'mission-year': [789, 729, 890 if world['turn'] == 30 else 889, 738],
                'turn-complete': [839, 579, 957, 589],
                'gaia-city': [488, 235, 569, 246],
                'gaian-unit': [48, 642, 94, 651],
            })

    def test_rejects_unobserved_stock_and_facility_installation(self):
        events = deepcopy(self.events)
        events[4]['minerals'] = 19
        with self.assertRaisesRegex(ProtocolError, 'verified selector'):
            contract.normalize(self.worlds, events)
        worlds = deepcopy(self.worlds)
        worlds[-1]['native_maintenance']['installed_facilities'][contract.CAPITAL].append(3)
        with self.assertRaisesRegex(ProtocolError, 'absent facility'):
            contract.normalize(worlds, self.events)


if __name__ == '__main__':
    unittest.main()
