"""Asset-free checks for the original Hive Needlejet's return and capital hold."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_hive_needlejet_return_contract as contract


REFERENCE = contract.SOURCE.parent / 'observations/smacx-gog-2.0-ai-hive-needlejet-return.json'


def checkpoints(path, cases):
    suite = read_json(cases)
    case, = suite['cases']
    return validate_observations(read_json(path), suite)[case['id']]['checkpoints']


class OriginalHiveNeedlejetReturnTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        case, = read_json(contract.CASES)['cases']
        cls.fixture = case['input']['fixture']
        cls.record = read_json(REFERENCE)
        cls.points = checkpoints(REFERENCE, contract.CASES)
        cls.states = [point['state'] for point in cls.points]
        cls.result = cls.states[-1]['needlejet_return']
        cls.events = cls.result['events']
        cls.far_first = checkpoints(contract.FAR_FIRST, contract.loss.prior.CASES)
        cls.far_loss = checkpoints(contract.FAR_LOSS, contract.loss.CASES)

    def test_repeat_and_both_frozen_inputs(self):
        reference = self.record['reference']
        self.assertEqual((self.record['repeat'], reference['profile']), (2, contract.PROFILE))
        for key, path in (('far_first_sha256', contract.FAR_FIRST), ('far_loss_sha256', contract.FAR_LOSS)):
            self.assertEqual(reference[key], hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(read_json(path)['repeat'], 2)
            for field in ('executable_sha256', 'hive_source_sha256', 'map_sha256'):
                self.assertEqual(reference[field], read_json(path)['reference'][field])
        self.assertEqual(contract.normalize(self.points, self.fixture, self.events, self.far_first, self.far_loss), self.result)

    def test_only_declared_actor_and_corresponding_launch_tile_change(self):
        held, ready = self.states[:2]
        self.assertEqual(held['units'][2]['prototype_id'], 2)
        actor = ready['units'][2]
        far = self.far_first[1]['state']['units'][2]
        self.assertEqual(actor, dict(far, x=1, y=5))
        changes = ready['world_tiles']
        self.assertEqual([row[1:3] for row in changes['changed_tiles_after']], [[1, 5], [19, 67], [21, 67], [19, 69]])
        for before, after in zip(changes['changed_tiles_before'], changes['changed_tiles_after'], strict=True):
            if after[1:3] == [1, 5]:
                self.assertEqual((before[6], before[8], before[9] & 3, after[6], after[8], after[9] & 3),
                                 (4, 0, 0, 4, 2, 2))
            else:
                self.assertEqual((before[6], after[6]), (2, 6))
                self.assertEqual(before[:6] + before[7:], after[:6] + after[7:])

    def test_same_six_evaluations_and_native_capital_arrival(self):
        targets = self.far_first[-1]['state']['needlejet_route']['evaluated_targets']
        self.assertEqual([row['target'] for row in self.events[2:8]], [row['tile'] for row in targets])
        self.assertTrue(all(row['option'] == 0 for row in self.events if row['kind'] == 'battle-fight'))
        first = self.events[self.result['capital']['arrival_event']]['actor']
        repeat = self.events[self.result['capital']['tile_rewrite_event']]['actor']
        self.assertEqual((first['x'], first['y'], first['spent']), (1, 3, 3))
        self.assertEqual(repeat, dict(first, spent=30))
        self.assertEqual(self.events[20]['result'], 0)

    def test_second_action_holds_surviving_aircraft_and_far_control_loses_it(self):
        self.assertEqual([self.events[index]['kind'] for index in range(28, 31)],
                         ['air-action-entry', 'battle-fight', 'air-action-return'])
        entry, returned = (self.events[index] for index in (28, 30))
        self.assertEqual((entry['actor']['spent'], entry['actor']['order']), (0, 0))
        self.assertEqual(returned['actor'], dict(entry['actor'], spent=30, order=2))
        self.assertEqual(returned['result'], 1)
        self.assertEqual(self.result['observer_work_at_checkpoints'], [0, 0, 0])
        self.assertEqual((len(self.states[-1]['units']), len(self.far_loss[-1]['state']['units'])), (8, 7))
        self.assertEqual(self.states[-1]['native_entity_locations']['units']['unit-slot:2']['tile'], [1, 3])
        self.assertEqual(self.far_loss[-1]['state']['needlejet_loss']['loss_tile'], [1, 47])

    def test_all_factions_and_measured_hud_survive(self):
        baseline = self.states[0]['world_tiles']['tiles']
        for state in self.states:
            self.assertEqual(len(contract.loss.expansion.recover_terrain(baseline, state['world_tiles'])), 1600)
            self.assertEqual({row['owner'] for row in state['units']}, contract.loss.prior.ROSTER)
            self.assertEqual(set(state['economy']['treasuries']), contract.loss.prior.ROSTER)
            paint = state['presentation']['paint']
            self.assertEqual((paint['size'], paint['space']), ([1024, 768], 'viewport-pixels-top-left'))
            self.assertEqual({name: row['bounds'] for name, row in paint['elements'].items()}, contract.loss.PAINT)
        contract.compare_frozen(self.states, self.far_first, self.far_loss)

    def test_rejects_changed_settled_world_or_invented_home_order(self):
        points = deepcopy(self.points)
        points[3]['state']['units'][1]['damage'] = 1
        with self.assertRaisesRegex(ProtocolError, 'matched non-aircraft actor'):
            contract.normalize(points, self.fixture, self.events, self.far_first, self.far_loss)
        events = deepcopy(self.events)
        events[30]['actor']['order'] = 0
        with self.assertRaisesRegex(ProtocolError, 'air-action-return'):
            contract.normalize(self.points, self.fixture, events, self.far_first, self.far_loss)


if __name__ == '__main__':
    unittest.main()
