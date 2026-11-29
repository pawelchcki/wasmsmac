"""Asset-free checks for original Spartan production after one changed population byte."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_spartan_colony_population_contract as contract


REFERENCE = contract.SOURCE.parent / 'observations/smacx-gog-2.0-ai-spartan-colony-population.json'


class OriginalSpartanColonyPopulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = read_json(contract.CASES)
        case, = cases['cases']
        cls.fixture = case['input']['fixture']
        cls.record = read_json(REFERENCE)
        cls.points = validate_observations(cls.record, cases)[case['id']]['checkpoints']
        cls.states = [point['state'] for point in cls.points]
        cls.trace = cls.states[-1]['spartan_colony_population_trace']

    def test_frozen_stock_world_and_two_new_independent_originals(self):
        self.assertEqual(self.record['repeat'], 2)
        reference = self.record['reference']
        self.assertEqual(reference['profile'], contract.PROFILE)
        self.assertEqual(reference['prior_stock_sha256'], hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        stock = validate_observations(read_json(contract.PREFIX_RECORD), read_json(contract.stock.CASES))
        frozen = deepcopy(stock[contract.PREFIX_CASE]['checkpoints'][-1]['state'])
        self.assertEqual(self.states[0]['terrain']['census_sha256'], frozen['terrain']['census_sha256'])
        for field in ('terrain', 'spartan_expansion_trace'):
            del frozen[field]
        self.assertEqual(frozen, {k: v for k, v in self.states[0].items()
                                  if k not in ('terrain', 'spartan_resources', 'native_editor_flags')})

    def test_original_warning_measures_no_selection_and_exact_cancellation(self):
        initial, warning, closed, prepared, *_ = self.states
        layout = warning['editor_warning_presentation']
        controls = {row['id']: row for row in layout['elements']}
        self.assertEqual((layout['space'], layout['size']), ('viewport-pixels-top-left', [1024, 768]))
        self.assertEqual(controls['editor-warning']['bounds'], [190, 255, 836, 548])
        self.assertEqual((controls['editor-no']['selected'], controls['editor-no']['bounds']),
                         (True, [212, 340, 809, 360]))
        self.assertEqual((controls['editor-yes']['selected'], controls['editor-yes']['bounds']),
                         (False, [212, 362, 809, 382]))
        self.assertEqual(controls['editor-ok']['bounds'], [212, 392, 809, 412])
        self.assertEqual(contract.comparable(initial), contract.comparable(closed))
        self.assertEqual(initial['capital_guard_presentation'], prepared['capital_guard_presentation'])
        self.assertEqual([state['native_editor_flags'] for state in self.states], [contract.EDITOR_FLAGS] * 6)

    def test_population_is_the_only_input_and_worker_count_is_derived(self):
        stock, _, _, declared, *_ = self.states
        receipt = self.trace['fixture_receipt']
        self.assertEqual(receipt, dict(contract.INPUT, editor_cancelled_exact=True, guarded_bytes=contract.FOOTPRINT))
        before = contract.stock.city(stock)
        expected = deepcopy(before)
        expected['population'] = 2
        expected['jobs']['workers'] = 1
        self.assertEqual(contract.stock.city(declared), expected)
        self.assertEqual(declared['unit_designs'], stock['unit_designs'])
        self.assertEqual(declared['spartan_resources'], dict(stock['spartan_resources'], population=2))
        self.assertEqual(stock['terrain']['census_sha256'], declared['terrain']['census_sha256'])

    def test_native_production_and_original_settled_city_did_not_create_a_pod(self):
        events = self.trace['events']
        contract.check_events(events)
        returns = [row for row in events if row['kind'] == 'production-return']
        self.assertEqual([(r['turn'], r['minerals'], r['project_id'], r['result']) for r in returns],
                         [(68, 49, 0, 0), (69, 50, 0, 0)])
        cities = [contract.stock.city(state) for state in self.states[-3:]]
        self.assertEqual([(c['population'], c['resources']['minerals'], c['project']['id']) for c in cities],
                         [(2, 49, 0), (1, 49, 0), (1, 50, 0)])
        self.assertEqual(self.trace['spartan_colony_pods'], 0)
        self.assertEqual(contract.normalize(self.points, self.fixture, events, self.trace['fixture_receipt']), self.trace)

    def test_native_yield_then_growth_preserve_the_intermediate_population_and_nutrients(self):
        rows = [row for row in self.trace['events'] if row['turn'] == 68]
        self.assertEqual([row['kind'] for row in rows],
                         ['yield-entry', 'yield-return', 'production-entry', 'production-return',
                          'growth-entry', 'growth-return'])
        before, after, production, returned, growth, shrunk = [row['resources'] for row in rows]
        self.assertEqual((before['population'], after['population'], before['specialists'], after['specialists']),
                         (2, 2, 1, 2))
        self.assertEqual({row['resources']['mask'] for row in rows}, {1})
        self.assertEqual((production['nutrient_intake'], production['nutrient_consumption'],
                          production['nutrient_surplus'], production['nutrients_stored']), (2, 4, -2, -1))
        self.assertEqual((returned['population'], growth['population'], shrunk['population']), (2, 2, 1))
        self.assertEqual((growth['nutrients_stored'], shrunk['nutrients_stored'], shrunk['specialists']), (-1, -2, 2))
        settled = self.states[-2]['spartan_resources']
        self.assertEqual((settled['population'], settled['nutrients_stored'], settled['specialists']), (1, 0, 1))

    def test_native_comparison_records_advanced_stock_above_requirement(self):
        events = self.trace['events']
        comparison, = [row for row in events if row['kind'] == 'production-mineral-compare']
        self.assertEqual((comparison['turn'], comparison['base_slot'], comparison['minerals'],
                          comparison['required_minerals'], comparison['project_id']), (69, 4, 50, 33, 0))
        index = events.index(comparison)
        self.assertEqual([(row['kind'], row['minerals']) for row in events[index - 1:index + 2]],
                         [('production-entry', 49), ('production-mineral-compare', 50), ('production-return', 50)])
        altered = deepcopy(events)
        altered[index]['required_minerals'] = 34
        with self.assertRaisesRegex(ProtocolError, 'native return or mineral comparison'):
            contract.check_events(altered)

    def test_all_original_factions_actors_and_world_tiles_keep_native_coordinates(self):
        for state, count in zip(self.states, (15, 15, 15, 15, 15, 16), strict=True):
            with self.subTest(turn=state['turn']):
                self.assertEqual({row['id'] for row in state['players']}, contract.stock.ROSTER)
                self.assertEqual(set(state['research']), contract.stock.ROSTER)
                self.assertEqual(len(state['capital_guard_native']['relations']), 56)
                self.assertEqual(len(state['unit_designs']['city_queues']), 7)
                self.assertEqual(len(state['units']), count)
                self.assertEqual(state['native_entity_locations']['units']['unit-slot:6'],
                                 {'tile': [32, 20], 'visibility_mask': 32})
                rows = contract.stock.recover_terrain(self.states[0]['terrain']['tiles'], state['terrain'])
                self.assertEqual(len(rows), 1600)
                self.assertEqual(contract.stock.census_digest(rows), state['terrain']['census_sha256'])

    def test_rejects_an_extra_declared_change_or_unobserved_allocation(self):
        receipt = dict(self.trace['fixture_receipt'], native_byte_offset=7)
        with self.assertRaisesRegex(ProtocolError, 'complete byte-scope receipt'):
            contract.normalize(self.points, self.fixture, self.trace['events'], receipt)
        points = deepcopy(self.points)
        points[3]['state']['capital_guard_native']['relations']['1:0'] = 123
        with self.assertRaisesRegex(ProtocolError, 'more than population'):
            contract.check_world(points)
        events = deepcopy(self.trace['events'])
        events.insert(3, dict(events[2], kind='allocation-entry'))
        with self.assertRaisesRegex(ProtocolError, 'call and return order'):
            contract.check_events(events)


if __name__ == '__main__':
    unittest.main()
