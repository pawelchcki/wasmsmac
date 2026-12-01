"""Check the original Hive's trained prototype, queue and human research branch."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'ai-hive-trained-tachyon'
EXE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
TILE = [23, 5]
OLD = {'slot': 140, 'name': 'Tachyon Rover', 'chassis': 1, 'weapon': 7, 'armor': 0, 'reactor': 1, 'capacity': 0,
       'cost': 9, 'abilities': 0, 'obsolete': 4, 'flags': 453, 'prototyped': True}
NEW = dict(OLD, name='Trained Tachyon Speeder', cost=11, abilities=16384, obsolete=0, flags=389)


class HiveTrainedTachyonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = read_json(ROOT / f'cases/{SLUG}.json')
        cls.archive = read_json(ROOT / f'observations/smacx-gog-2.0-{SLUG}.json')
        case, = cases['cases']
        cls.fixture = case['input']
        cls.output = validate_observations(cls.archive, cases)[case['id']]

    def test_exact_load_and_stock_technology_sources(self):
        self.assertEqual(self.archive['repeat'], 2)
        metadata = self.archive['reference']
        self.assertEqual(metadata['executable_sha256'], EXE)
        self.assertEqual(metadata['source_save_sha256'], self.fixture['save']['sha256'])
        restored = self.output['load']
        self.assertEqual((restored['initial_native_turn'], restored['summary_native_turn'], restored['original_file']),
                         (1, 501, 'TRACE500.SAV'))
        trace = self.output['trace']
        self.assertEqual([point['year'] for point in trace], self.fixture['years'])
        self.assertEqual([point['native_turn'] for point in trace], list(range(501, 510)))
        self.assertTrue(all(trace[0]['comparison_to_primary_campaign']['native_exact'].values()))
        rules = self.output['rules']
        self.assertEqual(rules['ability'], {'native_flag': 16384, 'name': 'High Morale', 'name_prefix': 'Trained',
                                           'required_technology_id': 37})
        self.assertEqual((rules['chassis']['technology_id'], rules['weapon']['technology_id']), (5, 20))
        self.assertEqual(rules['initial_facility_project'], {'native_id': -3, 'name': 'Recycling Tanks'})
        self.assertEqual({row['id']: row['name'] for row in rules['technology']}, {
            5: 'Doctrine: Mobility', 17: 'Advanced Military Algorithms', 20: 'Unified Field Theory',
            37: 'Intellectual Integrity', 40: 'Photon/Wave Mechanics', 58: 'Centauri Empathy', 72: 'Optical Computers',
        })

    def test_hive_redesign_and_queue_match_primary_while_research_branches_differ(self):
        trace = self.output['trace']
        for index, point in enumerate(trace):
            actual, primary = point['subject'], point['primary_subject']
            final = index == 8
            self.assertEqual((point['city_name'], actual['hive']['id'], actual['hive']['is_human']),
                             ('The Drone Mound', 2, False))
            self.assertTrue({5, 20} <= set(actual['hive']['owned_tech_ids']))
            self.assertEqual(37 in actual['hive']['owned_tech_ids'], final)
            self.assertEqual(37 in primary['hive']['owned_tech_ids'], final)
            self.assertEqual(actual['city'], {'base_slot': 26, 'owner': 2, 'tile': TILE,
                                              'project': 140 if final else -3, 'waiting': [], 'minerals': (index + 1) * 2})
            self.assertEqual(actual['design'], NEW if final else OLD)
            self.assertEqual(actual['actors_of_design'], [])
            self.assertEqual(point['project_name'], 'trained-tachyon-speeder' if final else 'recycling-tanks')
            for key in ('gaia', 'city', 'design', 'actors_of_design'):
                self.assertEqual(actual[key], primary[key])
        pair = ('research_target', 'research_accumulated')
        labs = [(37, amount) for amount in (130, 186, 243, 300, 357, 414, 471)]
        for source, expected in (('subject', labs + [(37, 530), (58, 17)]),
                                 ('primary_subject', labs + [(37, 528), (40, 14)])):
            self.assertEqual([tuple(point[source]['hive'][key] for key in pair) for point in trace], expected)
        self.assertEqual(self.output['outcome'], {'native_year': 2609, 'new_hive_technology_id': 37,
                                                 'old_design': OLD, 'new_design': NEW, 'city_slot': 26,
                                                 'tile': TILE, 'old_project': -3, 'new_project': 140, 'settled_minerals': 18})

    def test_actual_optical_award_and_measured_four_card_selection(self):
        award, chooser = self.output['notices']
        self.assertEqual([(n['id'], n['native_turn']) for n in (award, chooser)],
                         [('optical-computers', 503), ('research-chooser', 503)])
        for notice in (award, chooser):
            p1 = notice['subject']['gaia']
            self.assertIn(72, p1['owned_tech_ids'])
            self.assertEqual((p1['research_target'], p1['research_accumulated']), (-1, 120))
            self.assertEqual(p1, self.output['primary'][notice['id']]['gaia'])
        award_items = {row['id']: row for row in award['locations']['elements']}
        self.assertEqual(award_items['technology-name']['label'], 'OPTICAL COMPUTERS')
        self.assertEqual(award_items['ok']['bounds'], [252, 649, 772, 669])
        self.assertEqual((award['input_control'], award['input_viewport_point']), ('ok', [512, 659]))
        cards = [row for row in chooser['locations']['elements'] if row['role'] == 'option']
        self.assertEqual([(row['label'], row['bounds']) for row in cards],
                         [('PROGENITOR PSYCH', [41, 206, 270, 587]), ('ADVANCED SUBATOMIC THEORY', [276, 206, 507, 587]),
                          ('SECRETS OF THE HUMAN BRAIN', [513, 206, 744, 587]),
                          ('ADVANCED MILITARY ALGORITHMS', [750, 206, 981, 587])])
        self.assertEqual((chooser['input_control'], chooser['input_viewport_point']), ('card-3', [865, 396]))
        settled = self.output['trace'][2]['subject']['gaia']
        self.assertEqual((settled['research_target'], settled['research_accumulated']), (17, 1))
        self.assertEqual(settled, self.output['primary']['military-algorithms-selected']['gaia'])

    def test_all_faction_positions_and_named_research_viewport(self):
        for point in self.output['trace'] + self.output['notices']:
            world = point['world']
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertEqual(set(world['diplomacy']['relationships']), {f'player:{owner}' for owner in range(1, 8)})
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']])
                                  for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile'])
                                  for row in world['entity_locations'][group]])
        actual = []
        for kind, path, _, _, space, location in walk_geometry(self.output, ('rectangle', 'point')):
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
            if kind == 'point' and ('outcome' in path or 'input_viewport_point' in path):
                actual.append((space, location))
        self.assertIn((VIEWPORT_SPACE, [512, 659]), actual)
        self.assertIn((VIEWPORT_SPACE, [865, 396]), actual)
        self.assertIn((MAP_TILE, TILE), actual)


if __name__ == '__main__':
    unittest.main()
