"""Check the exact original TRACE920 Photon Wall Hovertank authoring route."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, element_metadata, walk_geometry

ROOT = Path(__file__).resolve().parent / 'state_trace'
SLUG = 'workshop-t920-photon-hovertank'
PHASES = ('load-settled', 'workshop', 'recon-tank', 'armor-picker', 'photon-draft', 'photon-focused-picker',
          'photon-picker-dismissed', 'photon-applied', 'workshop-done', 'base-locator', 'locator-oak-selected', 'oak-city',
          'oak-choose-production', 'oak-photon-focused', 'oak-cancelled', 'final-map')


class WorkshopT920PhotonHovertankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(ROOT / f'cases/{SLUG}.json')
        cls.case, = suite['cases']
        cls.archive = read_json(ROOT / f'observations/smacx-gog-2.0-{SLUG}.json')
        cls.output = validate_observations(cls.archive, suite)[cls.case['id']]
        cls.points = {row['id']: row for row in cls.output['trace']}

    def test_exact_load_unlocks_and_measured_tile_difference(self):
        self.assertEqual(self.archive['repeat'], 2)
        executable = self.archive['reference']['executable_sha256']
        self.assertEqual(executable, '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(self.archive['reference']['source_save_sha256'], self.case['input']['save']['sha256'])
        self.assertEqual(self.output['load']['original_file'], 'TRACE920.SAV')
        self.assertEqual(tuple(self.points), PHASES)
        unlocks = self.output['source_unlocks']
        self.assertEqual([(row['native_turn'], row['technology'], row['owner']) for row in unlocks],
                         [(909, 42, 1), (868, 40, 1)])
        self.assertEqual([row['locations']['elements'][1]['bounds'] for row in unlocks],
                         [[257, 474, 336, 488], [257, 474, 348, 488]])
        origin = self.points['load-settled']
        self.assertTrue({40, 42} <= set(origin['world']['native']['players'][0]['owned_tech_ids']))
        compare = origin['primary_comparison']
        self.assertEqual(compare['idle_peer_slot'], {'sealed': 2, 'reloaded': 0})
        self.assertTrue(all(compare['matched_scopes'].values()))
        self.assertEqual(compare['tile_field_differences'], [
            {'tile': [3, 1], 'field': 'occupant_slot', 'sealed': 2, 'reloaded': 0}])

    def test_measured_armor_choice_and_native_chassis_retention(self):
        first, draft, reopen, dismissed = (self.points[name] for name in PHASES[3:7])
        recon = self.points['recon-tank']
        old = {'slot': 71, 'chassis_id': 2, 'weapon_id': 1, 'armor_id': 0, 'reactor_id': 2,
               'ability_flags': 0, 'custom_name': ''}
        self.assertEqual(recon['draft'], old)
        self.assertEqual(recon['input'], {'control': 'armor', 'click_viewport_point': [295, 402]})
        self.assertEqual(first['input'], {'control': 'cell-0-4', 'click_viewport_point': [727, 216]})
        self.assertEqual(draft['draft'], {**old, 'slot': 72, 'armor_id': 4})
        self.assertEqual(reopen['draft'], draft['draft'])
        self.assertEqual(reopen['input'], {'control': 'dismiss-armor-picker', 'key': 'Escape'})
        self.assertEqual(dismissed['draft'], draft['draft'])
        self.assertEqual([draft['preview']['roster_highlight'], dismissed['preview']['roster_highlight']], [4, 5])
        self.assertEqual([recon['preview']['cost_minerals'], draft['preview']['cost_minerals']], [24, 40])
        self.assertEqual([recon['preview']['prototype_status'], draft['preview']['prototype_status']],
                         ['PROTOTYPE COMPLETE', 'PROTOTYPE COST: 40!'])
        for point, focus in ((first, 'cell-0-0'), (reopen, 'cell-0-4')):
            entries = {row['id']: row for row in point['locations']['elements']}
            self.assertEqual([row['id'] for row in entries.values() if row.get('selected')], [focus])
            self.assertEqual(point['armor_picker']['cell_count'], 14)
            self.assertEqual(entries['cell-0-4']['bounds'], [675, 172, 780, 263])
            self.assertEqual(entries['cell-0-4-value']['bounds'], [771, 250, 777, 259])
            self.assertEqual(entries['cell-0-4-value']['label'], '5')

    def test_apply_adds_one_design_and_preserves_original_recon_actor(self):
        baseline = self.points['load-settled']
        old = {'slot': 71, 'name': 'Recon Tank', 'chassis': 2, 'weapon': 1, 'armor': 0, 'reactor': 2,
               'capacity': 0, 'cost': 3, 'abilities': 0, 'obsolete': 0, 'flags': 5, 'prototyped': True}
        new = {**old, 'slot': 72, 'name': 'Photon Evasive', 'armor': 4, 'cost': 5, 'flags': 1, 'prototyped': False}
        actor = {'runtime_id': 257, 'owner': 1, 'x': 2, 'y': 38, 'prototype_id': 71, 'prototype_name': 'Recon Tank',
                 'damage': 0, 'order_code': 2, 'movement_spent': 0, 'work': 0, 'home_base_id': 39}
        self.assertEqual(self.output['outcome']['source_design'], old)
        self.assertEqual(self.output['outcome']['applied_design'], new)
        self.assertEqual(self.output['outcome']['existing_recon_tank'], actor)
        self.assertFalse(next(row for row in self.points['photon-applied']['locations']['elements']
                              if row['id'] == 'apply')['visible'])
        self.assertIsNone(self.points['workshop-done']['draft'])
        roster = {row['slot']: row for row in baseline['native_design_registry']}
        original = baseline['world']
        native = original['native']
        delta = self.output['outcome']['oak_doctor_codes_on_city_open']
        self.assertEqual(delta, {'before': [3, 1, 3, 1], 'after': [3, 1, 1, 1]})
        for point in self.output['trace']:
            phase = point['id']
            if phase == 'photon-applied':
                roster[72] = new
            if phase == 'oak-city':
                native = {**native, 'bases': [{**row, 'doctor_codes': delta['after']}
                                               if row['runtime_id'] == 40 else row for row in native['bases']]}
            self.assertEqual(point['native_design_registry'], [roster[slot] for slot in sorted(roster)])
            self.assertEqual(point['all_faction_energy'], baseline['all_faction_energy'])
            world = point['world']
            self.assertEqual(world, {**original, 'native': native, 'prototypes': world['prototypes'],
                                     'diplomacy': {**original['diplomacy'], 'modal': point['modal']}})
            self.assertEqual([row for row in world['native']['units'] if row['prototype_id'] == 71], [actor])
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))

    def test_actual_oak_offers_and_cancel_preserve_both_projects(self):
        picker, focused = (self.points[name] for name in ('oak-choose-production', 'oak-photon-focused'))
        native = picker['production_picker']
        self.assertEqual((native['first'], native['selected'], native['city_slot'], native['visible_cells']), (0, 15, 40, 20))
        self.assertEqual(len(native['options']), 26)
        self.assertEqual(focused['production_picker'], {**native, 'selected': 3})
        self.assertEqual(self.output['outcome']['offers'], [
            {'native_id': 71, 'label': 'Recon Tank', 'details': ['0 turns', '2-1-3*2']},
            {'native_id': 72, 'label': 'Photon Evasive', 'details': ['0 turns', '2-5-3*2']}])
        self.assertEqual(picker['input'], {'control': 'option-3', 'click_viewport_point': [632, 120]})
        self.assertEqual(focused['input'], {'control': 'cancel', 'click_viewport_point': [665, 515]})
        self.assertEqual(self.output['outcome']['oak_after_cancel'], {'base_slot': 40, 'owner': 1, 'tile': [4, 38],
                                                                  'project': -11, 'waiting': [], 'minerals': 42})
        self.assertEqual(self.points['final-map']['capital'], {'base_slot': 39, 'owner': 1, 'tile': [0, 38],
                                                            'project': 71, 'waiting': [], 'minerals': 1})

    def test_viewport_and_native_geometry_remain_independent(self):
        entries = list(walk_geometry(self.output, ('rectangle', 'point')))
        for _, path, _, _, space, _ in entries:
            self.assertNotEqual(space, UNSPECIFIED, path)
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], [1024, 768], path)
        rects = {(phase, label, tuple(bounds)) for kind, _, label, phase, _, bounds in entries if kind == 'rectangle'}
        self.assertIn(('armor-picker', 'PHOTON WALL', (675, 172, 780, 263)), rects)
        self.assertIn(('oak-photon-focused', 'Photon Evasive', (581, 69, 713, 174)), rects)
        points = {(phase, path[-1]): xy for kind, path, _, phase, space, xy in entries
                  if kind == 'point' and space == VIEWPORT_SPACE}
        self.assertEqual(points['load-settled', 'recon_tank_viewport_point'], [528, 312])
        self.assertEqual(points['final-map', 'recon_tank_viewport_point'], [432, 312])
        self.assertTrue(any(kind == 'point' and phase == 'final-map' and space == MAP_TILE and xy == [2, 38]
                            for kind, _, _, phase, space, xy in entries))


if __name__ == '__main__':
    unittest.main()
