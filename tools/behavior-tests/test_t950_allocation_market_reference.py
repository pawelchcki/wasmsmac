"""Check the original TRACE950 allocation and matched unchanged-input replay without assets."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import t950_allocation_market_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-t950-allocation-market.json')


class Trace950AllocationMarketTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        cls.cases = suite['cases']
        cls.observations = read_json(OBSERVATION)
        outputs = validate_observations(cls.observations, suite)
        cls.outputs = {case['input']['variant']: outputs[case['id']] for case in cls.cases}
        cls.points = {variant: {point['id']: point for point in output['trace']}
                      for variant, output in cls.outputs.items()}

    def test_exact_pinned_original_reload_and_repeat(self):
        reference = self.observations['reference']
        self.assertEqual(self.observations['repeat'], 2)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        for case in self.cases:
            fixture = case['input']
            with self.subTest(case=case['id']):
                self.assertEqual(reference['replay_source'], fixture['save'])
                for field in ('source_seal', 'uninterrupted', 'grid_reference_sha256'):
                    self.assertEqual(reference[field], fixture[field])
                contract.validate(self.outputs[fixture['variant']], fixture)

    def test_labs_input_is_a_genuine_single_redistribution(self):
        points = self.points['apply']
        old = {'economy': 50, 'psych': 0, 'labs': 50}
        new = {'economy': 40, 'psych': 0, 'labs': 60}
        self.assertEqual(points['social-opened']['allocations']['1'], old)
        self.assertEqual(points['labs-focused']['allocations']['1'], new)
        self.assertEqual(points['allocation-applied']['allocations']['1'], new)
        self.assertEqual(points['MY3053']['allocations']['1'], new)
        self.assertEqual(self.points['no-change']['MY3053']['allocations']['1'], old)
        self.assertEqual(points['social-opened']['pointer_input']['click_viewport_point'], [748, 719])
        self.assertEqual(points['labs-focused']['pointer_input']['click_viewport_point'], [346, 525])

    def test_both_fresh_routes_match_rival_politics_market_and_launches(self):
        apply, control = (self.points[name] for name in ('apply', 'no-change'))
        for phase in contract.BASELINE:
            with self.subTest(phase=phase):
                before, after = control[phase], apply[phase]
                self.assertEqual(before['research'][1:], after['research'][1:])
                self.assertEqual(before['market_slots'], after['market_slots'])
                self.assertEqual(before['policies']['2'], after['policies']['2'])
                self.assertEqual(before['registry_locations'], after['registry_locations'])
                self.assertEqual(before['world_sha256_without_gaian_labs_and_treasury'],
                                 after['world_sha256_without_gaian_labs_and_treasury'])
                if phase.startswith('notice-'):
                    self.assertEqual((before['ai_project'], before['notice_city'], before['pointer_input']),
                                     (after['ai_project'], after['notice_city'], after['pointer_input']))
        self.assertTrue(all(row['native_world_identical']
                            for row in self.outputs['no-change']['frozen_grid'].values()))
        self.assertEqual([apply[key]['policies']['2']['models'] for key in ('MY3051', 'MY3052', 'MY3053')],
                         [[1, 2, 2, 3], [1, 2, 1, 3], [1, 2, 2, 3]])

    def test_gaian_credit_and_uninterrupted_market_are_separate_observations(self):
        phases = ('MY3051', 'MY3052', 'MY3053')
        apply, control = (self.points[name] for name in ('apply', 'no-change'))
        self.assertEqual([(apply[p]['research'][0]['accumulated'], control[p]['research'][0]['accumulated'])
                          for p in phases], [(13, 13), (22, 21), (31, 29)])
        self.assertEqual([(apply[p]['faction_credits']['player:1'], control[p]['faction_credits']['player:1'])
                          for p in phases], [(119, 119), (112, 114), (105, 109)])
        witness = self.outputs['apply']['uninterrupted']
        self.assertEqual(witness['market_slots']['player:2'], {'deadline_turn': 972, 'stake': 1374})
        self.assertEqual((witness['market_turn'], witness['market_treasuries']['player:2']), (952, 16))
        self.assertEqual(apply['notice-953-1']['market_slots']['player:2'], {'deadline_turn': 726, 'stake': 1000})
        self.assertEqual(apply['notice-953-1']['faction_credits']['player:2'], 937)

    def test_location_index_includes_measured_arrow_and_native_sparta_site(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'labs-focused' and row.get('bounds') == [738, 709, 758, 729]
                            and row.get('viewport_size') == [1024, 768]
                            and row.get('element_state', {}).get('selected') for row in index))
        self.assertTrue(any(row['checkpoint'] == 'MY3053' and row.get('point') == [32, 20]
                            and row['space'] == 'original-map-tile' for row in index))
        clicks = [row for row in index if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        self.assertEqual(len(clicks), 25)
        self.assertEqual({(row['case'], row['checkpoint']): row['point'] for row in clicks}, {
            (case['id'], stage['id']): stage['pointer_input']['click_viewport_point']
            for case in self.cases
            for stage in self.outputs[case['input']['variant']]['trace'] if 'pointer_input' in stage
        })
        self.assertEqual({row['space'] for row in clicks}, {'viewport-pixels-top-left'})

    def test_mutated_settlement_is_rejected(self):
        fixture = self.cases[0]['input']
        modified = deepcopy(self.outputs['apply'])
        next(point for point in modified['trace'] if point['id'] == 'MY3053')['native_turn'] = 955
        with self.assertRaises(ProtocolError):
            contract.validate(modified, fixture)


if __name__ == '__main__':
    unittest.main()
