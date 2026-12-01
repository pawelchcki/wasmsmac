"""Asset-free checks for the original rival Needlejet's damage recovery."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_hive_needlejet_repair_contract as trace
from state_trace import ai_turn_order_win as original
from state_trace.schema import validate_reference_output


REFERENCE = trace.DIRECTORY / 'observations/smacx-gog-2.0-ai-hive-needlejet-repair.json'


class HiveNeedlejetRepairReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite, cls.record = read_json(trace.CASES), read_json(REFERENCE)
        cls.case, = suite['cases']
        output = validate_observations(cls.record, suite)[cls.case['id']]
        cls.points = validate_reference_output(output, cls.case['input'])
        cls.states = [point['state'] for point in cls.points]
        cls.result = cls.states[-1]['needlejet_repair']
        cls.events = cls.result['events']
        cls.prior = read_json(trace.PREFIX_RECORD)
        cls.archived = cls.prior['observations'][0]['output']['checkpoints']

    def test_exact_fresh_originals_and_the_immutable_healthy_prefix(self):
        ref = self.record['reference']
        self.assertEqual((self.record['repeat'], self.prior['repeat'], ref['profile'], ref['executable_sha256']),
                         (2, 2, trace.PROFILE, original.EXECUTABLE_SHA256))
        self.assertEqual(ref['prefix_sha256'], hashlib.sha256(trace.PREFIX_RECORD.read_bytes()).hexdigest())
        for field in ('map_sha256', 'hive_source_sha256', 'ocr_model_sha256'):
            self.assertEqual(ref[field], self.prior['reference'][field])
        trace.check_input(self.case['input'])
        self.assertEqual(trace.normalize(self.points, self.events, self.archived), self.result)
        self.assertEqual(self.events[:27], self.archived[-1]['state']['needlejet_return']['events'][:27])

    def test_two_damage_stores_occur_before_the_hive_dispatch(self):
        self.assertEqual(self.result['settled_damage'], [0, 6, 6, 3, 0])
        self.assertEqual(self.result['repair_stores'], [3, 0])
        self.assertEqual(len(self.events), 57)
        for index, turn, damage, after_count in ((36, 3, 3, 8), (46, 4, 0, 9)):
            store, dispatch, entry = self.events[index:index + 3]
            self.assertEqual((store['kind'], store['turn'], store['active'], store['unit_count']), ('air-damage-write', turn, 2, 8))
            actor = store['actor']
            self.assertEqual((actor['slot'], actor['owner'], actor['prototype_id'], actor['damage'], actor['spent']),
                             (2, 2, 128, damage, 0))
            self.assertEqual([actor['x'], actor['y']], [1, 3])
            self.assertEqual((dispatch['kind'], dispatch['faction'], dispatch['unit_count']), ('enemy-turn', 2, after_count))
            self.assertEqual((entry['kind'], entry['actor']['damage']), ('air-action-entry', damage))

    def test_evaluation_resumes_when_the_repaired_aircraft_reaches_zero_damage(self):
        following = [row for row in self.events[27:] if row['kind'] == 'battle-fight']
        self.assertEqual([(row['turn'], row['active'], row['attacker']['slot'], row['target'], row['option']) for row in following],
                         [(4, 2, 2, [21, 67], 0)])
        baseline = [row for row in self.archived[-1]['state']['needlejet_return']['events'] if row['kind'] == 'battle-fight']
        self.assertEqual([(row['turn'], row['target'], row['option']) for row in baseline if row['turn'] == 2], [(2, [21, 67], 0)])
        after_arrival = [row for row in self.events if row['kind'] == 'air-action-return' and row['turn'] >= 2]
        self.assertEqual([(row['actor']['damage'], row['actor']['order'], row['actor']['spent'], row['result']) for row in after_arrival],
                         [(6, 2, 30, 1), (3, 2, 30, 1), (0, 2, 30, 1)])

    def test_repair_keeps_the_actor_and_all_native_locations(self):
        baseline = self.states[0]['world_tiles']['tiles']
        for index, state in enumerate(self.states):
            self.assertEqual({row['id'] for row in state['players']}, trace.ROSTER)
            self.assertEqual({row['owner'] for row in state['units']}, trace.ROSTER)
            self.assertEqual({row['owner'] for row in state['bases']}, trace.ROSTER)
            self.assertEqual((len(state['units']), len(state['bases'])), (9 if index == 4 else 8, 7))
            self.assertEqual(len(trace.check_locations(state, baseline)), 1600)
            actor = trace.aircraft(state)
            self.assertEqual((actor['id'], actor['home_native_slot'], [actor['x'], actor['y']]), ('unit-slot:2', -1, [1, 3]))
            self.assertEqual(state['tracked_aircraft_work'], {'unit-slot:2': 0})
            self.assertEqual(state['presentation']['native']['camera'][:3], [0, 19, 67])
            self.assertEqual(state['presentation']['paint']['elements']['turn-complete']['bounds'], [839, 579, 957, 589])
        born = self.states[-1]['units'][-1]
        self.assertEqual((born['native_slot'], born['owner'], born['prototype_id'], [born['x'], born['y']]), (8, 'player:2', 2, [1, 3]))

    def test_matched_healthy_comparison_preserves_all_observed_research_target_differences(self):
        healthy = self.archived[-1]['state']['research']
        repaired = self.states[2]['research']
        differences = {owner: [prior['target_id'], repaired[owner]['target_id']] for owner, prior in healthy.items()
                       if prior['target_id'] != repaired[owner]['target_id']}
        self.assertEqual(differences, {'player:3': [3, 32], 'player:5': [3, 1], 'player:7': [4, 3]})
        self.assertEqual(differences, self.result['matched_healthy_research_targets'])
        for faction in trace.ROSTER:
            self.assertEqual(healthy[faction]['owned_tech_ids'], repaired[faction]['owned_tech_ids'])
            self.assertEqual(healthy[faction]['accumulated'], repaired[faction]['accumulated'])

    def test_guards_reject_a_changed_fixture_or_reordered_original_store(self):
        for field in ('extra-damage', 'reordered-store', 'extra-research'):
            with self.subTest(field=field):
                points, events = deepcopy(self.points), deepcopy(self.events)
                if field == 'extra-damage':
                    points[1]['state']['units'][0]['damage'] = 1
                elif field == 'reordered-store':
                    events[36], events[37] = events[37], events[36]
                else:
                    points[2]['state']['research']['player:1']['target_id'] += 1
                with self.assertRaises(ProtocolError):
                    trace.normalize(points, events, self.archived)


if __name__ == '__main__':
    unittest.main()
