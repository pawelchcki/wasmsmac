"""Asset-free checks for original Spartan Colony Pod movement and slot continuity."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_spartan_colony_continuation_contract as contract


REFERENCE = contract.SOURCE.parent / 'observations/smacx-gog-2.0-ai-spartan-colony-continuation.json'


class SpartanColonyContinuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.record = read_json(REFERENCE)
        cls.fixture = case['input']['fixture']
        cls.points = validate_observations(cls.record, suite)[case['id']]['checkpoints']
        cls.states = {point['id']: point['state'] for point in cls.points}
        cls.trace = cls.points[-1]['state']['spartan_colony_continuation_trace']

    def test_two_fresh_worlds_replay_the_exact_accepted_completion_handoff(self):
        self.assertEqual(self.record['repeat'], 2)
        prior = read_json(contract.PRIOR_RECORD)
        ref = self.record['reference']
        self.assertEqual(ref['profile'], contract.PROFILE)
        self.assertEqual(ref['prior_completion_sha256'], hashlib.sha256(contract.PRIOR_RECORD.read_bytes()).hexdigest())
        self.assertEqual(ref['executable_sha256'], prior['reference']['executable_sha256'])
        self.assertEqual(ref['map_sha256'], prior['reference']['map_sha256'])
        earlier = validate_observations(prior, read_json(contract.prior.CASES))[contract.PRIOR_CASE]['checkpoints']
        before = deepcopy(earlier[-1]['state'])
        tiles = contract.expansion.recover_terrain(earlier[0]['state']['terrain']['tiles'], before['terrain'])
        before['terrain'] = contract.expansion.terrain(tiles, tiles)
        before['spartan_colony_continuation_presentation'] = before.pop('spartan_colony_completion_presentation')
        del before['spartan_colony_completion_trace']
        self.assertEqual(before, self.states['year-2121'])

    def test_original_vehicle_action_pairs_record_exact_travel_and_a_revisit(self):
        events = self.trace['events']
        moves = [row for row in events if row['kind'].startswith('pod-action-')]
        self.assertEqual(len(events), 48)
        self.assertEqual(len(moves), 32)
        self.assertEqual([row['turn'] for row in moves[::2]], list(range(21, 37)))
        self.assertEqual([moves[0]['actor']['tile']] + [row['actor']['tile'] for row in moves[1::2]],
                         self.trace['tile_path'])
        for before, after in zip(moves[::2], moves[1::2], strict=True):
            fields = dict(before['actor'], tile=after['actor']['tile'], movement_spent_thirds=3)
            self.assertEqual((before['actor']['movement_spent_thirds'], after['actor'], after['result']),
                             (0, fields, 0))
        self.assertEqual(self.trace['tile_path'][-4:], [[17, 3], [16, 2], [18, 2], [17, 3]])
        self.assertEqual(contract.normalize(self.points, self.fixture, events), self.trace)

    def test_vehicle_removal_changes_the_pod_slot_without_changing_its_identity(self):
        compaction = [row for row in self.trace['events'] if row['kind'].startswith('pod-compaction-')]
        self.assertEqual(len(compaction), 16)
        self.assertEqual([row['active'] for row in compaction[::2]], [2, 3, 4, 7, 3, 6, 6, 4])
        self.assertEqual([(left['actor']['slot'], right['actor']['slot']) for left, right in
                          zip(compaction[::2], compaction[1::2], strict=True)],
                         list(zip(range(18, 10, -1), range(17, 9, -1))))
        for before, after in zip(compaction[::2], compaction[1::2], strict=True):
            self.assertEqual(after['actor'], dict(before['actor'], slot=before['actor']['slot'] - 1))
            self.assertEqual(after['unit_count'], before['unit_count'] - 1)
            self.assertLess(before['removed_actor']['slot'], before['actor']['slot'])
        self.assertEqual([len(self.states[f'year-{year}']['units']) for year in (2126, 2127, 2128)], [21, 17, 16])

    def test_two_same_design_pods_have_distinct_native_slots_and_tiles(self):
        pairs = {2130: [(11, 21, 7), (15, 32, 22)], 2137: [(10, 17, 3), (14, 32, 36)]}
        for year, expected in pairs.items():
            actors = [row for row in self.states[f'year-{year}']['units']
                      if row['owner'] == 'player:5' and row['prototype_id'] == 0]
            self.assertEqual([(u['native_slot'], u['x'], u['y']) for u in actors], expected)
            self.assertEqual([u['home_native_slot'] for u in actors], [4, 4])
        self.assertEqual((self.trace['last_observed_year'], self.trace['founding_events'],
                          self.trace['tracked_pod_removals']), (2137, 0, 0))

    def test_all_factions_and_complete_chained_map_keep_the_measured_location_spaces(self):
        baseline = self.points[0]['state']['terrain']['tiles']
        for point in self.points:
            state = point['state']
            self.assertEqual({row['id'] for row in state['players']}, contract.expansion.ROSTER)
            self.assertEqual(len(state['bases']), 7)
            self.assertEqual(len(state['capital_guard_native']['relations']), 56)
            self.assertEqual(len(state['unit_designs']['city_queues']), 7)
            baseline = contract.expansion.recover_terrain(baseline, state['terrain'])
            self.assertEqual(len(baseline), 1600)
            paint = state['spartan_colony_continuation_presentation']
            self.assertEqual((paint['space'], paint['size']), ('viewport-pixels-top-left', [1024, 768]))
            self.assertEqual(paint['elements']['gaia-city']['bounds'], [488, 235, 569, 246])
        final = self.states['year-2137']
        self.assertEqual(final['native_entity_locations']['units']['unit-slot:10'],
                         {'tile': [17, 3], 'visibility_mask': 36})
        self.assertEqual(final['spartan_colony_continuation_presentation']['elements']['gaia-governor-project']['bounds'],
                         [466, 249, 589, 260])

    def test_rejects_invented_founding_slot_reassignment_or_an_unmatched_terrain_base(self):
        events = deepcopy(self.trace['events'])
        event = next(row for row in events if row['kind'] == 'pod-compaction-return')
        event['actor']['slot'] -= 1
        with self.assertRaisesRegex(ProtocolError, 'vehicle compaction continuity'):
            contract.check_events(events)
        events = deepcopy(self.trace['events'])
        events[-1]['kind'] = 'colony-build-entry'
        with self.assertRaisesRegex(ProtocolError, 'ordered action/compaction pairs'):
            contract.check_events(events)
        points = deepcopy(self.points)
        points[-1]['state']['terrain']['baseline_census_sha256'] = '0' * 64
        with self.assertRaisesRegex(ProtocolError, 'exact shared tile baseline'):
            contract.check_world(points)


if __name__ == '__main__':
    unittest.main()
