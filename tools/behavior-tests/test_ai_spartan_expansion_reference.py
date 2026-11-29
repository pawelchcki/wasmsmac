"""Asset-free checks for the original stock Colony Pod production boundary."""

from copy import deepcopy
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_spartan_expansion_contract as contract


REFERENCE = contract.SOURCE.parent / 'observations/smacx-gog-2.0-ai-spartan-expansion.json'


class OriginalSpartanExpansionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = read_json(contract.CASES)
        case, = cases['cases']
        cls.fixture = case['input']['fixture']
        cls.record = read_json(REFERENCE)
        cls.points = validate_observations(cls.record, cases)[case['id']]['checkpoints']
        cls.states = [point['state'] for point in cls.points]
        cls.trace = cls.states[-1]['spartan_expansion_trace']
        cls.events = cls.trace['events']

    def test_two_fresh_originals_and_exact_frozen_my2138_world(self):
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.record['reference']['profile'], contract.PROFILE)
        self.assertEqual(self.record['reference']['prior_recon_record_sha256'],
                         'b1803e2fecd2d7fc87b607e51a81d71198336f9ec483833a76a76a7bf3642dfd')
        previous = validate_observations(read_json(contract.PREFIX_RECORD), read_json(contract.prior.CASES))
        before = deepcopy(previous[contract.PREFIX_CASE]['checkpoints'][-1]['state'])
        self.assertEqual(self.states[0]['terrain']['census_sha256'], before['terrain']['census_sha256'])
        for key in ('terrain', 'university_locations', 'spartan_recon_use_trace'):
            del before[key]
        self.assertEqual({k: v for k, v in self.states[0].items() if k != 'terrain'}, before)

    def test_sampled_population_nutrients_and_current_project_match_actual_stock(self):
        cities = [contract.city(state) for state in self.states]
        self.assertEqual([(c['population'], c['project']['id'], c['resources']['nutrients']) for c in cities],
                         [(1, 0, 0)] * 5)
        self.assertEqual([c['resources']['minerals'] for c in cities], [19, 32, 33, 44, 49])
        self.assertEqual([q['id'] for q in self.points], contract.PHASES)
        self.assertEqual(self.trace['spartan_colony_pods'], 0)

    def test_full_thirty_round_native_production_and_final_selector(self):
        pairs = self.events[:-2]
        self.assertEqual(len(self.events), 62)
        for offset, (entry, returned) in enumerate(zip(pairs[::2], pairs[1::2], strict=True)):
            with self.subTest(native_turn=38 + offset):
                self.assertEqual((entry['kind'], returned['kind']), ('production-entry', 'production-return'))
                self.assertEqual((entry['turn'], returned['turn'], entry['minerals'], returned['minerals']),
                                 (38 + offset, 38 + offset, 19 + offset, 20 + offset))
                self.assertEqual((entry['project_id'], returned['project_id'], returned['result']), (0, 0, 0))
        select, returned = self.events[-2:]
        self.assertEqual((select['kind'], returned['kind'], returned['turn']), ('selection-entry', 'selection-return', 67))
        self.assertEqual((select['project_id'], select['minerals'], returned['selected']), (0, 49, 0))
        self.assertEqual(contract.normalize(self.points, self.fixture, self.events), self.trace)

    def test_all_seven_factions_and_current_actor_locations_are_present(self):
        for state, count, scout in zip(self.states, contract.UNIT_COUNTS, contract.SCOUT_TILES, strict=True):
            self.assertEqual({p['id'] for p in state['players']}, contract.ROSTER)
            self.assertEqual(set(state['research']), contract.ROSTER)
            self.assertEqual(len(state['bases']), 7)
            self.assertEqual(len(state['unit_designs']['city_queues']), 7)
            self.assertEqual(len(state['units']), count)
            spartan = [u for u in state['units'] if u['owner'] == 'player:5']
            self.assertEqual([(u['native_slot'], u['prototype_id'], [u['x'], u['y']]) for u in spartan],
                             [(2, 320, scout), (6, 320, [32, 20])])

    def test_all_maps_reconstruct_from_verified_rows_and_complete_census(self):
        start = self.states[0]['terrain']
        self.assertEqual(len(start['tiles']), 1600)
        for state in self.states[1:]:
            snapshot = state['terrain']
            self.assertNotIn('tiles', snapshot)
            tiles = contract.recover_terrain(start['tiles'], snapshot)
            self.assertEqual(len(tiles), 1600)
            self.assertEqual(contract.census_digest(tiles), snapshot['census_sha256'])
            before, after = snapshot['changed_tiles_before'], snapshot['changed_tiles_after']
            self.assertEqual(len(before), len(after))
            self.assertEqual([row[:3] for row in before], [row[:3] for row in after])
            self.assertEqual([(old, new) for old, new in zip(start['tiles'], tiles, strict=True) if old != new],
                             list(zip(before, after, strict=True)))

    def test_gaian_colony_pod_paint_and_hidden_spartan_locations_are_separate(self):
        last = self.states[-1]
        view = last['capital_guard_presentation']
        self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
        self.assertEqual(view['elements']['mission-year']['label'], 'MISSION YEAR 2168')
        self.assertEqual(view['elements']['gaian-unit']['label'], 'COLONY POD')
        self.assertEqual(view['elements']['gaian-unit']['bounds'], [39, 642, 101, 653])
        self.assertEqual(view['elements']['turn-complete']['bounds'], [839, 579, 957, 589])
        self.assertEqual(last['native_entity_locations']['units']['unit-slot:6'],
                         {'tile': [32, 20], 'visibility_mask': 32})

    def test_rejects_grid_or_delta_tampering(self):
        baseline = self.states[0]['terrain']['tiles']
        late = deepcopy(self.states[-1]['terrain'])
        late['changed_tiles_before'][0][6] ^= 2
        with self.assertRaisesRegex(ProtocolError, 'delta missed its exact prior row'):
            contract.recover_terrain(baseline, late)
        late = deepcopy(self.states[-1]['terrain'])
        late['changed_tiles_after'][0][6] ^= 2
        with self.assertRaisesRegex(ProtocolError, 'do not match their live census'):
            contract.recover_terrain(baseline, late)

    def test_rejects_invented_pod_allocation_and_changed_production_input(self):
        events = deepcopy(self.events)
        events.insert(-2, {'kind': 'allocation-entry', 'owner': 5, 'turn': 67, 'prototype': 0})
        with self.assertRaisesRegex(ProtocolError, 'native production or final Colony Pod selection differs'):
            contract.normalize(self.points, self.fixture, events)
        with self.assertRaisesRegex(ProtocolError, 'requires the frozen stock campaign'):
            contract.normalize(self.points, dict(self.fixture, reference_rng_seed=2), self.events)


if __name__ == '__main__':
    unittest.main()
