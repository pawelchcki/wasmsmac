"""Asset-free checks for the original University Probe's two missions."""

from copy import deepcopy
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_university_probe_tactics_contract as trace
from state_trace import ai_turn_order_win as original
from state_trace.schema import validate_reference_output


REFERENCE = trace.DIRECTORY / 'observations/smacx-gog-2.0-ai-university-probe-tactics.json'


class UniversityProbeTacticsReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite, cls.record = read_json(trace.CASES), read_json(REFERENCE)
        cls.cases = suite['cases']
        recorded = validate_observations(cls.record, suite)
        cls.rows = [dict(output=recorded[case['id']]) for case in cls.cases]
        cls.points = [validate_reference_output(row['output'], case['input']) for row, case in zip(cls.rows, cls.cases, strict=True)]
        cls.states = [{point['id']: point['state'] for point in points} for points in cls.points]
        cls.results = [state['settled']['probe_tactics'] for state in cls.states]

    def test_exact_fresh_originals_and_distinct_source_grant(self):
        ref = self.record['reference']
        self.assertEqual((self.record['repeat'], ref['profile'], ref['executable_sha256']),
                         (2, trace.PROFILE, original.EXECUTABLE_SHA256))
        self.assertEqual(list(ref['loaded_source_sha256'].values()),
                         ['8596d1e7777658494223720f54dec23646dfbd4b7cb4629562cda5347ea279d1',
                          '7103e166aa90c6ad93207b47ef900c10c1012a364ba8915ad5629e538dcdeb48'])
        for case, points, result in zip(self.cases, self.points, self.results, strict=True):
            trace.check_input(case['input'])
            wants_map = case['input']['fixture']['grant_ecology']
            self.assertEqual(trace.normalize(points, result['events'], result['events_before_acknowledgment'], wants_map), result)
        trace.check_pair(self.rows)

    def test_actual_operation_choice_and_acknowledgment_hardware_order(self):
        for result in self.results:
            self.assertEqual((len(result['events']), result['events_before_acknowledgment']), (14, 9))
            entry = result['events'][8]
            self.assertEqual((entry['kind'], entry['active'], entry['base_slot'], entry['target_vehicle_slot'], entry['call_flag']),
                             ('probe-entry', 3, 0, -1, 1))
            self.assertEqual(entry['actor'], {'slot': 3, 'owner': 3, 'prototype_id': 6, 'mission_id': 0, 'x': 19, 'y': 69})
            self.assertEqual([result['events'][-1]['actor'][key] for key in ('x', 'y')], [12, 8])
        map_award, technology_award = [result['events'][9] for result in self.results]
        self.assertEqual((map_award['kind'], map_award['tile'], map_award['visibility_mask']),
                         ('world-map-visibility-write', [18, 64], 10))
        self.assertEqual((technology_award['kind'], technology_award['centauri_ecology_owner_mask']),
                         ('centauri-ecology-ownership-write', 10))

    def test_only_map_download_copies_the_remaining_19_gaian_known_tiles(self):
        map_run, technology_run = self.states
        copied = map_run['settled']['probe_tactics']['copied_tiles']
        self.assertEqual(len(copied), 19)
        self.assertIn([18, 64], copied)
        self.assertEqual(technology_run['settled']['probe_tactics']['copied_tiles'], [])
        for states, expected in ((map_run, (2, 1)), (technology_run, (0, 0))):
            at_notice = states['notice']['base_knowledge']
            after = states['settled']['base_knowledge']
            self.assertEqual((at_notice['traded_maps_masks_by_player'][2],
                              at_notice['base_visibility'][0]['reported_population_bytes'][3]), (0, 0))
            self.assertEqual((after['traded_maps_masks_by_player'][2],
                              after['base_visibility'][0]['reported_population_bytes'][3]), expected)
            self.assertEqual([state['native_probe']['team_fields']['morale'] for state in states.values()], [1, 1, 1, 2])
        for states, count in zip(self.states, (42, 23), strict=True):
            self.assertEqual([state['base_knowledge']['visible_tile_count_by_player'][2] for state in states.values()], [21, 23, 23, count])
            initial = states['held']['terrain']['tiles']
            before = {tuple(row[1:3]): row for row in trace.check_locations(states['notice'], initial)}
            after = {tuple(row[1:3]): row for row in trace.check_locations(states['settled'], initial)}
            self.assertEqual({tile for tile, prior in before.items() if (prior[6], after[tile][6]) == (2, 10)},
                             {tuple(tile) for tile in copied} if count == 42 else set())

    def test_original_research_masks_and_overt_capital_choices(self):
        self.assertEqual([result['centauri_ecology_owner_masks'] for result in self.results], [[10, 10, 10, 10], [2, 2, 2, 10]])
        for states, expected in zip(self.states, ([(1, 10)] * 2 + [(1, 11)] * 2, [(2, 5)] * 2 + [(0, 6)] * 2), strict=True):
            projects = []
            for phase, world in states.items():
                city, = [base for base in world['bases'] if base['owner'] == 'player:3']
                projects.append((city['project']['id'], city['resources']['minerals']))
                self.assertEqual([city['x'], city['y']], [12, 8])
                self.assertEqual(world['native_probe']['applied_physics_owner_mask'], 8 if phase in ('notice', 'settled') else 0)
            self.assertEqual(projects, expected)
            self.assertEqual(states['settled']['research']['player:3']['owned_tech_ids'], [2, 3, 6])

    def test_all_actor_locations_and_actual_modal_geometry(self):
        for index, states in enumerate(self.states):
            baseline = states['held']['terrain']['tiles']
            for phase, state in states.items():
                self.assertEqual({row['id'] for row in state['players']}, trace.ROSTER)
                self.assertEqual({row['owner'] for row in state['units']}, trace.ROSTER)
                self.assertEqual({row['owner'] for row in state['bases']}, trace.ROSTER)
                self.assertEqual(len(trace.check_locations(state, baseline)), 1600)
                team = trace.team(state)
                self.assertEqual((team['native_slot'], team['home_native_slot']), (3, -1))
                self.assertEqual([team['x'], team['y']], [19, 69] if phase in ('prepared', 'notice') else [12, 8])
                trace.check_paint(state, phase, index == 0)
            notice = states['notice']['presentation']
            self.assertEqual(notice['notice_bounds'], [172, 255, 852, 546])
            self.assertEqual(notice['ok']['bounds'], [182, 422, 840, 442])
            self.assertEqual(states['settled']['presentation']['elements']['mission-year']['label'], 'MISSION YEAR 2102')

    def test_guards_reject_an_early_or_misattributed_effect(self):
        for mutation in ('early', 'owner', 'tile', 'modal'):
            with self.subTest(mutation=mutation):
                points, result = deepcopy(self.points[0]), deepcopy(self.results[0])
                if mutation == 'early':
                    result['events_before_acknowledgment'] -= 1
                elif mutation == 'owner':
                    result['events'][8]['actor']['owner'] = 2
                elif mutation == 'tile':
                    result['events'][9]['tile'] = [18, 66]
                else:
                    points[2]['state']['diplomacy']['modal'] = 0
                with self.assertRaises(ProtocolError):
                    trace.normalize(points, result['events'], result['events_before_acknowledgment'], True)


if __name__ == '__main__':
    unittest.main()
