"""Asset-free checks for the original Hive Scout against a healthy target."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_hive_scout_healthy_target_contract as contract


REFERENCE = contract.SOURCE.parent / 'observations/smacx-gog-2.0-ai-hive-scout-healthy-target.json'


class OriginalHealthyScoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']['fixture']
        cls.record = read_json(REFERENCE)
        cls.points = validate_observations(cls.record, suite)[case['id']]['checkpoints']
        cls.states = [point['state'] for point in cls.points]
        cls.result = cls.states[-1]['scout_healthy_target']
        cls.events = cls.result['events']
        old_suite = read_json(contract.INJURED_CASES)
        old, = old_suite['cases']
        cls.earlier = read_json(contract.INJURED_RECORD)
        cls.injured = validate_observations(cls.earlier, old_suite)[old['id']]['checkpoints']

    def test_repeated_originals_both_bind_the_frozen_injured_control(self):
        source = self.record['reference']
        self.assertEqual((self.record['repeat'], self.earlier['repeat'], source['profile']), (2, 2, contract.PROFILE))
        self.assertEqual(source['injured_reference_sha256'], hashlib.sha256(contract.INJURED_RECORD.read_bytes()).hexdigest())
        for key in ('map_sha256', 'executable_sha256'):
            self.assertEqual(source[key], self.earlier['reference'][key])
        self.assertEqual(contract.normalize(self.points, self.fixture, self.events, self.injured), self.result)
        self.assertEqual([point['state']['units'][0]['damage'] for point in self.points], [0, 0, 0])
        self.assertEqual(self.injured[1]['state']['units'][0]['damage'], 6)

    def test_original_seventeen_evaluations_stay_uncommitted(self):
        entries = [event for event in self.events if event['kind'] == 'scout-battle-entry']
        exited = [event for event in self.events if event['kind'] == 'scout-battle-return']
        self.assertEqual(len(self.events), 144)
        self.assertEqual([(row['target'], row['option']) for row in entries], [([2, 6], 0)] * 17)
        self.assertEqual([(row['option'], row['result']) for row in exited], [(0, 7)] * 17)
        self.assertEqual(self.result['committed_attacks'], 0)
        old = self.injured[-1]['state']['ai_attack']['round_events']
        self.assertEqual([(row['target'], row['option']) for row in old if row['kind'] == 'battle-fight'], [([2, 6], 0), ([2, 6], 1)])

    def test_native_computation_result_precedes_each_original_return(self):
        results = [row for row in self.events if row['kind'] == 'scout-compute-return']
        self.assertEqual([(row['offense'], row['defense'], row['combat_type']) for row in results], [(224, 224, 0)] * 34)
        paired = [row for row in self.events if row['kind'] == 'scout-action-return']
        self.assertTrue(all((event['actor']['spent'], event['actor']['order'], event['result']) == (0, 0, 0)
                            for event in paired))
        self.assertEqual(self.result['position_writes_outside_evaluations'], 0)

    def test_native_dispatch_spent_update_is_outside_the_actions(self):
        last, write, next_faction = self.events[136:139]
        self.assertEqual((last['kind'], write['kind'], next_faction['kind']),
                         ('scout-action-return', 'scout-dispatch-spent-write', 'enemy-turn'))
        self.assertEqual(write['actor'], dict(last['actor'], spent=3))
        self.assertEqual(next_faction['faction'], 3)
        self.assertEqual(self.states[-1]['units'][1]['movement_spent_thirds'], 3)
        self.assertEqual(self.states[-1]['native_entity_locations']['units']['unit:player:2:scout-patrol']['tile'], [1, 5])

    def test_world_terrain_and_viewport_receipts_stay_independent(self):
        baseline = self.states[0]['world_tiles']['tiles']
        for state in self.states:
            self.assertEqual((len(state['players']), len(state['units']), len(state['bases'])), (7, 7, 7))
            self.assertEqual(set(state['treasuries']), contract.ROSTER)
            self.assertEqual(len(contract.air.expansion.recover_terrain(baseline, state['world_tiles'])), 1600)
            self.assertEqual(state['presentation']['native']['modal_state'], 0)
            self.assertEqual({name: measurement['bounds'] for name, measurement in state['presentation']['paint']['elements'].items()},
                             contract.air.PAINT)
        self.assertEqual(len(self.states[1]['world_tiles']['changed_tiles_after']), 4)
        self.assertEqual(self.states[-1]['native_entity_locations']['units']['unit:player:1:scout-patrol']['tile'], [2, 6])

    def test_rejects_fabricated_commit_or_changed_combat_result(self):
        for key, index, value in (('option', 2, 1), ('defense', 4, 223)):
            with self.subTest(field=key):
                events = deepcopy(self.events)
                events[index][key] = value
                with self.assertRaisesRegex(ProtocolError, 'battle evaluation, combat operands'):
                    contract.normalize(self.points, self.fixture, events, self.injured)


if __name__ == '__main__':
    unittest.main()
