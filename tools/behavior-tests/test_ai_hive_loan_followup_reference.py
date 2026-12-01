"""Asset-free checks for the original matched Hive loan and first repayment."""

from copy import deepcopy
import hashlib
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_hive_loan_followup_contract as trace
from state_trace.schema import validate_reference_output


REFERENCE = trace.DIRECTORY / 'observations/smacx-gog-2.0-ai-hive-loan-followup.json'


class HiveLoanFollowUpReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite, cls.record = read_json(trace.CASES), read_json(REFERENCE)
        cls.cases = suite['cases']
        outputs = validate_observations(cls.record, suite)
        cls.rows = [dict(output=outputs[case['id']]) for case in cls.cases]
        cls.points = [validate_reference_output(row['output'], case['input']) for row, case in zip(cls.rows, cls.cases, strict=True)]
        cls.states = [{point['id']: point['state'] for point in points} for points in cls.points]
        cls.results = [states[trace.SETTLED]['loan_followup'] for states in cls.states]
        cls.frozen = read_json(trace.PREFIX_RECORD)
        cls.prior = {point['id']: point['state'] for point in cls.frozen['observations'][0]['output']['checkpoints']}

    def test_exact_record_reuses_the_original_offer_and_accepted_prefix(self):
        ref = self.record['reference']
        self.assertEqual((self.record['repeat'], self.frozen['repeat'], ref['profile']), (2, 2, trace.PROFILE))
        self.assertEqual(ref['prefix_sha256'], hashlib.sha256(trace.PREFIX_RECORD.read_bytes()).hexdigest())
        for field in ('map_sha256', 'executable_sha256', 'ocr_model_sha256'):
            self.assertEqual(ref[field], self.frozen['reference'][field])
        additions = {'terrain', 'native_entity_locations', 'native_camera'}
        for current, frozen in (('loan-offered', 'loan-offered'), ('decision-selected', 'accept-selected'),
                                ('further-business', 'loan-accepted'), ('returned-to-map', 'returned-to-map')):
            before = {key: value for key, value in self.prior[frozen].items() if key != 'energy_loan'}
            record = {key: value for key, value in self.states[0][current].items() if key not in additions}
            self.assertEqual(record, before)
        for case, points, outcome in zip(self.cases, self.points, self.results, strict=True):
            trace.check_input(case['input'])
            self.assertEqual(trace.normalize(points, case['input']['fixture']['requested_outcome']), outcome)
        trace.check_pair(self.rows)

    def test_only_acceptance_transfers_the_83_credit_principal(self):
        for row, amounts in zip(self.results, ([94, 167], [11, 250]), strict=True):
            self.assertEqual(row['offered_terms'], {'principal': 83, 'annual_payment': 2, 'years': 100})
            for phase in ('loan-offered', 'decision-selected'):
                self.assertEqual(row['treasuries'][phase], [11, 250])
            for phase in ('further-business', 'returned-to-map'):
                self.assertEqual(row['treasuries'][phase], amounts)
            self.assertEqual(row['hive_patience'][:4], [0, 0, 1, 1])
            self.assertEqual(row['bilateral_status'][3], [0x8900020E] * 2)

    def test_next_turn_receives_the_stated_two_credits_relative_to_the_control(self):
        accepted, refused = self.results
        self.assertEqual((accepted['treasuries'][trace.SETTLED], refused['treasuries'][trace.SETTLED]), ([93, 169], [12, 250]))
        self.assertEqual((accepted['turn_delta'], refused['turn_delta']), ([-1, 2], [1, 0]))
        effect = [real - control for real, control in zip(accepted['turn_delta'], refused['turn_delta'], strict=True)]
        self.assertEqual(effect, [-2, 2])
        for states in self.states:
            final = states[trace.SETTLED]['diplomacy']['relationships']
            self.assertEqual(set(final), trace.ROSTER)
            self.assertEqual([final[f'player:{owner}']['energy'] for owner in range(3, 8)], [11, 111, 11, 11, 11])
            self.assertEqual(trace.loan.prefix.bilateral(final), [0x8900000E] * 2)

    def test_original_choices_and_visible_map_elements_have_exact_positions(self):
        for index, states in enumerate(self.states):
            decision = states['decision-selected']['loan_presentation']
            selected = 1 - index
            self.assertEqual(decision['native_geometry']['native_list'], {'count': 2, 'selected': selected})
            choices = decision['paint']['choices']
            self.assertEqual([(row['id'], row['bounds']) for row in choices],
                             [('refuse-loan', [211, 305, 808, 325]), ('accept-loan', [211, 327, 808, 347])])
            self.assertEqual([row['index'] for row in choices if row['highlighted']], [selected])
            prompt = states['further-business']['loan_presentation']['paint']['choices']
            self.assertEqual([row['id'] for row in prompt], ['end-call', 'another-proposal', 'protest-territory'])
            self.assertEqual(states['returned-to-map']['loan_presentation']['paint']['commlink_button'], [908, 533, 1014, 547])
            glyphs = states[trace.SETTLED]['turn_paint']['elements']
            self.assertEqual({name: row['bounds'] for name, row in glyphs.items()},
                             {'mission-year': [789, 729, 889, 738], 'turn-complete': [839, 579, 957, 589]})

    def test_native_actors_keep_all_seven_factions_and_match_their_tiles(self):
        for states in self.states:
            baseline = states['loan-offered']['terrain']['tiles']
            for state in states.values():
                self.assertEqual({row['id'] for row in state['players']}, trace.ROSTER)
                self.assertEqual(set(state['research']), trace.ROSTER)
                self.assertEqual(state['native_camera'], {'zoom_factor': 0, 'target_tile': [19, 67]})
                tiles = trace.check_locations(state, baseline)
                self.assertEqual(len(tiles), 1600)
                self.assertTrue(all(tile[4] is None for tile in tiles))
                for domain in ('bases', 'units'):
                    self.assertEqual(len(state[domain]), 7)
                    self.assertEqual({row['owner'] for row in state[domain]}, trace.ROSTER)
                    self.assertEqual(set(state['native_entity_locations'][domain]), {row['id'] for row in state[domain]})
            moved = states[trace.SETTLED]['units']
            self.assertEqual([(row['x'], row['y']) for row in moved],
                             [(19, 67), (3, 3), (14, 8), (39, 53), (35, 19), (11, 13), (16, 60)])

    def test_pair_guard_rejects_an_extra_resource_or_research_difference(self):
        for mutation in ('early-principal', 'wrong-payment', 'unrelated-research', 'missing-location'):
            with self.subTest(mutation=mutation):
                data = deepcopy(self.rows)
                points = data[0]['output']['checkpoints']
                final = points[-1]['state']
                if mutation == 'early-principal':
                    points[1]['state']['diplomacy']['relationships']['player:1']['energy'] += 83
                elif mutation == 'wrong-payment':
                    final['diplomacy']['relationships']['player:2']['energy'] += 1
                elif mutation == 'unrelated-research':
                    final['research']['player:7']['accumulated'] += 1
                else:
                    final['native_entity_locations']['units'].pop(next(iter(final['native_entity_locations']['units'])))
                with self.assertRaises(ProtocolError):
                    trace.normalize(points, 'accept-loan')
                    trace.check_pair(data)


if __name__ == '__main__':
    unittest.main()
