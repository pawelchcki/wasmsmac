"""Asset-free checks for the original Pirates land Rover at a sea base."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_pirate_seaport_rover_contract as contract


REFERENCE = contract.SOURCE.parent / 'observations/smacx-gog-2.0-ai-pirate-seaport-rover.json'


def checkpoints(record, cases):
    suite = read_json(cases)
    case, = suite['cases']
    return validate_observations(record, suite)[case['id']]['checkpoints']


class OriginalPiratePortRoverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        case, = read_json(contract.CASES)['cases']
        cls.fixture = case['input']['fixture']
        cls.record = read_json(REFERENCE)
        cls.points = checkpoints(cls.record, contract.CASES)
        cls.states = [point['state'] for point in cls.points]
        cls.result = cls.states[-1]['pirate_seaport_rover']
        cls.events = cls.result['events']
        cls.prefix = checkpoints(read_json(contract.PREFIX_RECORD), contract.prior.CASES)

    def test_two_fresh_records_bind_both_frozen_original_references(self):
        reference = self.record['reference']
        self.assertEqual((self.record['repeat'], reference['profile']), (2, contract.PROFILE))
        for key, path in (('prior_delivery_return_sha256', contract.PREFIX_RECORD), ('prior_naval_sha256', contract.NAVAL_RECORD)):
            earlier = read_json(path)
            self.assertEqual(earlier['repeat'], 2)
            self.assertEqual(reference[key], hashlib.sha256(path.read_bytes()).hexdigest())
            for field in ('executable_sha256', 'map_sha256', 'roster_input_sha256'):
                self.assertEqual(reference[field], earlier['reference'][field])
        self.assertEqual(contract.normalize(self.points, self.fixture, self.events, self.prefix), self.result)

    def test_earlier_original_queue_chooses_rover_at_the_sea_port(self):
        entry, returned, queued, committed = self.events[:4]
        self.assertEqual(self.result['initial_queue'], {'turn': 2, 'from_project': 2, 'to_project': 448, 'minerals': [13, 10]})
        self.assertEqual((entry['city_slot'], entry['city_tile'], entry['project_id']), (7, [37, 75], 2))
        self.assertEqual((returned['selected'], queued['selected'], committed['project_id']), (448, 448, 448))
        self.assertEqual([row['frozen_events_before'] for row in self.events[:4]], [0] * 4)

    def test_reselection_mineral_debit_and_paired_allocation(self):
        start, comparison, debit, allocate, birth = [self.events[i] for i in (4, 9, 10, 11, 12)]
        self.assertEqual((start['kind'], start['minerals'], self.events[6]['selected']), ('rover-production-entry', 19, 448))
        self.assertEqual((comparison['minerals'], comparison['required'], debit['required']), (22, 20, 20))
        self.assertEqual((allocate['minerals'], allocate['requested_tile'], allocate['requested_design']), (2, [37, 75], 448))
        self.assertEqual((allocate['unit_count'], birth['unit_count'], birth['actor']['slot'], birth['actor']['home']), (9, 10, 9, 7))
        self.assertEqual((self.events[14]['selected'], self.events[16]['project_id'], self.events[17]['result']), (450, 450, 0))
        self.assertEqual([row['frozen_events_before'] for row in self.events[4:18]], [69] * 14)

    def test_seventeen_stationary_actions_and_following_spent_store(self):
        edges, spent = self.events[18:-1], self.events[-1]
        self.assertEqual(len(edges), 34)
        self.assertEqual([row['kind'] for row in edges], ['rover-action-entry', 'rover-action-return'] * 17)
        self.assertTrue(all((row['actor']['x'], row['actor']['y'], row['actor']['spent']) == (37, 75, 0) for row in edges))
        self.assertEqual((edges[0]['actor']['order_words'], edges[1]['actor']['order_words']), ([-1, -1], [39, 71]))
        self.assertEqual((spent['kind'], spent['actor']['spent'], spent['frozen_events_before']), ('rover-dispatch-spent-write', 6, 70))
        self.assertEqual(spent['actor'], dict(edges[-1]['actor'], spent=6))
        self.assertEqual(self.result['dispatch']['position_writes'], 0)

    def test_original_design_domains_and_all_player_locations(self):
        for turn, state in enumerate(self.states, start=6):
            self.assertEqual(state['rover_designs']['448']['domain'], 0)
            self.assertEqual(state['rover_designs']['450']['domain'], 1)
            target = state['rover_sites']['order-target']
            self.assertEqual((target[1:3], target[3] >> 5, target[4], target[9] & 3), ([39, 71], 2, 50, 0))
            self.assertEqual(len(state['players']), 7)
            self.assertEqual(len(state['native_entity_locations']['units']), 9 if turn == 6 else 10)
            self.assertEqual(len(state['treasuries']), 7)
            self.assertEqual(state['presentation']['paint']['elements']['mission-year']['label'], f'MISSION YEAR {2100 + turn}')
        state = self.states[-1]
        self.assertEqual(state['native_entity_locations']['units']['unit-slot:9']['tile'], [37, 75])
        self.assertEqual(state['units'][9]['movement_spent_thirds'], 6)

    def test_rejects_fake_motion_or_reordered_original_spent_write(self):
        for change in ('tile', 'chronology'):
            with self.subTest(change=change):
                events = deepcopy(self.events)
                if change == 'tile':
                    events[19]['actor']['y'] -= 2
                else:
                    events[-1]['frozen_events_before'] += 1
                with self.assertRaisesRegex(ProtocolError, 'dispatch or spending edge'):
                    contract.normalize(self.points, self.fixture, events, self.prefix)


if __name__ == '__main__':
    unittest.main()
