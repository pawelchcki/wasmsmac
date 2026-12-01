"""Verify the original Spartan Air Power recipe and separate production replay."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'ai-spartan-air-production'
EXE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
SAVE = 'fd5fe109ec3c67278eda74f2e31ee785bdba1cc87e3c5008af055608421ac7cf'


class SpartanAirProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = read_json(ROOT / f'cases/{SLUG}.json')
        cls.archive = read_json(ROOT / f'observations/smacx-gog-2.0-{SLUG}.json')
        case, = spec['cases']
        cls.output = validate_observations(cls.archive, spec)[case['id']]
        cls.fixture = case['input']
        cls.rows = cls.output['trace']

    @staticmethod
    def elements(location):
        return {piece['id']: piece for piece in location['elements']}

    def test_exact_fresh_original_load_and_source_provenance(self):
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['executable_sha256'], EXE)
        self.assertEqual(self.archive['reference']['source_save_sha256'], SAVE)
        load = self.output['load']
        self.assertEqual((load['initial_native_turn'], load['summary_native_turn'], load['original_file']), (1, 371, 'TRACE370.SAV'))
        selector = self.elements(load['selector'])
        self.assertTrue(selector['entry-file']['selected'])
        self.assertEqual(selector['entry-file']['bounds'], [359, 230, 664, 246])
        self.assertEqual(selector['ok']['bounds'], [364, 502, 510, 522])
        self.assertEqual(self.elements(load['summary'])['mission-year']['label'], 'MISSION YEAR 2471')
        restored = self.rows[0]
        proof = restored['comparison_to_primary_campaign']
        self.assertTrue(all(proof['native_exact'].values()))
        for field in ('queues', 'prototypes', 'tiles', 'entity_locations_sha256'):
            self.assertTrue(proof['other_exact'][field])
        self.assertEqual([row['id'] for row in restored['world']['native']['players']], list(range(1, 8)))

    def test_actual_historical_air_research_appearance_and_original_selection_are_separate(self):
        rules = self.output['rules']
        self.assertEqual(rules['chassis'], {'native_id': 5, 'name': 'Needlejet', 'domain': 2,
                                           'required_technology_id': 39, 'required_source_key': 'DocAir'})
        self.assertEqual(rules['weapon'], {'native_id': 5, 'name': 'Chaos Gun', 'required_technology_id': 16,
                                          'required_source_key': 'String'})
        original = self.rows[0]['sparta']['design']
        self.assertEqual(original, {'slot': 327, 'name': 'Chaos Penetrator', 'chassis': 5, 'weapon': 5, 'armor': 0,
                                    'reactor': 1, 'capacity': 0, 'cost': 5, 'abilities': 0, 'obsolete': 0,
                                    'flags': 197, 'prototyped': True})
        contexts = {(row['source'], row['year']): row for row in self.output['historical_context']}
        for name, next_target in (('primary', 80), ('replay-a', 80), ('replay-b', 13)):
            previous, after = (contexts[(name, year)] for year in (2458, 2459))
            for row in (previous, after):
                self.assertEqual(row['receipt_sha256'], self.fixture['source_files'][f'{name}-{row["year"]}.private.json'])
            before = previous['sparta']
            self.assertFalse(before['owns_air_power'])
            self.assertTrue(before['owns_superstring_theory'])
            self.assertEqual((before['research_target'], before['research_accumulated'], before['design']), (39, 404, None))
            self.assertTrue(after['sparta']['owns_air_power'])
            self.assertEqual(after['sparta']['design'], original)
            self.assertEqual(after['sparta']['research_target'], next_target)
            self.assertEqual(after['sparta']['aircraft'], [])
        chosen = contexts[('primary', 2462)]['sparta']
        self.assertEqual((chosen['base']['tile'], chosen['base']['project'], chosen['base']['minerals']), ([12, 8], 327, 21))
        self.assertEqual(chosen['aircraft'], [])
        self.assertEqual([row['year'] for row in self.rows], [2471, 2472, 2473, 2474])

    def test_original_city_build_and_new_aircraft_match_the_primary_outcome(self):
        for row in self.rows:
            self.assertEqual([p['id'] for p in row['factions']], list(range(1, 8)))
            self.assertEqual([p['id'] for p in row['factions'] if p['is_human']], [1])
            self.assertFalse(row['factions'][2]['alive'])
            world = row['world']
            self.assertEqual([p['id'] for p in world['native']['players']], list(range(1, 8)))
            for group in ('units', 'bases'):
                self.assertEqual([(actor['runtime_id'], actor['owner'], [actor['x'], actor['y']]) for actor in world['native'][group]],
                                 [(actor['native_slot'], actor['owner'], actor['tile']) for actor in world['entity_locations'][group]])
            self.assertEqual(row['sparta']['base']['tile'], [12, 8])
            self.assertEqual(row['sparta']['base']['owner'], 5)
            self.assertEqual(row['sparta']['base']['waiting'], [])
            self.assertTrue(row['sparta']['owns_air_power'])
            self.assertTrue(row['sparta']['owns_superstring_theory'])
        self.assertEqual([(row['sparta']['base']['project'], row['sparta']['base']['minerals']) for row in self.rows],
                         [(327, 47), (327, 50), (327, 53), (-6, 1)])
        self.assertEqual(self.rows[-1]['project_name'], 'recreation-commons')
        self.assertTrue(all(row['base_name'] == 'University Base' for row in self.rows))
        for row in self.rows[:-1]:
            self.assertEqual(row['sparta']['aircraft'], [])
        actor, = self.rows[-1]['sparta']['aircraft']
        self.assertEqual([actor[key] for key in ('runtime_id', 'owner', 'tile')], [45, 5, [12, 8]])
        self.assertEqual([actor[key] for key in ('prototype_id', 'home_base_id', 'damage', 'order_code', 'movement_spent', 'work')],
                         [327, 2, 0, 2, 30, 0])
        self.assertEqual(actor['tile_visibility_mask'] & 2, 0)
        comparison = self.rows[-1]['comparison_to_primary_campaign']
        self.assertFalse(comparison['native_exact']['units'])
        self.assertNotIn(45, comparison['units']['changed'])
        self.assertFalse(comparison['other_exact']['tiles'])
        self.assertTrue(self.rows[-1]['changed_tiles'])
        self.assertEqual([{key: value for key, value in actor.items() if key != 'home_base_id'}], self.output['primary_fielded_actors'])

    def test_original_player_acknowledgment_locations_and_coordinate_systems(self):
        events = self.output['events']
        self.assertEqual([(row['id'], row['native_turn']) for row in events],
                         [('project-progress', 371), ('project-completed', 372), ('new-project', 372)])
        self.assertEqual([self.elements(row['locations'])['ok']['bounds'] for row in events],
                         [[182, 422, 840, 442], [182, 488, 840, 508], [182, 422, 840, 442]])
        for row in self.rows:
            painted = self.elements(row['locations'])
            self.assertEqual(painted['mission-year']['label'], f'MISSION YEAR {row["year"]}')
            self.assertEqual(painted['turn-complete']['bounds'], [783, 572, 1016, 595])
        aircraft_points = []
        for kind, path, _, _, space, location in walk_geometry(self.output, ('rectangle', 'point')):
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
            if kind == 'point' and 'aircraft' in path and location == [12, 8]:
                aircraft_points.append(path)
        self.assertTrue(aircraft_points)


if __name__ == '__main__':
    unittest.main()
