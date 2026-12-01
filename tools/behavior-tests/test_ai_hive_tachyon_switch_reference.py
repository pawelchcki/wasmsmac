"""Check the two actual native Drone Mound project writes and the original UI."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'ai-hive-tachyon-switch'
PREFIX = ROOT / 'observations/smacx-gog-2.0-ai-late-recycling-tanks.json'
EXE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'
TILE = [23, 5]


class HiveTachyonSwitchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = read_json(ROOT / f'cases/{SLUG}.json')
        cls.archive = read_json(ROOT / f'observations/smacx-gog-2.0-{SLUG}.json')
        case, = cases['cases']
        cls.fixture = case['input']
        cls.output = validate_observations(cls.archive, cases)[case['id']]

    def test_exact_load_and_the_frozen_original_capital_prefix(self):
        self.assertEqual(self.archive['repeat'], 2)
        metadata = self.archive['reference']
        self.assertEqual(metadata['executable_sha256'], EXE)
        self.assertEqual(metadata['source_save_sha256'], self.fixture['save']['sha256'])
        prefix_sha = sha256(PREFIX.read_bytes()).hexdigest()
        self.assertEqual((metadata['capital_prefix_sha256'], self.fixture['capital_prefix_sha256']),
                         (prefix_sha, prefix_sha))
        capital = self.output['capital_prefix']
        self.assertEqual(capital, read_json(PREFIX)['observations'][0]['output'])
        self.assertEqual((capital['load']['fresh_native_turn'], capital['load']['requested_year']), (1, 2621))
        stages = {row['id']: row for row in capital['trace']}
        self.assertEqual(stages['hurry-quote']['quote'], {'cost': 128, 'reserve': 569})
        self.assertEqual((stages['hurry-paid']['gaian_credits'], stages['hurry-paid']['city']['minerals']), (441, 32))
        self.assertEqual(stages['installed']['installed_facilities'], [1, 3])
        self.assertTrue(all(self.output['trace'][0]['comparison_to_primary_campaign']['native_exact'].values()))

    def test_observed_indexed_writes_before_and_inside_paired_production(self):
        self.assertEqual(self.output['outcome'], {'native_year_of_writes': 2626, 'settled_year': 2627, 'design_slot': 140,
                                                 'city_slot': 26, 'tile': TILE, 'projects': [140, -6, -24],
                                                 'observed_minerals': [52, 52, 22], 'matching_allocations': 0,
                                                 'matching_removals': 0})
        self.assertEqual(self.output['project_definitions'], [{'project': -6, 'label': 'recreation-commons'},
                                                             {'project': -24, 'label': 'hab-complex'}])
        events = self.output['events']
        self.assertEqual([row['kind'] for row in events],
                         ['city-project-write', 'city-production-entry', 'city-project-write', 'city-production-return'])
        self.assertEqual([(row['turn'], row['active'], row['inside_city_production']) for row in events],
                         [(526, 2, flag) for flag in (False, False, True, True)])
        self.assertEqual([row['unit_count'] for row in events], [89, 92, 92, 92])
        self.assertEqual([(row['city']['slot'], row['city']['owner'], row['city']['tile'], row['city']['project'],
                           row['city']['minerals']) for row in events],
                         [(26, 2, TILE, -6, 52), (26, 2, TILE, -6, 52), (26, 2, TILE, -24, 22), (26, 2, TILE, -24, 22)])
        for write, old in zip(events[::2], (140, -6), strict=True):
            self.assertEqual((write['previous_project'], write['source']), (old, 'indexed-city-project-store'))
        self.assertEqual(events[-1]['result'], 0)

    def test_complete_primary_subject_and_measured_unrest_controls(self):
        trace = self.output['trace']
        self.assertEqual([row['year'] for row in trace], self.fixture['years'])
        self.assertEqual([row['native_turn'] for row in trace], list(range(521, 528)))
        self.assertEqual([row['project_name'] for row in trace], ['trained-tachyon-speeder'] * 6 + ['hab-complex'])
        self.assertEqual([row['subject']['city']['minerals'] for row in trace], [42, 44, 46, 48, 50, 52, 22])
        original = trace[0]['subject']['design']
        self.assertEqual([original[key] for key in ('slot', 'name', 'cost', 'abilities', 'flags')],
                         [140, 'Trained Tachyon Speeder', 11, 16384, 389])
        self.assertEqual([row['subject']['design'] for row in trace], [original] * 6 + [dict(original, flags=261)])
        for row in trace:
            actual = row['subject']
            self.assertEqual(actual, row['primary_subject'])
            self.assertEqual(actual['actors_of_design'], [])
            self.assertEqual(actual['city']['waiting'], [])
            self.assertEqual(actual['city']['tile'], TILE)
            self.assertEqual(40 in actual['hive']['owned_tech_ids'], row['year'] == 2627)
        hive = trace[-1]['subject']['hive']
        self.assertEqual((hive['research_target'], hive['research_accumulated']), (36, 55))
        protest, riot, focused = self.output['notices']
        self.assertEqual([(r['id'], r['native_turn'], r['input_viewport_point']) for r in (protest, riot, focused)],
                         [('creche-protest', 527, [511, 432]), ('drone-riots', 527, [510, 452]),
                          ('drone-riots-proceed', 527, [676, 482])])
        for notice in (protest, riot):
            self.assertEqual(notice['subject'], self.output['primary'][notice['id']])
            self.assertEqual(notice['subject']['city']['project'], -24)
        for notice, focus in ((riot, 'zoom'), (focused, 'proceed')):
            self.assertEqual([item['id'] for item in notice['locations']['elements'] if item.get('selected')], [focus])
        self.assertEqual(focused['world'], riot['world'])

    def test_all_faction_positions_and_named_viewport_spaces(self):
        for point in self.output['trace'] + self.output['notices']:
            world = point['world']
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertEqual(set(world['diplomacy']['relationships']), {f'player:{owner}' for owner in range(1, 8)})
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']])
                                  for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile'])
                                  for row in world['entity_locations'][group]])
        write_tiles = []
        for kind, path, _, _, space, location in walk_geometry(self.output, ('rectangle', 'point')):
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
            if kind == 'point' and 'events' in path:
                write_tiles.append((space, location))
        self.assertEqual(write_tiles, [(MAP_TILE, TILE)] * 4)


if __name__ == '__main__':
    unittest.main()
