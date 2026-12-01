"""Check the repeat-backed original Hive research and design lifecycle."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'ai-hive-researched-design'
EXE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
SAVE = '636468029ea7daf83df3b25d6318d0316e18a63189777f33d94c5992ee205b4f'


class HiveResearchedDesignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = read_json(ROOT / f'cases/{SLUG}.json')
        cls.archive = read_json(ROOT / f'observations/smacx-gog-2.0-{SLUG}.json')
        outputs = validate_observations(cls.archive, spec)
        case, = spec['cases']
        cls.fixture = case['input']
        cls.output = outputs[case['id']]
        cls.points = {row['phase']: row for row in cls.output['trace']}
        cls.settled = [cls.points[key] for key in ('reload-MY2121', 'settled-MY2122', 'settled-MY2123', 'settled-MY2124')]

    @staticmethod
    def elements(row):
        return {piece['id']: piece for piece in row['locations']['elements']}

    def test_exact_private_reload_and_original_controls(self):
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['executable_sha256'], EXE)
        self.assertEqual(self.archive['reference']['source_campaign_sha256'], self.fixture['source_campaign_sha256'])
        self.assertEqual(self.archive['reference']['private_save_sha256'], SAVE)
        self.assertEqual(self.output['source_save'], self.fixture['private_save'])
        self.assertEqual([row['year'] for row in self.settled], [2121, 2122, 2123, 2124])
        self.assertFalse(any(self.settled[0]['comparison_to_primary_campaign'].values()))
        self.assertEqual(self.settled[0]['last_dialog_peer'], 0)
        load = self.elements(self.points['load-selected'])
        self.assertEqual(load['entry-file']['bounds'], [359, 230, 664, 246])
        self.assertEqual(load['entry-file']['label'], 'TRACE020.SAV')
        self.assertTrue(load['entry-file']['selected'])
        self.assertEqual(load['filename-ink']['bounds'], [366, 482, 452, 491])
        self.assertEqual(load['ok']['bounds'], [364, 502, 510, 522])
        summary = self.points['load-summary']
        self.assertEqual(self.elements(summary)['load-year']['label'], 'MISSION YEAR 2121')
        self.assertEqual((self.points['load-selected']['native_turn'], summary['native_turn'], summary['modal']), (1, 21, 1))
        self.assertEqual(summary['hive'], self.settled[0]['hive'])
        self.assertEqual(self.elements(self.points['gaian-industrial-base-report'])['title']['label'], 'INDUSTRIAL BASE')
        goal = self.elements(self.points['gaian-next-research'])['goal-3']
        self.assertEqual((goal['label'], goal['bounds']), ('SOCIAL PSYCH', [34, 399, 346, 740]))
        self.assertEqual(self.settled[1]['all_factions'][0]['research_target'], 4)
        self.assertEqual([self.elements(self.points[phase])['monument-control']['label'] for phase in
                          ('gaian-prototype-monument', 'gaian-prototype-gallery')], ['BACK', 'CLOSE'])

    def test_hive_researched_armor_unlock_registry_and_native_project(self):
        original = self.output['rules']
        self.assertEqual(original['technology'], {'native_id': 1, 'name': 'Industrial Base', 'source_key': 'Indust'})
        self.assertEqual(original['armor'], {'native_id': 1, 'name': 'Synthmetal Armor', 'required_source_key': 'Indust',
                                             'required_technology_id': 1})
        records = [row['hive'] for row in self.settled]
        self.assertEqual([(row['owns_industrial_base'], row['research_target'], row['research_accumulated']) for row in records],
                         [(False, 1, 7), (True, 3, 0), (True, 3, 1), (True, 3, 2)])
        self.assertIsNone(records[0]['prototype'])
        self.assertEqual(records[1]['prototype'], {'slot': 128, 'name': 'Synthmetal Sentinels', 'chassis': 0, 'weapon': 0,
                                                  'armor': 1, 'reactor': 1, 'capacity': 0, 'cost': 2, 'abilities': 0,
                                                  'obsolete': 0, 'flags': 197, 'prototyped': True})
        self.assertEqual([row['prototype'] for row in records[2:]], [records[1]['prototype']] * 2)
        self.assertEqual([row['city']['project'] for row in records], [2, 128, 128, 0])
        self.assertEqual([row['city']['minerals'] for row in records], [20, 14, 17, 2])
        self.assertTrue(all(row['city']['waiting'] == [] for row in records))
        for row in self.settled:
            faction = row['all_factions'][1]
            self.assertEqual(faction['id'], 2)
            self.assertFalse(faction['is_human'])
            self.assertEqual(row['base_names']['1'], 'The Hive')
            self.assertEqual(row['hive']['city']['tile'], [1, 3])
        for phase in ('gaian-industrial-base-report', 'gaian-next-research'):
            self.assertEqual(self.points[phase]['hive'], records[1])

    def test_new_unit_matches_the_original_recipe_and_native_home(self):
        for row in self.settled[:-1]:
            self.assertEqual(row['hive']['units'], [])
            self.assertNotIn(128, {unit['prototype_id'] for unit in row['all_factions'][1]['units']})
        built = self.settled[-1]
        unit, = built['hive']['units']
        self.assertEqual(unit, next(row for row in built['all_factions'][1]['units'] if row['runtime_id'] == 19))
        keys = ('runtime_id', 'owner', 'tile', 'home_base_id', 'prototype_id', 'prototype_name', 'damage', 'order_code', 'movement_spent')
        self.assertEqual([unit[key] for key in keys], [19, 2, [1, 3], 1, 128, 'Synthmetal Sentinels', 0, 2, 3])
        self.assertEqual(unit['tile_visibility_mask'] & 2, 0)
        self.assertEqual(unit['tile'], built['hive']['city']['tile'])
        self.assertEqual(built['hive']['city']['project_id'], 0)
        for phase in ('gaian-prototype-monument', 'gaian-prototype-gallery'):
            self.assertEqual(self.points[phase]['hive'], built['hive'])

    def test_all_faction_positions_and_differences_from_the_primary_campaign(self):
        for row in self.output['trace']:
            self.assertEqual([faction['id'] for faction in row['all_factions']], list(range(1, 8)))
            self.assertEqual([faction['id'] for faction in row['all_factions'] if faction['is_human']], [1])
            self.assertTrue(all(len(faction['directed_relationships']) == 8 for faction in row['all_factions']))
        for row in self.settled[1:]:
            compared = row['comparison_to_primary_campaign']
            self.assertEqual(compared['factions'], {'7': {'research_target': {'campaign': 6, 'replay': 3}}})
        end = self.settled[-1]['comparison_to_primary_campaign']
        self.assertEqual(end['actor_tiles'], [{'owner': 3, 'slot': 11, 'campaign_tile': [7, 23], 'replay_tile': [6, 24],
                                               'campaign_visibility': 40, 'replay_visibility': 40}])
        self.assertEqual(end['other'], ['world_tile_grid_sha256'])
        applicable = []
        for kind, path, _, _, space, location in walk_geometry(self.output, ('rectangle', 'point')):
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
            if path[-1] == 'tile' and location == [1, 3]:
                applicable.append(path)
        self.assertTrue(applicable)


if __name__ == '__main__':
    unittest.main()
