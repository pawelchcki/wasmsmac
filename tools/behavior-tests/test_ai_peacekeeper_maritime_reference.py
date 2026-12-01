"""Check the original Maritime registry assignment and city slot continuity."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'ai-peacekeeper-maritime'
EXE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
TILE = [4, 76]
CITY = 'Morgan Antimatter'


class PeacekeeperMaritimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = read_json(ROOT / f'cases/{SLUG}.json')
        cls.archive = read_json(ROOT / f'observations/smacx-gog-2.0-{SLUG}.json')
        case, = cases['cases']
        cls.fixture = case['input']
        cls.output = validate_observations(cls.archive, cases)[case['id']]

    def test_exact_load_and_settled_original_site(self):
        self.assertEqual(self.archive['repeat'], 2)
        metadata = self.archive['reference']
        self.assertEqual(metadata['executable_sha256'], EXE)
        self.assertEqual(metadata['source_save_sha256'], self.fixture['save']['sha256'])
        restored = self.output['load']
        self.assertEqual((restored['initial_native_turn'], restored['summary_native_turn'], restored['original_file']),
                         (1, 581, 'TRACE580.SAV'))
        trace = self.output['trace']
        self.assertEqual([point['year'] for point in trace], self.fixture['years'])
        self.assertEqual([point['native_turn'] for point in trace], list(range(581, 586)))
        self.assertTrue(all(trace[0]['comparison_to_primary_campaign']['native_exact'].values()))
        self.assertEqual([(point['city']['base_slot'], point['city']['project'], point['city']['minerals'],
                           point['maritime_assigned_slot']) for point in trace],
                         [(8, -80, 338, -1), (7, -80, 348, -1), (7, -80, 358, -1), (7, -80, 358, -1), (7, -11, 6, 7)])
        for point in trace:
            self.assertEqual((point['city_name'], point['city']['owner'], point['city']['tile'], point['city']['waiting']),
                             (CITY, 7, TILE, []))
            self.assertEqual(point['city'], point['primary_city'])
        self.assertEqual([point['city_project_name'] for point in trace], ['the-maritime-control-center'] * 4 + ['hologram-theatre'])

    def test_asteroid_compaction_is_valid_for_each_remaining_city(self):
        pre = self.output['trace'][0]
        asteroid = self.output['notices'][0]
        lost = self.output['outcome']['removed_cities']
        self.assertEqual((asteroid['id'], asteroid['native_turn'], asteroid['pending_year']), ('asteroid-strike', 582, 2682))
        self.assertEqual((len(pre['named_cities']), len(asteroid['named_cities'])), (43, 39))
        self.assertEqual(lost, [
            {'slot': 2, 'owner': 2, 'name': 'University Base', 'tile': [12, 8]},
            {'slot': 30, 'owner': 2, 'name': 'Fellowship City', 'tile': [15, 5]},
            {'slot': 33, 'owner': 2, 'name': 'Great Collective', 'tile': [8, 8]},
            {'slot': 35, 'owner': 2, 'name': 'Communal Nexus', 'tile': [13, 13]},
        ])
        removed_slots = {row['slot'] for row in lost}
        retained = [{key: value for key, value in row.items() if key != 'slot'}
                    for row in pre['named_cities'] if row['slot'] not in removed_slots]
        self.assertEqual(asteroid['named_cities'], [dict(row, slot=index) for index, row in enumerate(retained)])
        self.assertEqual(asteroid['city'], self.output['primary']['asteroid_city'])
        remap = [{'index': i, 'before': a, 'after': b}
                 for i, (a, b) in enumerate(zip(pre['project_registry'], asteroid['project_registry'], strict=True)) if a != b]
        self.assertEqual(remap, self.output['outcome']['asteroid_registry_remap'])
        self.assertEqual(remap, [{'index': i, 'before': a, 'after': b}
                                 for i, a, b in ((0, 2, -2), (2, 6, 5), (3, 6, 5), (6, 2, -2), (7, 6, 5))])

    def test_registry_is_installed_before_the_completion_ok(self):
        trace = self.output['trace']
        _, completion = self.output['notices']
        self.assertEqual((completion['id'], completion['native_turn'], completion['pending_year']),
                         ('maritime-completion', 584, 2685))
        self.assertEqual(completion['city'], {'base_slot': 7, 'owner': 7, 'tile': TILE, 'project': -80, 'waiting': [], 'minerals': 6})
        self.assertEqual(completion['maritime_assigned_slot'], 7)
        self.assertEqual((completion['world']['diplomacy']['modal'], trace[-1]['world']['diplomacy']['modal']), (1, 0))
        registry_before = list(trace[-2]['project_registry'])
        self.assertEqual(registry_before[10], -1)
        registry_before[10] = 7
        self.assertEqual(completion['project_registry'], registry_before)
        self.assertEqual(trace[-1]['project_registry'], registry_before)
        self.assertEqual(self.output['outcome']['completion_registry_change'], [{'index': 10, 'before': -1, 'after': 7}])
        for key, point in (('load', trace[0]), ('completion', completion), ('settled', trace[-1])):
            expected = self.output['primary'][key]
            self.assertEqual(point['project_registry'], expected['raw_location_slots'])
            self.assertEqual(point['city'], expected['project_city_queue'])
            self.assertEqual(point['native_turn'], expected['native_turn'])

    def test_all_faction_positions_and_measured_acknowledgment_locations(self):
        for point in self.output['trace'] + self.output['notices']:
            world = point['world']
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertEqual(set(world['diplomacy']['relationships']), {f'player:{owner}' for owner in range(1, 8)})
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']])
                                  for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile'])
                                  for row in world['entity_locations'][group]])
        asteroid, completed = self.output['notices']
        controls = [{row['id']: row for row in notice['locations']['elements']} for notice in (asteroid, completed)]
        self.assertIn('MAJOR ASTEROID STRIKE NEAR UNIVERSITY BASE', controls[0]['message-1']['label'])
        self.assertIn('MORGAN ANTIMATTER (PEACEKEEPER) BUILDS THE MARITIME CONTROL', controls[1]['message-1']['label'])
        self.assertEqual([item['ok']['bounds'] for item in controls], [[182, 422, 840, 442], [182, 488, 840, 508]])
        observed = []
        for kind, path, _, _, space, location in walk_geometry(self.output, ('rectangle', 'point')):
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
            if kind == 'point' and ('outcome' in path or 'input_viewport_point' in path):
                observed.append((space, location))
        self.assertIn((VIEWPORT_SPACE, [511, 432]), observed)
        self.assertIn((VIEWPORT_SPACE, [511, 498]), observed)
        self.assertIn((MAP_TILE, TILE), observed)
        self.assertIn((MAP_TILE, [12, 8]), observed)


if __name__ == '__main__':
    unittest.main()
