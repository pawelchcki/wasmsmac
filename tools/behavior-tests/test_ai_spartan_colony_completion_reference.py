"""Asset-free checks for the native Spartan Colony Pod production and placement trace."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_spartan_colony_completion_contract as contract


REFERENCE = contract.SOURCE.parent / 'observations/smacx-gog-2.0-ai-spartan-colony-completion.json'


class SpartanColonyCompletionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.record = read_json(REFERENCE)
        cls.fixture = case['input']['fixture']
        cls.points = validate_observations(cls.record, suite)[case['id']]['checkpoints']
        cls.states = {point['id']: point['state'] for point in cls.points}
        cls.trace = cls.points[-1]['state']['spartan_colony_completion_trace']

    def test_two_fresh_originals_share_the_existing_proven_farm_resource_input(self):
        self.assertEqual(self.record['repeat'], 2)
        reference = self.record['reference']
        self.assertEqual(reference['profile'], contract.PROFILE)
        self.assertEqual(reference['prior_rival_pods_sha256'], hashlib.sha256(contract.PRIOR_RECORD.read_bytes()).hexdigest())
        earlier = read_json(contract.PRIOR_RECORD)
        self.assertEqual(reference['map_sha256'], earlier['reference']['map_sha256'])
        self.assertEqual(reference['executable_sha256'], earlier['reference']['executable_sha256'])
        old = validate_observations(earlier, read_json(contract.PRIOR_CASES))[contract.PRIOR_CASE]['checkpoints']
        known = {point['id']: point['state'] for point in old}
        for phase in ('first-city', 'year-2109', 'year-2114'):
            source = dict(known[phase])
            source.pop('initial_tile_census', None)
            self.assertEqual({key: self.states[phase][key] for key in source}, source)

    def test_natural_size_two_precedes_growth_and_actual_build_from_size_three(self):
        phases = ('year-2109', 'year-2114', 'year-2117', 'year-2118', 'year-2119')
        rows = [contract.expansion.city(self.states[phase]) for phase in phases]
        self.assertEqual([(city['population'], city['resources']['nutrients'],
                           city['resources']['minerals'], city['worked_tile_mask']) for city in rows],
                         [(2, 4, 4, 7), (2, 24, 19, 7), (3, 5, 28, 15), (3, 10, 31, 15), (2, 14, 1, 7)])
        self.assertEqual([city['project']['id'] for city in rows], [0] * 5)

    def test_actual_native_debit_and_allocation_prove_the_completion(self):
        events = self.trace['events']
        self.assertEqual(len(events), 31)
        build = [row for row in events if row['turn'] == 18]
        self.assertEqual([row['kind'] for row in build], list(contract.BUILD_EDGES))
        self.assertEqual([(row['minerals'], row.get('required_minerals')) for row in build[:4]],
                         [(31, None), (34, 33), (34, 33), (1, None)])
        self.assertEqual((build[3]['unit_count'], build[4]['unit_count'], build[7]['result']), (18, 19, 0))
        self.assertEqual(self.trace['created_actor'], {'slot': 18, 'owner': 5, 'tile': [32, 20], 'prototype': 0,
                                                       'home': 4, 'movement_spent': 0})
        self.assertEqual(contract.normalize(self.points, self.fixture, events), self.trace)

    def test_original_selection_repeats_colony_pod_as_population_and_worked_mask_change(self):
        steps = [row for row in self.trace['events'] if row['turn'] == 18 and 'selection' in row['kind']]
        self.assertEqual([(r['resources']['population'], r['resources']['mask'], r['resources']['nutrients_stored'],
                           r.get('selected')) for r in steps],
                         [(2, 15, 10, None), (2, 7, 10, 0), (2, 7, 14, None), (2, 7, 14, 0)])
        comparisons = [row for row in self.trace['events'] if row['kind'] == 'production-mineral-compare']
        self.assertEqual([(r['turn'], r['minerals'], r['required_minerals']) for r in comparisons],
                         [(13, 19, 33), (14, 22, 30), (15, 25, 33), (16, 28, 33),
                          (17, 31, 33), (18, 34, 33), (19, 4, 33), (20, 7, 33)])

    def test_actual_pod_retains_native_identity_home_and_three_settled_locations(self):
        for turn, (tile, mask) in contract.POD_POSITIONS.items():
            state = self.states[f'year-{turn + 2100}']
            actor, = [row for row in state['units'] if row['id'] == contract.POD_ID]
            self.assertEqual(([actor['x'], actor['y']], actor['owner'], actor['home_native_slot'],
                              actor['prototype_id'], actor['movement_spent_thirds'], actor['order_code']),
                             (tile, 'player:5', 4, 0, 3, 0))
            self.assertEqual(state['native_entity_locations']['units'][contract.POD_ID],
                             {'tile': tile, 'visibility_mask': mask})
            self.assertFalse(mask & 2)

    def test_all_faction_state_and_gaian_colony_pod_label_have_confirmed_coordinates(self):
        baseline = self.points[0]['state']['terrain']['tiles']
        for state in self.states.values():
            self.assertEqual({row['id'] for row in state['players']}, contract.expansion.ROSTER)
            self.assertEqual(len(state['capital_guard_native']['relations']), 56)
            self.assertEqual(len(state['unit_designs']['city_queues']), 7)
            self.assertEqual(len(contract.expansion.recover_terrain(baseline, state['terrain'])), 1600)
            paint = state['spartan_colony_completion_presentation']
            self.assertEqual((paint['space'], paint['size']), ('viewport-pixels-top-left', [1024, 768]))
            if state['turn'] != 1:
                self.assertEqual(paint['elements']['gaia-governor-project']['label'], '(GOV: COLONY POD)')
                self.assertEqual(paint['elements']['gaia-city']['bounds'], [488, 235, 569, 246])
                self.assertEqual(state['bases'][0]['project']['id'], 0)

    def test_rejects_unobserved_actor_placement_or_mutated_debit(self):
        events = deepcopy(self.trace['events'])
        birth = next(row for row in events if row['kind'] == 'allocation-return')
        birth['actor']['tile'][1] = 18
        with self.assertRaisesRegex(ProtocolError, 'debit or allocated Colony Pod'):
            contract.check_events(events)
        points = deepcopy(self.points)
        settled = points[-1]['state']
        settled['native_entity_locations']['units'][contract.POD_ID]['visibility_mask'] |= 2
        with self.assertRaisesRegex(ProtocolError, 'actor or city location correspondence'):
            contract.check_world(points)


if __name__ == '__main__':
    unittest.main()
