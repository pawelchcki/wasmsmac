"""Asset-free checks for original Spartan Synthmetal Garrison production and placement."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_spartan_late_unit_contract as contract


REFERENCE = contract.SOURCE.parent / 'observations/smacx-gog-2.0-ai-spartan-late-unit.json'


class SpartanLateUnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.record = read_json(REFERENCE)
        cls.fixture = case['input']['fixture']
        cls.points = validate_observations(cls.record, suite)[case['id']]['checkpoints']
        cls.states = {point['id']: point['state'] for point in cls.points}
        cls.trace = cls.points[-1]['state']['spartan_late_unit_trace']

    def test_exact_fresh_original_repeats_keep_the_prior_map_and_native_world(self):
        self.assertEqual(self.record['repeat'], 2)
        previous = read_json(contract.PRIOR_RECORD)
        ref = self.record['reference']
        self.assertEqual(ref['profile'], contract.PROFILE)
        self.assertEqual(ref['prior_second_colony_sha256'], hashlib.sha256(contract.PRIOR_RECORD.read_bytes()).hexdigest())
        self.assertEqual(ref['map_sha256'], previous['reference']['map_sha256'])
        self.assertEqual(ref['executable_sha256'], previous['reference']['executable_sha256'])
        continuing = contract.prior.prior
        archives = validate_observations(read_json(contract.prior.PRIOR_RECORD), read_json(continuing.CASES))
        previous_points = archives['gaian-original-spartan-colony-pod-continuation']['checkpoints']
        expected = deepcopy(previous_points[-1]['state'])
        tiles = previous_points[0]['state']['terrain']['tiles']
        for point in previous_points:
            tiles = contract.expansion.recover_terrain(tiles, point['state']['terrain'])
        expected['terrain'] = contract.expansion.terrain(tiles, tiles)
        expected['spartan_late_unit_presentation'] = expected.pop('spartan_colony_continuation_presentation')
        del expected['spartan_colony_continuation_trace']
        self.assertEqual(expected, self.states['year-2137'])

    def test_original_laser_squad_comparisons_stay_below_cost_until_a_different_project(self):
        compare = [row for row in self.trace['events'] if row['kind'] == 'garrison-mineral-compare']
        self.assertEqual([(r['turn'], r['project_id'], r['minerals'], r['required_minerals']) for r in compare],
                         [(37, 323, 17, 33), (38, 323, 19, 33), (39, 323, 21, 33), (40, 323, 23, 33),
                          (41, 323, 25, 33), (42, 323, 27, 33), (43, 322, 29, 22), (44, 323, 8, 33)])
        self.assertEqual([contract.expansion.city(p['state'])['project']['id'] for p in self.points],
                         [323, 323, 322, 323, 323])

    def test_native_debit_and_allocator_birth_follow_the_actual_garrison_project(self):
        events = self.trace['events']
        self.assertEqual(len(events), 31)
        frame = [r for r in events if r['turn'] == 43]
        self.assertEqual([r['kind'] for r in frame], list(contract.BUILD + contract.ACTION))
        self.assertEqual([r['minerals'] for r in frame[:6]], [27, 29, 29, 7, 7, 7])
        self.assertEqual((frame[2]['required_minerals'], frame[3]['requested_design'], frame[3]['requested_tile']),
                         (22, 322, [32, 20]))
        self.assertEqual((frame[3]['unit_count'], frame[4]['unit_count'], frame[5]['result']), (18, 19, 0))
        self.assertEqual((frame[5]['resources']['population'], frame[5]['project_id']), (4, 323))
        self.assertEqual(self.trace['created_actor'], contract.actor(0, 0))
        self.assertEqual(contract.normalize(self.points, self.fixture, events), self.trace)

    def test_both_native_actions_remain_at_capital_with_the_older_scout(self):
        events = [row for row in self.trace['events'] if row['kind'] in contract.ACTION]
        self.assertEqual([(r['turn'], r['actor']['order_code'], r['actor']['movement_spent_thirds'],
                           r['actor']['tile'], r.get('result')) for r in events],
                         [(43, 24, 0, [32, 20], None), (43, 2, 3, [32, 20], 1),
                          (44, 2, 0, [32, 20], None), (44, 2, 3, [32, 20], 1)])
        for phase in ('year-2144', 'year-2145'):
            state = self.states[phase]
            stack = [u for u in state['units'] if [u['x'], u['y']] == [32, 20] and u['owner'] == 'player:5']
            self.assertEqual([(u['native_slot'], u['prototype_id'], u['home_native_slot'], u['order_code']) for u in stack],
                             [(2, 320, 4, 2), (18, 322, 4, 2)])
            self.assertEqual(state['native_entity_locations']['units']['unit-slot:18'],
                             {'tile': [32, 20], 'visibility_mask': 32})

    def test_all_factions_keep_original_queues_positions_terrain_and_painted_gaian_controls(self):
        tiles = self.points[0]['state']['terrain']['tiles']
        for state in self.states.values():
            self.assertEqual({r['id'] for r in state['players']}, contract.expansion.ROSTER)
            self.assertEqual(len(state['unit_designs']['city_queues']), 7)
            self.assertEqual(len(state['capital_guard_native']['relations']), 56)
            tiles = contract.expansion.recover_terrain(tiles, state['terrain'])
            self.assertEqual(len(tiles), 1600)
            paint = state['spartan_late_unit_presentation']
            self.assertEqual((paint['space'], paint['size']), ('viewport-pixels-top-left', [1024, 768]))
            self.assertEqual(paint['elements']['gaia-governor-project']['bounds'], [466, 249, 589, 260])

    def test_rejects_fabricated_active_project_and_alternative_movement(self):
        events = deepcopy(self.trace['events'])
        next(row for row in events if row['kind'] == 'garrison-allocation-entry')['project_id'] = 323
        with self.assertRaisesRegex(ProtocolError, 'selected native city resources or active design'):
            contract.check_events(events)
        events = deepcopy(self.trace['events'])
        next(row for row in events if row['kind'] == 'garrison-action-return')['actor']['tile'] = [33, 21]
        with self.assertRaisesRegex(ProtocolError, 'stationary native actions'):
            contract.check_events(events)


if __name__ == '__main__':
    unittest.main()
