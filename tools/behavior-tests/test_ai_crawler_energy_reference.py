"""Asset-free checks for original energy Crawler assignment and upkeep."""

from copy import deepcopy
import unittest

from compare import read_json, validate_observations
from protocol import ProtocolError
from state_trace import ai_crawler_energy_contract as contract


OBSERVATIONS = contract.SOURCE.parent / 'observations'
REFERENCE = OBSERVATIONS / 'smacx-gog-2.0-ai-crawler-energy.json'
NUTRIENTS = OBSERVATIONS / 'smacx-gog-2.0-ai-supply-crawler.json'
MINERALS = OBSERVATIONS / 'smacx-gog-2.0-ai-crawler-minerals.json'


class OriginalCrawlerEnergyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.record = read_json(REFERENCE)
        cls.fixture = case['input']['fixture']
        cls.points = validate_observations(cls.record, suite)[case['id']]['checkpoints']
        cls.result = cls.points[-1]['state']['crawler_energy_trace']
        cls.events = cls.result['events']
        nutrient = validate_observations(read_json(NUTRIENTS), read_json(contract.prior.CASES))
        cls.nutrient = nutrient['hive-original-supply-crawler-home']['checkpoints']
        mineral = validate_observations(read_json(MINERALS), read_json(contract.minerals.CASES))
        cls.mineral = mineral['hive-original-crawler-mineral-convoy']['checkpoints']

    def test_original_provenance_and_full_faction_census(self):
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.record['reference']['profile'], contract.PROFILE)
        self.assertEqual(self.record['reference']['map_sha256'],
                         '8019d86073c0bc370b110dc19524c8a567a47d628ab4f734c08d5d70e60f1c29')
        self.assertEqual(self.record['reference']['hive_source_sha256'],
                         'c0e8ce5aeb07db2c44c7c73863333cc0d286590cdc0686257c467e8a963ddd6c')
        self.assertEqual(contract.normalize(self.points, self.fixture, self.events, self.result['solar']), self.result)
        for point in self.points:
            state = point['state']
            self.assertEqual({player['id'] for player in state['players']}, contract.prior.ROSTER)
            self.assertEqual((len(state['bases']), len(state['units']), state['terrain']['tile_count']), (7, 8, 1600))

    def test_frozen_route_through_arrival_and_exact_solar_fixture(self):
        self.assertEqual(self.mineral[:4], self.points[:4])
        for nutrient, proposed in zip(self.nutrient[:4], self.points[:4], strict=True):
            current = deepcopy(proposed)
            current['state'].pop('convoy_resource')
            self.assertEqual(nutrient, current)
        arrived, prepared = (self.points[i]['state'] for i in (3, 4))
        expected = deepcopy(arrived)
        target = expected['terrain']['route_tiles'][-1]
        self.assertEqual((target[1:3], target[9]), ([5, 3], 0x20108402))
        target[9] = 0x00118442
        self.assertEqual(expected, prepared)
        self.assertEqual(self.result['solar'], {'id': 3, 'name': 'Solar Collector', 'item_bit': 64})

    def test_energy_resource_distinguishes_the_same_convoy_order(self):
        self.assertEqual(len(self.events), 56)
        written = self.events[self.result['order_write_index']]
        returned = self.events[self.result['first_energy_selector_sample']]
        self.assertEqual((written['kind'], written['actor']['order'], written['actor']['convoy_selector']),
                         ('crawler-order-write', 3, 0))
        self.assertEqual((returned['kind'], returned['actor']['order'], returned['actor']['convoy_selector']),
                         ('crawler-action-return', 3, 2))
        self.assertEqual(self.result['first_energy_selector_sample'], 40)
        self.assertEqual(self.mineral[-1]['state']['convoy_resource'], {'selector': 1})
        projected = deepcopy(self.events)
        for event in projected:
            if 'actor' in event:
                event['actor'].pop('convoy_selector')
        self.assertEqual(projected, self.nutrient[-1]['state']['supply_crawler_trace']['events'])

    def test_actual_energy_upkeep_and_paired_native_world(self):
        mined = deepcopy(self.mineral[-1]['state'])
        energy = deepcopy(self.points[-1]['state'])
        mined.pop('crawler_minerals_trace')
        energy.pop('crawler_energy_trace')
        for control in (self.nutrient[-1]['state'], mined):
            base = control['hive_resources']
            treasury = control['diplomacy']['relationships']['player:2']['energy']
            research = control['research']['player:2']['accumulated']
            self.assertEqual((base['energy_intake_2'], base['economy_total'], base['labs_total'], treasury, research),
                             (1, 0, 1, 11, 2))
        mined['research']['player:2']['accumulated'] = 3
        mined['diplomacy']['relationships']['player:2']['energy'] = 13
        mined['convoy_resource']['selector'] = 2
        mined['bases'][1]['resources']['minerals'] = 17
        mined['hive_resources'].update(energy_intake_2=4, energy_surplus=4, economy_total=2, labs_total=2,
                                        mineral_intake_2=3, mineral_surplus=3, minerals_stored=17)
        mined['terrain']['route_tiles'][-1][9] = 0x00118442
        self.assertEqual(mined, energy)
        observed = self.result['hive_energy']
        self.assertEqual([observed[year]['treasury'] for year in ('year-3', 'year-4', 'year-5')], [11, 11, 13])
        self.assertEqual([observed[year]['research_accumulated'] for year in ('year-4', 'year-5')], [1, 3])

    def test_solar_site_and_visible_map_glyph_bounds(self):
        last = self.points[-1]['state']
        tile = last['terrain']['route_tiles'][-1]
        self.assertEqual((tile[1:3], tile[3] >> 5, tile[9] & 0x20038440), ([5, 3], 3, 0x18440))
        view = last['presentation']
        self.assertEqual(view['native']['camera'][:3], [0, 19, 67])
        self.assertEqual(view['paint']['elements']['mission-year']['label'], 'MISSION YEAR 2105')
        self.assertEqual(view['paint']['elements']['gaia-city']['bounds'], [488, 331, 569, 342])
        self.assertEqual(view['paint']['elements']['turn-complete']['bounds'], [839, 579, 957, 589])

    def test_rejects_unrelated_resource_fixture_or_forged_selector(self):
        points = deepcopy(self.points)
        points[4]['state']['diplomacy']['relationships']['player:2']['energy'] = 13
        with self.assertRaisesRegex(ProtocolError, 'changed unrelated terrain'):
            contract.normalize(points, self.fixture, self.events, self.result['solar'])
        events = deepcopy(self.events)
        events[40]['actor']['convoy_selector'] = 1
        with self.assertRaisesRegex(ProtocolError, 'did not select verified energy'):
            contract.normalize(self.points, self.fixture, events, self.result['solar'])

    def test_rejects_unobserved_energy_or_research_upkeep(self):
        for field, amount in (('labs_total', 1), ('energy_intake_2', 2)):
            with self.subTest(field=field):
                points = deepcopy(self.points)
                points[-1]['state']['hive_resources'][field] = amount
                with self.assertRaisesRegex(ProtocolError, 'capital intake, research or treasury'):
                    contract.normalize(points, self.fixture, self.events, self.result['solar'])


if __name__ == '__main__':
    unittest.main()
