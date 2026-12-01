"""Check the exact original Plasma infantry Probe Team roster, queue and birth."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, locations

ROOT = Path(__file__).resolve().parent
CASE_PATH = ROOT / 'state_trace/cases/workshop-plasma-probe.json'
REFERENCE = ROOT / 'state_trace/observations/smacx-gog-2.0-workshop-plasma-probe.json'


class PlasmaProbeReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASE_PATH)
        cls.case, = suite['cases']
        cls.archive = read_json(REFERENCE)
        cls.output = validate_observations(cls.archive, suite)[cls.case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_source_and_recipe_registration(self):
        self.assertEqual(self.archive['repeat'], 2)
        reference = self.archive['reference']
        self.assertEqual(reference['adapter_sha256'], 'dab2442c5a07e1411593285d90dd59bbbf2d18b14f3e548208b935c671086053')
        self.assertEqual(reference['executable_sha256'], '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(reference['source_save_sha256'], self.case['input']['save_sha256'])
        self.assertTrue(all(self.output['source_comparison'].values()))
        self.assertEqual(tuple(self.points), (
            'reloaded', 'workshop', 'rover-selected', 'chassis-picker', 'infantry-draft', 'armor-picker',
            'plasma-draft', 'applied', 'workshop-done', 'locator', 'capital', 'production-open',
            'production-focused', 'queued', 'ready-to-advance', 'asteroid-strike', 'born',
        ))
        old = self.points['rover-selected']['source_design']
        new = self.points['applied']['plasma_design']
        self.assertEqual([(point['slot'], point['chassis'], point['weapon'], point['armor'],
                           point['reactor'], point['abilities'], point['cost'])
                          for point in (old, new)], [(127, 1, 21, 1, 1, 0, 6), (68, 0, 21, 2, 1, 0, 4)])
        self.assertEqual([self.points[key]['preview']['cost_minerals'] for key in
                          ('rover-selected', 'infantry-draft', 'plasma-draft', 'applied')], [48, 24, 32, 32])
        self.assertIsNone(self.points['plasma-draft']['plasma_design'])

    def test_confirmation_then_ordinary_original_birth(self):
        opened, focused, queued, paused, born = (self.points[key] for key in (
            'production-open', 'production-focused', 'queued', 'asteroid-strike', 'born'))
        self.assertEqual((opened['catalogue']['focus_index'], focused['catalogue']['focus_index']), (5, 10))
        self.assertEqual(opened['catalogue']['options'], focused['catalogue']['options'])
        self.assertEqual(focused['catalogue']['options'][8:11], [127, 6, 68])
        self.assertEqual([(row['capital']['project'], row['capital']['minerals']) for row in
                          (opened, focused, queued, paused)], [(67, 31), (67, 31), (68, 31), (68, 31)])
        self.assertEqual((paused['native_turn'], paused['pending_year'], paused['modal']), (582, 2682, 1))
        self.assertEqual((born['native_turn'], born['modal']), (582, 0))
        self.assertIsNone(paused['actor'])
        self.assertFalse(paused['plasma_design']['prototyped'])
        self.assertTrue(born['plasma_design']['prototyped'])
        self.assertEqual((paused['plasma_design']['flags'], born['plasma_design']['flags']), (1, 5))
        self.assertEqual(born['capital'], {**queued['capital'], 'minerals': 0})
        actor = born['actor']
        self.assertEqual((actor['native_slot'], actor['design_id'], actor['owner_slot'], actor['home_base_slot'],
                          actor['tile'], actor['movement_spent'], actor['order_code'], actor['damage'],
                          actor['active_selection']),
                         (121, 68, 1, 0, [19, 67], 0, 0, 0, True))
        self.assertEqual(born['selection'], {'mode': 1, 'selected_native_slot': actor['native_slot']})
        self.assertEqual((queued['all_faction_energy']['player:1'], paused['all_faction_energy']['player:1'],
                          born['all_faction_energy']['player:1']), (352, 352, 355))

    def test_same_year_actions_preserve_unrelated_designs_and_world(self):
        loaded, applied, queued = (self.points[key] for key in ('reloaded', 'applied', 'queued'))
        self.assertEqual(loaded['world']['entity_locations'], applied['world']['entity_locations'])
        self.assertEqual(loaded['world']['entity_locations'], queued['world']['entity_locations'])
        self.assertEqual(loaded['world']['native'], applied['world']['native'])
        self.assertEqual(applied['world']['native']['units'], queued['world']['native']['units'])
        self.assertEqual(applied['world']['native']['players'], queued['world']['native']['players'])
        initial_bases = applied['world']['native']['bases']
        final_bases = queued['world']['native']['bases']
        self.assertEqual(final_bases, [{**initial_bases[0], 'project_id': 68}, *initial_bases[1:]])
        self.assertEqual(queued['world']['queues'], [queued['capital'], *loaded['world']['queues'][1:]])
        self.assertEqual(applied['world']['prototypes'], queued['world']['prototypes'])
        self.assertEqual(applied['world']['prototypes']['count'], loaded['world']['prototypes']['count'] + 1)
        for point in (applied, queued):
            self.assertEqual(point['source_design'], loaded['source_design'])
            self.assertEqual(point['all_faction_energy'], loaded['all_faction_energy'])

    def test_world_and_measured_location_index(self):
        worlds = [point['world'] for point in self.points.values() if 'world' in point]
        self.assertEqual(len(worlds), 5)
        for world in worlds:
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertEqual(set(world['diplomacy']['relationships']), {f'player:{owner}' for owner in range(1, 8)})
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']])
                                  for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile'])
                                  for row in world['entity_locations'][group]])
        entries = [row for row in locations(ROOT, ('rectangle', 'point')) if row['case'] == self.case['id']]
        self.assertTrue(entries)
        for row in entries:
            self.assertNotEqual(row['space'], UNSPECIFIED, row['pointer'])
            if row['space'] == VIEWPORT_SPACE:
                self.assertEqual(row['viewport_size'], [1024, 768], row['pointer'])
        controls = {(row['checkpoint'], row['label']): row['bounds'] for row in entries if row['kind'] == 'rectangle'}
        self.assertEqual(controls[('plasma-draft', 'APPLY')], [272, 494, 316, 504])
        self.assertEqual(controls[('chassis-picker', 'INFANTRY')], [271, 176, 320, 183])
        self.assertEqual(controls[('armor-picker', 'PLASMA STEEL')], [472, 176, 551, 183])
        self.assertEqual(controls[('production-focused', 'focus-outline')], [177, 286, 307, 389])
        self.assertEqual(controls[('born', '(0-3-1)')], [54, 656, 89, 667])
        self.assertTrue(any(row['checkpoint'] == 'born' and row['space'] == MAP_TILE and row['point'] == [19, 67]
                            for row in entries))


if __name__ == '__main__':
    unittest.main()
