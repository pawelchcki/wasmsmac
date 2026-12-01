"""Asset-free checks for the original natural University Commons decision."""

from copy import deepcopy
import hashlib
import unittest

from protocol import ProtocolError
from state_trace import ai_recreation_commons_contract as contract
from state_trace import ai_spartan_colony_continuation_contract as route
from test_ai_peacekeeper_formers_reference import read_worlds


REFERENCE = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-recreation-commons.json'


class OriginalRecreationCommonsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.states = read_worlds(REFERENCE, contract.CASES)
        cls.previous, cls.frozen = read_worlds(contract.PREFIX_RECORD, route.CASES)
        cls.worlds = list(cls.states.values())
        cls.terminal = cls.worlds[-1]['university_commons_trace']
        cls.events = cls.terminal['events']

    def test_exact_fresh_pair_matches_archived_farm_campaign(self):
        meta = self.record['reference']
        self.assertEqual((self.record['repeat'], self.previous['repeat'], meta['profile']),
                         (2, 2, contract.PROFILE))
        self.assertEqual(meta['prefix_sha256'], hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        for field in ('map_sha256', 'executable_sha256'):
            self.assertEqual(meta[field], self.previous['reference'][field])
        keys = ('turn', 'map', 'players', 'research', 'units', 'bases', 'ecology', 'capital_guard_native')
        for label, world in self.states.items():
            older = self.frozen[label]
            self.assertEqual({key: world[key] for key in keys}, {key: older[key] for key in keys})
            self.assertEqual(world['presentation'], older['spartan_colony_continuation_presentation'])
        self.assertEqual(contract.normalize(self.worlds, self.events), self.terminal)

    def test_original_viewport_and_locations_cover_all_seven_factions(self):
        baseline = self.worlds[0]['terrain']['tiles']
        for world, count in zip(self.worlds, (16, 17, 18, 17), strict=True):
            self.assertEqual((len(world['players']), len(world['bases']), len(world['units'])), (7, 7, count))
            self.assertEqual(len(world['capital_guard_native']['relations']), 56)
            self.assertEqual(set(world['ecology']['treasuries']), contract.ROSTER)
            grid = {tuple(row[1:3]): row for row in contract.census.recover_terrain(baseline, world['terrain'])}
            self.assertEqual(len(grid), 1600)
            for domain in ('bases', 'units'):
                expected = {row['id']: {'tile': [row['x'], row['y']], 'visibility_mask': grid[row['x'], row['y']][6]}
                            for row in world[domain]}
                self.assertEqual(world['native_entity_locations'][domain], expected)
            self.assertEqual(world['native_entity_locations']['bases'][contract.CITY],
                             {'tile': [12, 8], 'visibility_mask': 8})
            view = world['presentation']
            self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
            elements = view['elements']
            self.assertEqual(set(elements), {'mission-year', 'turn-complete', 'gaia-city', 'gaia-governor-project'})
            self.assertEqual(elements['gaia-city']['bounds'], [488, 235, 569, 246])
            self.assertTrue(all(row['measurement'] == 'glyph-pixels' for row in elements.values()))

    def test_original_commons_post_installation_state_and_maintenance_persist(self):
        before, after, later = self.worlds[1:]
        self.assertEqual([world['ecology']['cities'][contract.CITY]['facility_ids'] for world in (before, after, later)],
                         [[1, 8], [1, 6, 8], [1, 6, 8]])
        self.assertEqual([world['ecology']['treasuries'][contract.OWNER] for world in (before, after, later)],
                         [dict(credits=19, facility_maintenance=0), dict(credits=18, facility_maintenance=1),
                          dict(credits=18, facility_maintenance=1)])
        self.assertEqual([(contract.city(world)['population'], contract.city(world)['resources']['nutrients'])
                          for world in (before, after, later)], [(4, 6), (4, 6), (4, 12)])

    def test_worked_mask_expands_at_fixed_population(self):
        before, after, later = self.worlds[1:]
        projections = [world['university_city_work'] for world in (before, after, later)]
        self.assertEqual([(work['base']['population'], work['base']['mask'], work['specialist_codes'])
                          for work in projections], [(4, 7, [1, 1]), (4, 31, []), (4, 31, [])])
        tiles = [{row['bit']: [row['x'], row['y']] for row in work['worked_tiles']} for work in projections]
        self.assertEqual(tiles[0], {bit: tiles[1][bit] for bit in (0, 1, 2)})
        self.assertEqual({bit: tiles[1][bit] for bit in set(tiles[1]) - set(tiles[0])}, {3: [13, 9], 4: [12, 10]})
        self.assertEqual(tiles[1], tiles[2])

    def test_native_cost_install_rollover_and_later_reselection_are_paired(self):
        self.assertEqual(len(self.events), 17)
        first = self.events[0]
        self.assertEqual((first['project_id'], first['minerals'], first['workers']), (-6, 35, 2))
        comparison, debit, install = self.events[5:8]
        self.assertEqual((comparison['minerals'], comparison['required_minerals'], debit['minerals']),
                         (38, 36, 2))
        self.assertEqual((debit['facility_bits_0_7'], install['facility_bits_0_7'], install['mask']), (2, 66, 64))
        self.assertEqual([row['selected'] for row in self.events if row['kind'] == 'selection-return'],
                         [-6, 192, 192])
        production_return, later_choice = self.events[12:14]
        self.assertEqual((production_return['kind'], later_choice['kind']), ('production-return', 'selection-entry'))
        self.assertEqual([(row['workers'], row['worked_mask'], row['nutrient_intake'], row['energy_credits'])
                          for row in (install, production_return, later_choice)],
                         [(2, 7, 8, 19), (2, 7, 8, 19), (4, 31, 14, 18)])
        self.assertEqual(self.terminal['new_worked_tiles'],
                         self.worlds[2]['university_city_work']['worked_tiles'][3:])

    def test_rejects_changed_installation_debit_and_worker_transition(self):
        for changed in ('mask', 'debit', 'jobs'):
            with self.subTest(changed=changed):
                events, worlds = deepcopy(self.events), deepcopy(self.worlds)
                if changed == 'mask':
                    events[7]['mask'] = 8
                elif changed == 'debit':
                    events[6]['minerals'] = 3
                else:
                    contract.city(worlds[2])['jobs']['workers'] = 3
                with self.assertRaises(ProtocolError):
                    contract.normalize(worlds, events)


if __name__ == '__main__':
    unittest.main()
