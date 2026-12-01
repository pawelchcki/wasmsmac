"""Check original aircraft identity, first-round removal and measured locations."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'ai-spartan-air-dispatch'
EXE = '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf'


class SpartanAirDispatchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cases = read_json(ROOT / f'cases/{SLUG}.json')
        cls.archive = read_json(ROOT / f'observations/smacx-gog-2.0-{SLUG}.json')
        case, = cases['cases']
        cls.fixture = case['input']
        cls.output = validate_observations(cls.archive, cases)[case['id']]
        cls.before, cls.after = (cls.output[key] for key in ('before', 'after'))

    def test_exact_production_prefix_and_separate_primary_source(self):
        self.assertEqual(self.archive['repeat'], 2)
        metadata = self.archive['reference']
        self.assertEqual(metadata['executable_sha256'], EXE)
        for field, proof in (('source_save_sha256', 'source_save_sha256'), ('source_production_sha256', 'production_record_sha256'),
                             ('source_primary_sha256', 'primary_my2475_receipt_sha256')):
            self.assertEqual(metadata[field], self.fixture[proof])
        self.assertEqual(self.output['production_prefix_years'], [2471, 2472, 2473, 2474])
        frozen = read_json(ROOT / 'observations/smacx-gog-2.0-ai-spartan-air-production.json')['observations'][0]['output']['trace'][-1]
        self.assertEqual(self.before, {key: value for key, value in frozen.items() if key in self.before})
        self.assertEqual(self.output['primary_subject']['aircraft'], [])
        self.assertEqual(self.output['primary_subject']['design'], self.before['sparta']['design'])
        self.assertEqual(self.output['primary_subject']['base'], self.after['sparta']['base'])

    def test_same_healthy_actor_is_directly_removed_at_its_home(self):
        actor, = self.before['sparta']['aircraft']
        entry, exit = self.output['events']
        self.assertEqual((entry['kind'], exit['kind']), ('removal-entry', 'removal-return'))
        self.assertEqual(entry['victim'], entry['aircraft'])
        self.assertEqual([actor[key] for key in ('runtime_id', 'owner', 'tile', 'home_base_id', 'prototype_id')],
                         [45, 5, [12, 8], 2, 327])
        subject = entry['aircraft']
        self.assertEqual([subject[key] for key in ('slot', 'owner', 'tile', 'home_base_id', 'prototype_id')],
                         [45, 5, [12, 8], 2, 327])
        self.assertEqual([subject[key] for key in ('damage', 'order', 'movement_spent', 'work')], [0, 2, 0, 0])
        self.assertEqual(actor['movement_spent'], 30)
        self.assertTrue(entry['aircraft_is_victim'])
        self.assertTrue(entry['via_destroy_wrapper'])
        self.assertFalse(entry['known_crash_chain'])
        self.assertEqual((entry['turn'], entry['active'], entry['unit_count']), (374, 5, 46))
        self.assertEqual((exit['turn'], exit['active'], exit['unit_count'], exit['removed_slot'], exit['aircraft']),
                         (374, 5, 45, 45, None))
        self.assertTrue(all(value == 0 for value in self.output['observed_paths'].values()))
        home = {'native_slot': 2, 'owner': 5, 'tile': [12, 8], 'project': -6, 'minerals': 1}
        self.assertEqual((entry['home'], exit['home']), (home, home))
        before_energy = self.before['world']['diplomacy']['relationships']['player:5']['energy']
        after_energy = self.after['world']['diplomacy']['relationships']['player:5']['energy']
        self.assertEqual([before_energy, entry['treasury'], exit['treasury'], after_energy], [82, 82, 82, 0])
        self.assertEqual(self.after['sparta'], dict(self.before['sparta'], aircraft=[]))
        self.assertFalse(any((row['owner'], row['prototype_id']) == (5, 327) for row in self.after['world']['native']['units']))

    def test_all_original_factions_and_physical_map_measurements(self):
        self.assertEqual([self.before['year'], self.after['year']], [2474, 2475])
        self.assertEqual(self.before['base_name'], 'University Base')
        self.assertEqual(self.after['project_name'], 'recreation-commons')
        for row in (self.before, self.after):
            world = row['world']
            self.assertEqual([p['id'] for p in world['native']['players']], list(range(1, 8)))
            self.assertEqual(set(world['diplomacy']['relationships']), {f'player:{owner}' for owner in range(1, 8)})
            for group in ('units', 'bases'):
                self.assertEqual([(actor['runtime_id'], actor['owner'], [actor['x'], actor['y']]) for actor in world['native'][group]],
                                 [(actor['native_slot'], actor['owner'], actor['tile']) for actor in world['entity_locations'][group]])
            self.assertEqual(row['sparta']['base'], {'base_slot': 2, 'owner': 5, 'tile': [12, 8], 'project': -6, 'waiting': [], 'minerals': 1})
            entries = {item['id']: item for item in row['locations']['elements']}
            self.assertEqual(entries['mission-year']['label'], f'MISSION YEAR {row["year"]}')
            self.assertEqual(entries['turn-complete']['bounds'], [783, 572, 1016, 595])
        locations = []
        for kind, path, _, _, space, location in walk_geometry(self.output, ('rectangle', 'point')):
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
            if kind == 'point' and 'events' in path and location == [12, 8]:
                locations.append(path)
        self.assertTrue(locations)


if __name__ == '__main__':
    unittest.main()
