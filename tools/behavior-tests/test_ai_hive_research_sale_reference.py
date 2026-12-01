"""Asset-free checks for the original Hive's Doctrine: Loyalty sale."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_hive_research_sale_contract as trace
from state_trace.schema import validate_reference_output


REFERENCE = trace.DIRECTORY / 'observations/smacx-gog-2.0-ai-hive-research-sale.json'


class HiveResearchSaleReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite, cls.record = read_json(trace.CASES), read_json(REFERENCE)
        cls.cases = suite['cases']
        recorded = validate_observations(cls.record, suite)
        cls.rows = [dict(output=recorded[case['id']]) for case in cls.cases]
        cls.points = [validate_reference_output(row['output'], case['input']) for row, case in zip(cls.rows, cls.cases, strict=True)]
        cls.states = {decision: {point['id']: point['state'] for point in points}
                      for decision, points in zip(trace.DECISIONS, cls.points, strict=True)}
        cls.results = {decision: states['returned-to-map']['research_sale'] for decision, states in cls.states.items()}

    def test_exact_fresh_branches_match_the_frozen_original_treaty(self):
        frozen = read_json(trace.PREFIX_RECORD)
        reference = self.record['reference']
        self.assertEqual((self.record['repeat'], frozen['repeat'], reference['profile']), (2, 2, trace.PROFILE))
        self.assertEqual(reference['prefix_sha256'], hashlib.sha256(trace.PREFIX_RECORD.read_bytes()).hexdigest())
        for field in ('map_sha256', 'executable_sha256', 'ocr_model_sha256'):
            self.assertEqual(reference[field], frozen['reference'][field])
        before = next(point['state'] for point in frozen['observations'][0]['output']['checkpoints']
                      if point['id'] == 'treaty-further-business')
        for decision, case, points in zip(trace.DECISIONS, self.cases, self.points, strict=True):
            trace.check_input(case['input'])
            self.assertEqual(tuple(self.states[decision]), trace.phases(decision))
            observed = self.states[decision]['treaty-further-business']
            core = {key: value for key, value in observed.items() if key not in trace.EXTENSIONS}
            core['loan_presentation'] = observed['sale_view']
            self.assertEqual(core, before)
            self.assertEqual(trace.normalize(points, decision), self.results[decision])
        trace.check_pair(self.rows)

    def test_pay_transfers_exactly_100_and_adds_only_the_gaian_ownership_bit(self):
        outcomes = {'pay': ([100, 10], [0, 110], 6), 'refuse': ([100, 10], [100, 10], 4),
                    'stock-treasury': ([11, 10], [11, 10], 4)}
        for decision, (before, after, ownership) in outcomes.items():
            summary = self.results[decision]
            self.assertEqual(summary['technology'], {'id': 43, 'name': 'Doctrine: Loyalty'})
            self.assertEqual((summary['price'], summary['before'], summary['after']), (100, before, after))
            self.assertEqual((summary['ownership_before'], summary['ownership_after']), (4, ownership))
            self.assertEqual(sum(before), sum(after))
        accepted = self.states['pay']
        for phase in ('sale-offered', 'payment-selected'):
            self.assertEqual(accepted[phase]['research_ownership'], {'centauri-ecology': 2, 'doctrine-loyalty': 4})
        acquired = accepted['acquisition']
        self.assertEqual(trace.gift.credits(acquired['diplomacy']['relationships']), [0, 110])
        self.assertEqual(acquired['research_ownership'], {'centauri-ecology': 2, 'doctrine-loyalty': 6})
        self.assertEqual(acquired['research']['player:1']['owned_tech_ids'], [6, 43])
        self.assertEqual(acquired['research']['player:2']['owned_tech_ids'], [43])
        self.assertEqual(acquired['sale_view']['paint']['ok']['bounds'], [252, 649, 772, 669])

    def test_funded_quote_selection_and_stock_reply_have_measured_locations(self):
        paid = self.states['pay']
        for phase, selection in (('sale-offered', 0), ('payment-selected', 1)):
            ui = paid[phase]['sale_view']
            self.assertEqual((ui['space'], ui['size']), ('viewport-pixels-top-left', [1024, 768]))
            self.assertEqual(ui['native_geometry']['native_list'], {'count': 2, 'selected': selection})
            rows = ui['paint']['choices']
            self.assertEqual([(row['id'], row['bounds']) for row in rows],
                             [('refuse-sale', [211, 305, 808, 325]), ('pay-sale', [211, 327, 808, 347])])
            self.assertEqual([row['index'] for row in rows if row['highlighted']], [selection])
        notice = self.states['stock-treasury']['funds-refused']['sale_view']
        self.assertIsNone(notice['native_geometry']['native_list'])
        self.assertEqual(notice['paint']['choices'], [])
        self.assertEqual(notice['paint']['topics'][-1]['label'], 'LESS THAN 100 ENERGY CREDITS')
        self.assertEqual(notice['paint']['ok'], [211, 505, 811, 525])

    def test_all_directed_relations_preserve_treaty_and_acknowledgment_timing(self):
        for states in self.states.values():
            end = states['returned-to-map']
            self.assertEqual(trace.prefix.bilateral(end['diplomacy']['relationships']), [0x8900020E] * 2)
            self.assertEqual(end['diplomacy']['relationships']['player:2']['patience'][1], 1)
            self.assertEqual(end['sale_view']['paint']['commlink_button'], [908, 533, 1014, 547])
            self.assertEqual((end['diplomacy']['modal'], end['diplomacy']['session']), (0, 0))
        self.assertEqual(self.states['pay']['acquisition']['diplomacy']['relationships']['player:2']['patience'][1], 0)

    def test_every_faction_and_actor_has_original_tile_and_visibility(self):
        for states in self.states.values():
            initial = states['treaty-further-business']
            baseline = initial['terrain']['tiles']
            for state in states.values():
                self.assertEqual(state['native_camera'], {'zoom_factor': 0, 'target_tile': [19, 67]})
                self.assertEqual({row['id'] for row in state['players']}, trace.ROSTER)
                self.assertEqual(set(state['research']), trace.ROSTER)
                self.assertEqual(set(state['diplomacy']['relationships']), trace.ROSTER)
                tiles = trace.world.check_locations(state, baseline)
                self.assertEqual(len(tiles), 1600)
                self.assertEqual({row[4] for row in tiles}, {64})
                self.assertEqual(tiles, baseline)
                for domain in ('bases', 'units'):
                    self.assertEqual(len(state[domain]), 7)
                    self.assertEqual({row['owner'] for row in state[domain]}, trace.ROSTER)
                    self.assertEqual(state[domain], initial[domain])

    def test_guards_reject_unobserved_credit_tech_or_control_changes(self):
        for mutation in ('early-payment', 'extra-owner', 'invented-choice', 'other-faction'):
            with self.subTest(mutation=mutation):
                index = 2 if mutation == 'invented-choice' else 0
                points = deepcopy(self.points[index])
                states = {point['id']: point['state'] for point in points}
                if mutation == 'early-payment':
                    states['payment-selected']['diplomacy']['relationships']['player:1']['energy'] -= 100
                elif mutation == 'extra-owner':
                    states['acquisition']['research_ownership']['doctrine-loyalty'] |= 16
                elif mutation == 'invented-choice':
                    states['funds-refused']['sale_view']['native_geometry']['native_list'] = {'count': 2, 'selected': 0}
                else:
                    states['returned-to-map']['research']['player:7']['owned_tech_ids'].append(43)
                with self.assertRaises(ProtocolError):
                    trace.normalize(points, trace.DECISIONS[index])


if __name__ == '__main__':
    unittest.main()
