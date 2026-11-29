"""Asset-free checks for the original energy convoy after its bonus is removed."""

from copy import deepcopy
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_crawler_resource_loss_contract as contract


OBSERVATIONS = contract.SOURCE.parent / 'observations'
REFERENCE = OBSERVATIONS / 'smacx-gog-2.0-ai-crawler-resource-loss.json'
ENERGY = OBSERVATIONS / 'smacx-gog-2.0-ai-crawler-energy.json'


class OriginalCrawlerResourceLossTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        cls.record = read_json(REFERENCE)
        outputs = validate_observations(cls.record, suite)
        cls.routes = {}
        for case in suite['cases']:
            fixture = case['input']['fixture']
            points = outputs[case['id']]['checkpoints']
            cls.routes[fixture['bonus_removed']] = (fixture, points, points[-1]['state']['crawler_resource_loss_trace'])
        baseline = validate_observations(read_json(ENERGY), read_json(contract.energy.CASES))
        cls.energy = baseline['hive-original-crawler-energy-convoy']['checkpoints']

    def test_repeats_keep_exact_sources_and_all_seven_factions(self):
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.record['reference']['profile'], contract.PROFILE)
        self.assertEqual(self.record['reference']['map_sha256'],
                         '8019d86073c0bc370b110dc19524c8a567a47d628ab4f734c08d5d70e60f1c29')
        self.assertEqual(self.record['reference']['hive_source_sha256'],
                         'c0e8ce5aeb07db2c44c7c73863333cc0d286590cdc0686257c467e8a963ddd6c')
        for removed, (fixture, points, result) in self.routes.items():
            with self.subTest(removed=removed):
                self.assertEqual(contract.normalize(points, fixture, result['events'], result['solar']), result)
                for point in points:
                    state = point['state']
                    self.assertEqual({p['id'] for p in state['players']}, contract.prior.ROSTER)
                    self.assertEqual((len(state['bases']), len(state['units']), state['terrain']['tile_count']), (7, 8, 1600))

    def test_common_original_prefix_and_one_declared_tile_change(self):
        expected = deepcopy(self.energy)
        expected[-1]['state'].pop('crawler_energy_trace')
        for removed, (_, points, _) in self.routes.items():
            with self.subTest(removed=removed):
                self.assertEqual(points[:len(expected)], expected)
                before, after = (points[index]['state'] for index in (6, 7))
                staged = deepcopy(before)
                if removed:
                    staged['terrain']['route_tiles'][-1][9] = 0x00108042
                self.assertEqual(staged, after)

    def test_both_rounds_keep_the_same_target_order_and_selector(self):
        removed, retained = (self.routes[choice][-1] for choice in (True, False))
        self.assertEqual(removed['events'], retained['events'])
        self.assertEqual(len(removed['events']), 74)
        actions = removed['continued_actions']
        self.assertEqual(actions, [
            {'turn': 5, 'entry_index': 57, 'return_index': 58, 'tile': [5, 3],
             'return_spent': 3, 'order': 3, 'selector': 2},
            {'turn': 6, 'entry_index': 66, 'return_index': 67, 'tile': [5, 3],
             'return_spent': 3, 'order': 3, 'selector': 2},
        ])
        self.assertFalse(any(row['kind'] in ('crawler-position-write', 'crawler-order-write')
                             for row in removed['events'][56:]))

    def test_two_upkeeps_separate_unchanged_convoy_from_reduced_intake(self):
        removed, retained = (self.routes[choice][-1]['hive_energy'] for choice in (True, False))
        self.assertEqual(removed['year-5'], retained['year-5'])
        fields = ('energy_intake', 'energy_intake_2', 'energy_surplus', 'economy_total',
                  'labs_total', 'treasury', 'research_accumulated')
        self.assertEqual([tuple(removed[year][k] for k in fields) for year in ('year-6', 'year-7')],
                         [(1, 2, 2, 1, 1, 14, 4), (1, 2, 2, 1, 1, 15, 5)])
        self.assertEqual([tuple(retained[year][k] for k in fields) for year in ('year-6', 'year-7')],
                         [(1, 4, 4, 2, 2, 15, 5), (1, 4, 4, 2, 2, 17, 7)])
        keep, lose = (deepcopy(self.routes[choice][1][-1]['state']) for choice in (False, True))
        for state in (keep, lose):
            state.pop('crawler_resource_loss_trace')
        keep['terrain']['route_tiles'][-1][9] = 0x00108042
        keep['hive_resources'].update(energy_intake_2=2, energy_surplus=2, economy_total=1, labs_total=1)
        keep['diplomacy']['relationships']['player:2']['energy'] = 15
        keep['research']['player:2']['accumulated'] = 5
        self.assertEqual(keep, lose)

    def test_solar_remains_and_original_hud_positions_are_measured(self):
        for branch, (_, points, _) in self.routes.items():
            with self.subTest(removed=branch):
                state = points[-1]['state']
                tile = state['terrain']['route_tiles'][-1]
                self.assertEqual((tile[1:3], tile[9] & 0x8040), ([5, 3], 0x8040))
                self.assertEqual(tile[9] & 0x10400, 0 if branch else 0x10400)
                view = state['presentation']
                self.assertEqual(view['native']['camera'][:3], [0, 19, 67])
                self.assertEqual(view['paint']['elements']['mission-year']['label'], 'MISSION YEAR 2107')
                self.assertEqual(view['paint']['elements']['gaia-city']['bounds'], [488, 331, 569, 342])

    def test_rejects_changed_actor_during_fixture_or_invented_retarget(self):
        fixture, points, result = self.routes[True]
        changed = deepcopy(points)
        changed[7]['state']['units'][2]['order_code'] = 0
        with self.assertRaisesRegex(ProtocolError, 'changed unrelated actor'):
            contract.normalize(changed, fixture, result['events'], result['solar'])
        events = deepcopy(result['events'])
        events[58]['actor']['order_words'] = [3, 3]
        with self.assertRaisesRegex(ProtocolError, 'changed the observed continued Crawler action'):
            contract.normalize(points, fixture, events, result['solar'])

    def test_rejects_missing_original_round_or_wrong_upkeep(self):
        fixture, points, result = self.routes[True]
        with self.assertRaisesRegex(ProtocolError, 'omitted a continued original round'):
            contract.normalize(points, fixture, result['events'][:-1], result['solar'])
        changed = deepcopy(points)
        changed[-1]['state']['hive_resources']['energy_intake_2'] = 4
        with self.assertRaisesRegex(ProtocolError, 'measured intake, treasury or research'):
            contract.normalize(changed, fixture, result['events'], result['solar'])


if __name__ == '__main__':
    unittest.main()
