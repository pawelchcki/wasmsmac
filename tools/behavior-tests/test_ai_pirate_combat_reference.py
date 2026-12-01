"""Asset-free checks for the original committed Pirates naval attack."""

from copy import deepcopy
import hashlib
import unittest

from protocol import ProtocolError
from state_trace import ai_pirate_combat_contract as contract
from state_trace import ai_pirate_naval_contract as naval
from test_ai_peacekeeper_formers_reference import read_worlds


REFERENCE = contract.DIRECTORY / 'observations/smacx-gog-2.0-ai-pirate-combat.json'


class OriginalPirateNavalCombatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record, cls.states = read_worlds(REFERENCE, contract.CASES)
        cls.prior, cls.opening = read_worlds(contract.PREFIX_RECORD, naval.CASES)
        cls.worlds = list(cls.states.values())
        cls.result = cls.worlds[-1]['pirate_naval_combat']
        cls.events = cls.result['events']

    def test_exact_fresh_pair_matches_archived_naval_opening(self):
        meta = self.record['reference']
        self.assertEqual((self.record['repeat'], self.prior['repeat'], meta['profile']), (2, 2, contract.PROFILE))
        self.assertEqual(meta['prefix_sha256'], hashlib.sha256(contract.PREFIX_RECORD.read_bytes()).hexdigest())
        for field in ('map_sha256', 'executable_sha256', 'roster_input_sha256'):
            self.assertEqual(meta[field], self.prior['reference'][field])
        observed, old = self.worlds[0], self.opening['year-2102']
        fields = ('turn', 'map', 'players', 'research', 'units', 'bases', 'naval_designs')
        self.assertEqual({key: observed[key] for key in fields}, {key: old[key] for key in fields})
        self.assertEqual(contract.normalize(self.worlds, self.events), self.result)

    def test_declared_fixture_uses_stock_sea_design_and_read_back_target(self):
        before, staged, _ = self.worlds
        design = staged['naval_designs']['22']
        self.assertEqual((design['name'], design['chassis_id'], design['domain'], design['chassis_speed']),
                         ('unity-gunship', 3, 1, 4))
        defender = staged['units'][0]
        self.assertEqual((defender['owner'], defender['prototype_id'], defender['damage'], defender['x'], defender['y']),
                         ('player:1', 22, 9, 1, 75))
        self.assertEqual(staged['units'][1:], before['units'][1:])
        self.assertEqual(before['encounter_tiles']['target'][9] & 3, 0)
        self.assertEqual(staged['encounter_tiles']['target'][8], 1)
        self.assertEqual(staged['encounter_tiles']['target'][9] & 3, 2)
        self.assertEqual(staged['encounter_tiles']['gaia-origin'][9] & 3, 1)
        for owner, peer in ((1, 7), (7, 1)):
            key = f'player:{owner}'
            self.assertEqual(staged['diplomacy']['relationships'][key]['status'][peer],
                             before['diplomacy']['relationships'][key]['status'][peer] | 24)

    def test_reciprocal_evaluation_stays_within_pirate_ai_phase(self):
        self.assertEqual(len(self.events), 18)
        fights = [row for row in self.events if row['kind'] == 'battle-fight']
        self.assertEqual([(row['active'], row['attacker']['owner'], row['option'], row['target']) for row in fights],
                         [(7, 7, 0, [1, 75]), (7, 1, 0, [2, 76]), (7, 7, 1, [1, 75])])
        self.assertEqual([row['attacker']['order'] for row in fights], [0, 2, 88])
        computations = [row for row in self.events if row['kind'] == 'battle-compute']
        self.assertEqual([(row['attacker']['slot'], row['defender']['slot'], row['combat_type']) for row in computations],
                         [(6, 0, 2), (6, 0, 0), (0, 7, 0), (0, 6, 2), (0, 7, 0), (6, 0, 2), (6, 0, 0)])

    def test_committed_attack_removes_gaian_ship_and_leaves_pirate_survivor_in_port(self):
        removal = self.events[-2]
        self.assertEqual((removal['kind'], removal['active'], removal['unit']['slot'], removal['unit']['damage']),
                         ('vehicle-remove', 7, 0, 13))
        final = self.worlds[-1]
        survivor, = [unit for unit in final['units'] if unit['id'] == self.result['survivor']]
        self.assertEqual((survivor['native_slot'], survivor['owner'], survivor['prototype_id'], survivor['damage'],
                          survivor['movement_spent_thirds'], [survivor['x'], survivor['y']]), (5, 'player:7', 22, 2, 15, [2, 76]))
        self.assertEqual(final['encounter_tiles']['target'][9] & 2, 0)
        self.assertTrue(all(unit['owner'] != 'player:1' for unit in final['units']))
        self.assertEqual(len(final['bases']), 8)
        pair = final['diplomacy']['relationships']
        self.assertEqual((pair['player:1']['status'][7], pair['player:7']['status'][1]),
                         (3355475992, 3355476248))

    def test_all_actor_locations_and_verified_original_map_glyphs(self):
        self.assertEqual([world['native_camera'] for world in self.worlds],
                         [dict(zoom_factor=0, target_tile=tile) for tile in ([13, 53], [13, 53], [2, 76])])
        baseline = self.worlds[0]['terrain']['tiles']
        for index, world in enumerate(self.worlds):
            self.assertEqual(len(world['players']), 7)
            self.assertEqual(set(world['diplomacy']['relationships']), contract.ROSTER)
            grid = {tuple(row[1:3]): row for row in contract.census.recover_terrain(baseline, world['terrain'])}
            self.assertEqual(len(grid), 1600)
            local = {tuple(tile) for tile in contract.SITES.values()}
            self.assertEqual({point for point, row in grid.items() if row[4] is not None}, local)
            for domain in ('bases', 'units'):
                expected = {row['id']: {'tile': [row['x'], row['y']], 'visibility_mask': grid[row['x'], row['y']][6]}
                            for row in world[domain]}
                self.assertEqual(world['native_entity_locations'][domain], expected)
            view = world['presentation']
            self.assertEqual((view['space'], view['size']), ('viewport-pixels-top-left', [1024, 768]))
            wanted = {'mission-year': [789, 729, 889, 738], 'turn-complete': [839, 579, 957, 589]}
            if index == 0:
                wanted.update({'gaia-city': [488, 324, 569, 335], 'gaia-governor': [489, 338, 569, 349]})
            self.assertEqual({key: row['bounds'] for key, row in view['elements'].items()}, wanted)

    def test_rejects_relabelled_combat_and_undeclared_diplomacy(self):
        for changed in ('active', 'execution', 'relationship'):
            with self.subTest(changed=changed):
                events, worlds = deepcopy(self.events), deepcopy(self.worlds)
                if changed == 'active':
                    events[9]['active'] = 1
                elif changed == 'execution':
                    next(row for row in events if row.get('option') == 1)['option'] = 0
                else:
                    worlds[1]['diplomacy']['relationships']['player:3']['status'][1] ^= 16
                with self.assertRaises(ProtocolError):
                    contract.normalize(worlds, events)


if __name__ == '__main__':
    unittest.main()
