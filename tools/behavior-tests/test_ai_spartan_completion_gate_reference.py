"""Asset-free checks for the original AI Colony Pod production exits."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_spartan_completion_gate_contract as contract


def recorded(route):
    cases = read_json(contract.CASE_FILES[route])
    case, = cases['cases']
    record = read_json(contract.SOURCE.parent / f'observations/smacx-gog-2.0-ai-spartan-completion-gate-{route}.json')
    points = validate_observations(record, cases)[case['id']]['checkpoints']
    return record, points, case['input']['fixture']


class SpartanCompletionGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stock, cls.stock_points, cls.stock_fixture = recorded(contract.STOCK)
        cls.population, cls.population_points, cls.population_fixture = recorded(contract.POPULATION)
        cls.stock_trace = cls.stock_points[-1]['state']['spartan_completion_gate']
        cls.population_trace = cls.population_points[-1]['state']['spartan_completion_gate']

    def test_two_independent_exact_repeats_for_both_routes_and_frozen_sources(self):
        for record in (self.stock, self.population):
            self.assertEqual(record['repeat'], 2)
            reference = record['reference']
            self.assertEqual(reference['profile'], contract.PROFILE)
            self.assertEqual(reference['prior_stock_sha256'],
                             hashlib.sha256(contract.prior.PREFIX_RECORD.read_bytes()).hexdigest())
            self.assertEqual(reference['prior_population_sha256'],
                             hashlib.sha256(contract.POPULATION_RECORD.read_bytes()).hexdigest())
        self.assertEqual(self.stock['reference'], self.population['reference'])
        common_stock = dict(self.stock_fixture)
        del common_stock['route']
        common_population = dict(self.population_fixture)
        del common_population['route']
        self.assertEqual(common_population, dict(common_stock, population_input=contract.prior.INPUT))
        self.assertEqual(self.stock_points[0]['state'], self.population_points[0]['state'])

    def test_stock_exits_after_enough_minerals_on_both_rounds(self):
        self.assertEqual(len(self.stock_trace['events']), 34)
        self.assertEqual(self.stock_trace['production_paths'], [
            {'turn': 68, 'exit': 'size-one-ai', 'minerals_entry': 49, 'minerals_return': 50,
             'mineral_comparison': {'stored': 50, 'required': 33}},
            {'turn': 69, 'exit': 'size-one-ai', 'minerals_entry': 50, 'minerals_return': 51,
             'mineral_comparison': {'stored': 51, 'required': 33}},
        ])
        self.assertEqual(self.stock_trace['spartan_colony_pods'], 0)
        self.assertEqual(contract.normalize(self.stock_points, self.stock_fixture, self.stock_trace['events']),
                         self.stock_trace)

    def test_sufficient_stock_is_followed_by_actual_size_one_ai_operands_and_return(self):
        events = self.stock_trace['events'][:17]
        by_kind = {event['kind']: event for event in events}
        self.assertEqual([evt['kind'] for evt in events], list(contract.OPENING + contract.SUFFICIENT + contract.CLOSING))
        self.assertTrue(by_kind['gate-mineral-branch']['enough_minerals'])
        self.assertEqual((by_kind['gate-design-byte-test']['design_name'], by_kind['gate-design-byte-test']['design_byte']),
                         ('Colony Pod', 8))
        self.assertEqual(by_kind['gate-population-test']['resources']['population'], 1)
        self.assertEqual(by_kind['gate-faction-word-test']['faction_word'], 3)
        self.assertTrue(by_kind['gate-faction-word-test']['greater_than_one'])
        self.assertFalse(by_kind['gate-human-owner-test']['human'])
        self.assertEqual(by_kind['gate-human-owner-test']['human_mask'], 2)
        self.assertEqual(by_kind['gate-difficulty-test']['difficulty_code'], 0)
        self.assertEqual(by_kind['gate-early-exit']['route'], 'size-one-ai')
        self.assertEqual(by_kind['gate-shared-epilogue']['route'], 'size-one-ai')
        self.assertEqual(by_kind['production-return']['result'], 0)

    def test_population_fixture_exits_before_mineral_test_then_follows_stock_exit(self):
        events = self.population_trace['events']
        self.assertEqual(len(events), 26)
        turn = [row for row in events if row['turn'] == 68]
        self.assertEqual([evt['kind'] for evt in turn], list(contract.OPENING + contract.CLOSING))
        self.assertEqual((turn[3]['below_zero'], turn[3]['resources']['nutrients_stored'],
                          turn[3]['resources']['population']), (True, -1, 2))
        self.assertEqual((turn[4]['route'], turn[5]['route'], turn[6]['minerals'], turn[6]['result']),
                         ('negative-nutrients', 'negative-nutrients', 49, 0))
        self.assertEqual((turn[7]['resources']['population'], turn[8]['resources']['population']), (2, 1))
        self.assertEqual(self.population_trace['production_paths'][1], {
            'turn': 69, 'exit': 'size-one-ai', 'minerals_entry': 49, 'minerals_return': 50,
            'mineral_comparison': {'stored': 50, 'required': 33},
        })
        self.assertEqual(contract.normalize(self.population_points, self.population_fixture, events,
                                            self.population_trace['fixture_receipt']), self.population_trace)

    def test_population_branch_preserves_known_world_and_native_edges(self):
        records = validate_observations(read_json(contract.POPULATION_RECORD), read_json(contract.prior.CASES))
        old_points = deepcopy(records[contract.POPULATION_CASE]['checkpoints'])
        old_trace = old_points[-1]['state'].pop('spartan_colony_population_trace')
        new_points = deepcopy(self.population_points)
        del new_points[-1]['state']['spartan_completion_gate']
        self.assertEqual(new_points, old_points)
        self.assertEqual([event for event in self.population_trace['events'] if not event['kind'].startswith('gate-')],
                         old_trace['events'])
        self.assertEqual(self.population_trace['fixture_receipt'], old_trace['fixture_receipt'])

    def test_two_shared_settlements_differ_only_by_sparta_colony_pod_mineral_stock(self):
        stock = {point['id']: point['state'] for point in self.stock_points}
        population = {point['id']: point['state'] for point in self.population_points}
        for phase in ('resolved-2169', 'resolved-2170'):
            with self.subTest(phase=phase):
                expected = deepcopy(stock[phase])
                observed = deepcopy(population[phase])
                for state in (expected, observed):
                    state.pop('spartan_completion_gate', None)
                expected['bases'][4]['resources']['minerals'] -= 1
                expected['spartan_resources']['minerals_stored'] -= 1
                expected['unit_designs']['city_queues'][4]['minerals'] -= 1
                self.assertEqual(observed, expected)

    def test_native_world_and_painted_layout_retain_their_original_spaces(self):
        for points in (self.stock_points, self.population_points):
            baseline = points[0]['state']['terrain']['tiles']
            for point in points:
                state = point['state']
                self.assertEqual(len(contract.prior.stock.recover_terrain(baseline, state['terrain'])), 1600)
                self.assertEqual(len(state['players']), 7)
                self.assertEqual(len(state['capital_guard_native']['relations']), 56)
                self.assertEqual(state['native_entity_locations']['units']['unit-slot:6'],
                                 {'tile': [32, 20], 'visibility_mask': 32})
                if point['id'] != 'editor-warning':
                    self.assertEqual(state['capital_guard_presentation']['space'], 'viewport-pixels-top-left')
                else:
                    self.assertEqual(len(state['editor_warning_presentation']['elements']), 10)

    def test_rejects_false_gate_operands_or_an_unobserved_mineral_debit(self):
        events = deepcopy(self.stock_trace['events'])
        item = next(row for row in events if row['kind'] == 'gate-faction-word-test')
        item['faction_word'] = 1
        with self.assertRaisesRegex(ProtocolError, 'measured native operand sequence'):
            contract.check_events(contract.STOCK, events)
        events = deepcopy(self.stock_trace['events'])
        events.insert(12, dict(events[11], kind='gate-debit-reached'))
        with self.assertRaisesRegex(ProtocolError, 'execution order'):
            contract.check_events(contract.STOCK, events)


if __name__ == '__main__':
    unittest.main()
