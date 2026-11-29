"""Asset-free checks for original second Spartan Colony Pod production and regrowth."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_spartan_second_colony_contract as contract


REFERENCE = contract.SOURCE.parent / 'observations/smacx-gog-2.0-ai-spartan-second-colony.json'


class SpartanSecondColonyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.record = read_json(REFERENCE)
        cls.fixture = case['input']['fixture']
        cls.points = validate_observations(cls.record, suite)[case['id']]['checkpoints']
        cls.states = {point['id']: point['state'] for point in cls.points}
        cls.trace = cls.points[-1]['state']['spartan_second_colony_trace']

    def test_two_fresh_originals_keep_the_frozen_source_and_shared_worlds(self):
        self.assertEqual(self.record['repeat'], 2)
        previous = read_json(contract.PRIOR_RECORD)
        ref = self.record['reference']
        self.assertEqual(ref['profile'], contract.PROFILE)
        self.assertEqual(ref['prior_continuation_sha256'], hashlib.sha256(contract.PRIOR_RECORD.read_bytes()).hexdigest())
        self.assertEqual(ref['map_sha256'], previous['reference']['map_sha256'])
        self.assertEqual(ref['executable_sha256'], previous['reference']['executable_sha256'])
        old = validate_observations(previous, read_json(contract.prior.CASES))[contract.PRIOR_CASE]['checkpoints']
        for point in old:
            phase = point['id']
            if phase not in self.states:
                continue
            source, current = deepcopy(point['state']), deepcopy(self.states[phase])
            self.assertEqual(source.pop('terrain')['census_sha256'], current.pop('terrain')['census_sha256'])
            current['spartan_colony_continuation_presentation'] = current.pop('spartan_second_colony_presentation')
            self.assertEqual(current, source)

    def test_original_mineral_debit_precedes_the_distinct_pod_allocation(self):
        self.assertEqual(len(self.trace['events']), 14)
        frame = [row for row in self.trace['events'] if row['turn'] == contract.BUILD_TURN]
        self.assertEqual([row['kind'] for row in frame], list(contract.COMPLETED))
        self.assertEqual([(r['minerals'], r.get('required_minerals')) for r in frame[:4]],
                         [(31, None), (34, 33), (34, 33), (1, None)])
        self.assertEqual((frame[3]['unit_count'], frame[4]['unit_count']), (17, 18))
        self.assertEqual(frame[3]['first_pod'], frame[4]['first_pod'])
        self.assertEqual(self.trace['first_pod_during_allocation'], contract.actor(12, [23, 7]))
        self.assertEqual(self.trace['new_pod'], contract.actor(17, [32, 20]))

    def test_actual_production_and_growth_restore_size_three_before_settlement(self):
        frame = [row for row in self.trace['events'] if row['turn'] == 29]
        wanted = [frame[i] for i in (0, 4, 5, 6, 7)]
        self.assertEqual([(r['resources']['population'], r['resources']['nutrients_stored'],
                           r['resources']['mask'], r['project_id']) for r in wanted],
                         [(3, 30, 15, 0), (3, 30, 15, 0), (2, 30, 7, 322), (2, 30, 7, 322), (3, 5, 15, 322)])
        self.assertEqual(frame[5]['result'], 0)
        self.assertEqual([self.trace[key] for key in ('production_entry_population', 'production_return_population',
                                                    'growth_return_population')], [3, 2, 3])
        self.assertEqual([contract.expansion.city(state)['population'] for state in self.states.values()], [3] * 4)

    def test_the_new_project_has_its_own_later_original_comparison(self):
        events = [r for r in self.trace['events'] if r['kind'] == 'second-mineral-compare']
        self.assertEqual([(r['turn'], r['project_id'], r['minerals'], r['required_minerals']) for r in events],
                         [(28, 0, 31, 33), (29, 0, 34, 33), (30, 322, 3, 22)])
        self.assertEqual(contract.expansion.city(self.states['year-2130'])['project'],
                         {'id': 322, 'name': 'synthmetal-garrison'})
        self.assertEqual(contract.normalize(self.points, self.fixture, self.trace['events']), self.trace)

    def test_both_spartan_pods_have_distinct_native_slots_and_positions(self):
        settled = dict(year_2130=[(11, [21, 7]), (15, [32, 22])],
                       year_2131=[(11, [20, 6]), (15, [32, 24])])
        for phase, expected in settled.items():
            state = self.states[phase.replace('_', '-')]
            actors = [r for r in state['units'] if r['owner'] == 'player:5' and r['prototype_id'] == 0]
            self.assertEqual([(r['native_slot'], [r['x'], r['y']]) for r in actors], expected)
            self.assertEqual([r['home_native_slot'] for r in actors], [4, 4])
            for actor in actors:
                self.assertFalse(state['native_entity_locations']['units'][actor['id']]['visibility_mask'] & 2)

    def test_all_factions_and_measured_gaian_pixels_remain_available(self):
        tiles = self.points[0]['state']['terrain']['tiles']
        for state in self.states.values():
            self.assertEqual({row['id'] for row in state['players']}, contract.expansion.ROSTER)
            self.assertEqual(len(state['unit_designs']['city_queues']), 7)
            self.assertEqual(len(state['capital_guard_native']['relations']), 56)
            tiles = contract.expansion.recover_terrain(tiles, state['terrain'])
            self.assertEqual(len(tiles), 1600)
            paint = state['spartan_second_colony_presentation']
            self.assertEqual((paint['space'], paint['size']), ('viewport-pixels-top-left', [1024, 768]))
            self.assertEqual(paint['elements']['gaia-governor-project']['bounds'], [479, 249, 575, 260])

    def test_rejects_staged_size_two_or_a_duplicate_actor_identity(self):
        events = deepcopy(self.trace['events'])
        new_build = next(row for row in events if row['turn'] == 29)
        new_build['resources']['population'] = 2
        with self.assertRaisesRegex(ProtocolError, 'intermediate city resources or size'):
            contract.check_events(events)
        events = deepcopy(self.trace['events'])
        allocation = next(row for row in events if row['kind'] == 'second-allocation-return')
        allocation['new_actor'] = allocation['first_pod']
        with self.assertRaisesRegex(ProtocolError, 'independently allocated actor'):
            contract.check_events(events)


if __name__ == '__main__':
    unittest.main()
