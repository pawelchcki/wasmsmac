"""Check the exact original BR636 Workshop lifecycle with zero Gaian cities."""

from collections import Counter
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, locations

ROOT = Path(__file__).resolve().parent
CASES = ROOT / 'state_trace/cases/workshop-cityless.json'
REFERENCE = ROOT / 'state_trace/observations/smacx-gog-2.0-workshop-cityless.json'
EXPECTED_PHASES = ('loaded-map', 'workshop-open', 'laser-penetrator', 'rover-formers', 'recon-rover',
                   'armor-picker', 'plasma-draft', 'applied', 'workshop-done', 'workshop-reopen',
                   'plasma-reselected', 'final-map')


class CitylessWorkshopReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.case, = suite['cases']
        cls.archive = read_json(REFERENCE)
        cls.output = validate_observations(cls.archive, suite)[cls.case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_pinned_load_and_cityless_native_stack(self):
        self.assertEqual(self.archive['repeat'], 2)
        reference = self.archive['reference']
        self.assertEqual(reference['executable_sha256'], '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(reference['source_save_sha256'], self.case['input']['save']['sha256'])
        restored = self.output['load']
        self.assertEqual((restored['initial_native_turn'], restored['summary_native_turn'], restored['original_file']),
                         (1, 637, 'BR636.SAV'))
        comparison = self.output['source_comparison']
        self.assertTrue(all(comparison['matched_scopes'].values()))
        self.assertEqual(comparison['idle_peer_slot'], {'sealed': 7, 'reloaded': 0})
        self.assertEqual(tuple(self.points), EXPECTED_PHASES)
        outcome = self.output['outcome']
        actors = outcome['gaian_units']
        self.assertEqual((outcome['gaian_city_count'], outcome['stack_tile'], len(actors)), (0, [5, 29], 9))
        self.assertEqual([actor['runtime_id'] for actor in actors], list(range(131, 140)))
        self.assertEqual(Counter(str(row['prototype_id']) for row in actors), {'0': 3, '1': 1, '65': 5})
        self.assertEqual({(row['owner'], row['x'], row['y'], row['home_base_id']) for row in actors},
                         {(1, 5, 29, -1)})
        for point in self.points.values():
            self.assertEqual((point['native_turn'], point['gaian_city_count'], point['gaian_unit_count'],
                              point['selected_actor']), (637, 0, 9, actors[-1]))

    def test_existing_roster_and_actual_single_mode_apply(self):
        existing = self.output['outcome']['gaian_designs_before']
        self.assertEqual([(row['slot'], row['name']) for row in existing], [
            (64, 'Laser Squad'), (65, 'Recon Rover'), (66, 'Laser Penetrator'), (67, 'Rover Formers'), (127, 'Rover Probe Team'),
        ])
        inspected = [self.points[x] for x in ('laser-penetrator', 'rover-formers', 'recon-rover')]
        self.assertEqual([(row['draft']['slot'], row['preview']['cost_minerals'], row['preview']['red_quote'])
                          for row in inspected], [(66, 16, False), (67, 40, False), (65, 32, True)])
        armor, draft, applied = (self.points[key] for key in ('armor-picker', 'plasma-draft', 'applied'))
        self.assertEqual((armor['modal'], draft['modal'], applied['modal']), (2, 1, 1))
        self.assertEqual((armor['draft']['armor_id'], draft['draft']['armor_id']), (1, 2))
        self.assertEqual(draft['preview'], {'name': 'PLASMA DEFENSIVE', 'cost_minerals': 40, 'red_quote': True,
                                           'status': 'NEW DESIGN BASED ON OLD'})
        self.assertIsNone(draft['new_design'])
        self.assertEqual(applied['input']['control'], 'done')
        design = self.output['outcome']['new_design']
        self.assertEqual(design, {
            'slot': 68, 'name': 'Plasma Defensive', 'chassis': 1, 'weapon': 1, 'armor': 2, 'reactor': 1,
            'capacity': 0, 'cost': 5, 'abilities': 0, 'obsolete': 0, 'flags': 1, 'prototyped': False,
        })
        reopen, reselected, final = (self.points[key] for key in ('workshop-reopen', 'plasma-reselected', 'final-map'))
        self.assertEqual((reopen['draft']['slot'], reselected['draft']['slot'], final['modal']), (69, 68, 0))
        self.assertIn('5. PLASMA', reopen['visible_roster'])
        self.assertEqual((applied['new_design'], reopen['new_design'], reselected['new_design'], final['new_design']),
                         (design, design, design, design))
        self.assertTrue(self.points['loaded-map']['visible_founding_advice'])
        self.assertFalse(final['visible_founding_advice'])

    def test_full_actor_world_and_registry_delta(self):
        points = [point for point in self.points.values() if 'world' in point]
        self.assertEqual([point['id'] for point in points], ['loaded-map', 'applied', 'workshop-done', 'final-map'])
        baseline = points[0]['world']
        for point in points:
            world = point['world']
            for key in ('native', 'queues', 'selection', 'tiles', 'entity_locations'):
                self.assertEqual(world[key], baseline[key], (point['id'], key))
            self.assertFalse(any(row['owner'] == 1 for row in world['queues']))
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertEqual(set(world['diplomacy']['relationships']), {f'player:{owner}' for owner in range(1, 8)})
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']])
                                  for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile'])
                                  for row in world['entity_locations'][group]])
        expected_count = baseline['prototypes']['count'] + 1
        self.assertTrue(all(point['world']['prototypes']['count'] == expected_count for point in points[1:]))
        self.assertTrue(all(point['world']['prototypes'] == points[1]['world']['prototypes'] for point in points[1:]))
        self.assertEqual(len({tuple(sorted(point['all_faction_energy'].items())) for point in self.points.values()}), 1)
        self.assertEqual(set(points[0]['all_faction_energy']), {f'player:{owner}' for owner in range(1, 8)})

    def test_measured_workshop_and_map_controls_are_indexed(self):
        entries = [row for row in locations(ROOT, ('rectangle', 'point')) if row['case'] == self.case['id']]
        self.assertTrue(entries)
        for row in entries:
            self.assertNotEqual(row['space'], UNSPECIFIED, row['pointer'])
            if row['space'] == VIEWPORT_SPACE:
                self.assertEqual(row['viewport_size'], [1024, 768], row['pointer'])
        controls = {(row['checkpoint'], row['label'], tuple(row['bounds'])) for row in entries if row['kind'] == 'rectangle'}
        for expected in (
                ('loaded-map', 'CLOSE', (327, 725, 624, 745)),
                ('workshop-open', '3. LASER', (171, 706, 241, 756)),
                ('armor-picker', 'PLASMA STEEL', (472, 176, 551, 183)),
                ('plasma-draft', 'APPLY', (243, 489, 348, 509)),
                ('workshop-reopen', '5. PLASMA', (243, 706, 313, 756)),
                ('final-map', 'INDEPENDENT', (15, 670, 83, 679))):
            self.assertIn(expected, controls)
        self.assertTrue(any(row['checkpoint'] == 'final-map' and row['space'] == MAP_TILE and row['point'] == [5, 29]
                            for row in entries))


if __name__ == '__main__':
    unittest.main()
