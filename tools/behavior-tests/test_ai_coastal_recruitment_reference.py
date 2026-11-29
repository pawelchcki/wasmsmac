"""Asset-free checks for native coastal production and first rival actions."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_coastal_recruitment_contract as contract


REFERENCE = contract.SOURCE.parent / 'observations/smacx-gog-2.0-ai-coastal-recruitment.json'


class OriginalCoastalRecruitmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']['fixture']
        cls.record = read_json(REFERENCE)
        cls.points = validate_observations(cls.record, suite)[case['id']]['checkpoints']
        cls.states = [point['state'] for point in cls.points]
        cls.result = cls.states[-1]['coastal_recruitment']
        cls.events = cls.result['events']

    def test_two_originals_bind_the_frozen_seaport_trace(self):
        reference = self.record['reference']
        earlier = read_json(contract.PREFIX_RECORD)
        self.assertEqual((self.record['repeat'], reference['profile']), (2, contract.PROFILE))
        self.assertEqual(reference['prior_seaport_rover_sha256'], hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        for key in ('executable_sha256', 'map_sha256', 'roster_input_sha256'):
            self.assertEqual(reference[key], earlier['reference'][key])
        self.assertEqual(contract.normalize(self.points, self.fixture, self.events), self.result)

    def test_coastal_morgan_selects_local_sentinels_and_reuses_them(self):
        self.assertEqual(len([event for event in self.events if event['turn'] == 2]), 8)
        self.assertEqual(self.result['morgan_initial_project'], {'before': 0, 'selected': 256, 'minerals': [7, 6]})
        first, second = self.events[3], self.events[7]
        self.assertEqual([event['tile'] for event in (first, second)], [[8, 10], [8, 10]])
        self.assertEqual([(event['project'], event['minerals']) for event in (first, second)], [(256, 6), (256, 8)])
        self.assertEqual([state['morgan_design'] for state in self.states], [contract.DESIGN, contract.DESIGN])

    def test_five_original_operands_and_allocations(self):
        costs = [event for event in self.events if event['kind'] == 'recruit-mineral-compare']
        self.assertEqual([(row['active'], row['project'], row['minerals'], row['required']) for row in costs],
                         [(2, 2, 12, 9), (3, 2, 13, 10), (4, 256, 20, 20), (5, 2, 12, 11), (6, 2, 13, 10)])
        births = self.result['rival_births']
        self.assertEqual([row['actor_slot'] for row in births], list(range(11, 16)))
        self.assertEqual([row['home_slot'] for row in births], list(range(1, 6)))
        self.assertEqual([row['tile'] for row in births], list(contract.CAPITALS.values()))
        returns = [event for event in self.events if event['kind'] == 'recruit-production-return']
        self.assertEqual([(row['project'], row['minerals']) for row in returns], [(0, 3), (0, 3), (0, 0), (0, 1), (0, 3)])

    def test_native_first_actions_hold_after_distinct_entry_orders(self):
        entries = [event['actor'] for event in self.events if event['kind'] == 'recruit-action-entry']
        returned = [event for event in self.events if event['kind'] == 'recruit-action-return']
        self.assertEqual([row['order'] for row in entries], [24, 24, 0, 24, 24])
        self.assertEqual([row['spent'] for row in entries], [0] * 5)
        for before, after in zip(entries, returned, strict=True):
            self.assertEqual((after['actor'], after['result']), (dict(before, order=2, spent=3), 1))
        self.assertEqual(self.result['position_writes'], 0)
        self.assertEqual(self.events[-1]['unit_count'], 16)

    def test_all_player_world_and_measured_positions(self):
        for turn, state in enumerate(self.states, start=8):
            self.assertEqual((len(state['players']), len(state['bases']), len(state['units'])), (7, 8, 11 if turn == 8 else 16))
            self.assertEqual(len(state['treasuries']), 7)
            self.assertEqual(len(state['recruitment_projects']), 8)
            self.assertEqual(state['terrain']['tile_count'], 1600)
            geometry = state['presentation']['paint']
            self.assertEqual((geometry['space'], geometry['size']), ('viewport-pixels-top-left', [1024, 768]))
            self.assertEqual({key: value['bounds'] for key, value in geometry['elements'].items()}, contract.PAINT)
            self.assertEqual(state['recruitment_tiles']['player:5'][4], 84)
        final = self.states[-1]['native_entity_locations']['units']
        for owner, tile in contract.CAPITALS.items():
            self.assertEqual(final[f'unit-slot:{owner+9}']['tile'], tile)

    def test_rejects_wrong_cost_or_substituted_morgan_movement(self):
        for field in ('cost', 'tile'):
            with self.subTest(field=field):
                events = deepcopy(self.events)
                if field == 'cost':
                    next(row for row in events if row['kind'] == 'recruit-mineral-compare')['required'] = 10
                else:
                    next(row for row in events if row['kind'] == 'recruit-action-return' and row['active'] == 4)['actor']['x'] += 2
                with self.assertRaisesRegex(ProtocolError, 'allocation or first action'):
                    contract.normalize(self.points, self.fixture, events)


if __name__ == '__main__':
    unittest.main()
