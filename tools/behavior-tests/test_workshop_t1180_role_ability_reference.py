"""Check the original Former's native recipe and ability picker role boundary."""

import unittest

from original_locations import VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry
from test_workshop_t1180_quantum_draft_cancel_reference import ROOT, SIZE, SOURCE, bundle, elements


STEM = 'workshop-t1180-role-ability'
BASE = 'workshop-t1180-named-reactor'
PHASES = ('loaded-map', 'workshop-opened', 'registered-former', 'former-ability-picker', 'former-picker-cancelled',
          'former-equipment-picker', 'changed-equipment', 'changed-ability-picker', 'changed-ability-picker-scroll-1',
          'changed-ability-picker-scroll-2', 'changed-picker-cancelled', 'changed-equipment-picker', 'former-equipment-restored',
          'former-ability-picker-reopened', 'fungicide-focused', 'fungicide-restored', 'cancelled-map', 'workshop-reopened',
          'registered-former-reopened')


class WorkshopT1180RoleAbilityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, _ = bundle(STEM)
        cls.rows = {row['id']: row for row in cls.output['trace']}

    def test_exact_fresh_protected_world_and_design_selection(self):
        _, baseline, original, digest = bundle(BASE)
        self.assertEqual(self.archive['repeat'], 2)
        for field in ('source_save_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(self.archive['reference'][field], baseline['reference'][field])
        spec = self.case['input']
        self.assertEqual((spec['source_save_sha256'], spec['base_archive_sha256']), (SOURCE, digest))
        self.assertEqual((spec['ordinary_turn_advances'], spec['workshop_commits']), (0, 0))
        self.assertEqual(self.output['load'], original['load'])
        self.assertEqual(self.output['isolation'], original['isolation'])
        self.assertEqual(tuple(self.rows), PHASES)
        self.assertEqual(self.rows['loaded-map'], original['trace'][0])
        roster = self.rows['workshop-opened']
        self.assertEqual(elements(roster)['roster-1']['label'], '6. FUNGICIDA')
        self.assertEqual(elements(roster)['roster-1']['bounds'], [99, 706, 169, 756])
        self.assertEqual(roster['input']['click_viewport_point'], [134, 731])
        installed = self.rows['registered-former']
        self.assertEqual(installed['draft'], {'slot': 69, 'chassis_id': 1, 'weapon_id': 18, 'armor_id': 0,
                                              'reactor_id': 3, 'ability_flags': 8192, 'custom_name': ''})
        self.assertEqual(installed['preview'], {'name': 'FUNGICIDAL QUANTUM FORMERS', 'cost_minerals': 48,
                                                'prototype_text': 'PROTOTYPE COMPLETE'})
        self.assertEqual(self.output['registered_former']['flags'], 133)
        self.assertEqual(self.output['selected_registered_flags'], 5)

    def test_picker_default_is_distinct_from_the_installed_native_ability(self):
        installed, first = (self.rows[name] for name in ('registered-former', 'former-ability-picker'))
        self.assertEqual(first['draft'], installed['draft'])
        self.assertEqual(first['draft']['ability_flags'], 8192)
        self.assertEqual(len(first['ability_options']), 8)
        self.assertEqual([row['label'] for row in first['ability_options'] if row['selected']], ['NO SPECIAL ABILITY'])
        fungicide, = (row for row in first['ability_options'] if row['label'].startswith('FUNGICIDE TANKS'))
        self.assertEqual(fungicide, {'id': 'option-6', 'label': 'FUNGICIDE TANKS: CLEAR FUNGUS AT DOUBLE SPEED',
                                     'selected': False, 'cost': 'COST: 1'})
        self.assertEqual(elements(first)[fungicide['id']]['bounds'], [211, 422, 811, 438])
        self.assertEqual(elements(first)['dialog']['bounds'], [199, 268, 825, 502])
        self.assertEqual(first['input']['control'], 'cancel')
        self.assertEqual(self.rows['former-picker-cancelled']['draft'], installed['draft'])

    def test_measured_clicks_and_geometry_have_the_physical_original_viewport(self):
        self.assertIn(('roster-1', [134, 731]), [(label, point) for _, _, label, _, _, point in trace_input_clicks(self.output)])
        for _, path, _, _, space, _ in [*trace_input_clicks(self.output), *walk_geometry(self.output, ('rectangle', 'point'))]:
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], SIZE, path)

    def test_selecting_the_original_laser_clears_the_former_ability_on_the_same_chassis(self):
        picker, former, laser = (self.rows[name] for name in ('former-equipment-picker', 'registered-former', 'changed-equipment'))
        self.assertEqual((self.output['changed_equipment'], self.output['changed_equipment_id']), ('LASER', 1))
        self.assertEqual(picker['draft'], former['draft'])
        self.assertEqual(laser['draft'], {**former['draft'], 'slot': 74, 'weapon_id': 1, 'ability_flags': 0})
        self.assertEqual(elements(picker)['cell-0-1']['label'], 'LASER')
        self.assertEqual(elements(picker)['cell-0-1']['bounds'], [351, 172, 456, 263])
        self.assertEqual(picker['input']['click_viewport_point'], [403, 217])
        self.assertEqual(elements(laser)['ability-1-name']['label'], 'NONE')
        self.assertEqual(laser['preview']['cost_minerals'], 40)

    def test_scrolling_verifies_the_observed_extent_of_the_laser_ability_list(self):
        first, next_page, tail = (self.rows[name] for name in ('changed-ability-picker', 'changed-ability-picker-scroll-1',
                                                            'changed-ability-picker-scroll-2'))
        names = [[option['label'] for option in row['ability_options']] for row in (first, next_page, tail)]
        self.assertEqual([len(page) for page in names], [12, 12, 11])
        self.assertEqual(names[1][:-1], names[0][1:])
        self.assertEqual(names[2], names[1][1:])
        self.assertTrue(names[1][-1].startswith('NON-LETHAL METHODS'))
        self.assertEqual(self.output['observed_laser_ability_labels'], names[0] + names[1][-1:])
        self.assertFalse(any(label.startswith('FUNGICIDE TANKS') for label in self.output['observed_laser_ability_labels']))
        self.assertEqual(first['draft'], next_page['draft'])
        self.assertEqual(next_page['draft'], tail['draft'])
        self.assertEqual(elements(first)['dialog']['bounds'], [189, 230, 835, 540])
        self.assertTrue(tail['empty_last_row_visible'])
        self.assertEqual(elements(tail)['empty-row']['bounds'], [205, 479, 800, 495])
        self.assertEqual([elements(row)['scroll-thumb']['bounds'] for row in (first, next_page, tail)],
                         [[802, 292, 820, 309], [802, 305, 820, 322], [802, 319, 820, 336]])
        self.assertEqual([row['input']['control'] for row in (first, next_page, tail)],
                         ['scroll-down', 'scroll-down', 'cancel'])

    def test_returning_to_the_tool_makes_fungicide_available_before_actual_ok(self):
        equipment, former, ability, focused, restored = (self.rows[name] for name in PHASES[11:16])
        self.assertEqual(elements(equipment)['cell-3-3']['label'], 'TERRAFORMING UNIT')
        self.assertEqual(elements(equipment)['cell-3-3']['bounds'], [567, 454, 672, 544])
        self.assertTrue(elements(equipment)['cell-3-3']['clipped'])
        self.assertEqual(equipment['input']['click_viewport_point'], [619, 499])
        self.assertEqual(former['draft'], {**equipment['draft'], 'weapon_id': 18})
        self.assertEqual(former['draft'], ability['draft'])
        self.assertEqual(ability['draft'], focused['draft'])
        self.assertEqual(former['preview']['name'], 'QUANTUM FORMERS')
        self.assertEqual(former['preview']['cost_minerals'], 40)
        self.assertFalse(elements(ability)['option-6']['selected'])
        self.assertTrue(elements(focused)['option-6']['selected'])
        self.assertEqual(elements(focused)['ok']['bounds'], [211, 472, 508, 492])
        self.assertEqual(focused['input']['click_viewport_point'], [359, 482])
        self.assertEqual(restored['draft'], {**focused['draft'], 'ability_flags': 8192})
        self.assertEqual(restored['preview'], self.rows['registered-former']['preview'])
        self.assertEqual(elements(restored)['ability-1-name']['bounds'], [686, 322, 765, 331])

    def test_cancel_reopens_the_original_design_and_preserves_every_factions_observed_world(self):
        before, restored, away, reopened = (self.rows[name] for name in ('registered-former', 'fungicide-restored',
                                                                         'cancelled-map', 'registered-former-reopened'))
        self.assertEqual((restored['draft']['slot'], before['draft']['slot']), (74, 69))
        self.assertEqual((away['modal'], away['draft']), (0, None))
        self.assertEqual(reopened['draft'], before['draft'])
        self.assertEqual(reopened['preview'], before['preview'])
        self.assertTrue(elements(reopened)['roster-1']['selected'])
        first = self.rows['loaded-map']
        initial = first['native_world_sha256']
        selected = before['native_world_sha256']
        self.assertNotEqual(initial, selected)
        self.assertEqual([row['native_world_sha256'] for row in self.rows.values()], [initial] * 2 + [selected] * 17)
        for row in self.rows.values():
            self.assertEqual(sorted(row['faction_vehicle_counts']), [f'player:{i}' for i in range(1, 8)])
            self.assertEqual(sum(row['faction_vehicle_counts'].values()), 2048)
            self.assertEqual((row['city_queues'], row['all_faction_energy'], row['faction_vehicle_counts']),
                             (first['city_queues'], first['all_faction_energy'], first['faction_vehicle_counts']))

    def test_public_locations_link_all_original_role_and_load_clicks(self):
        rows = [r for r in locations(ROOT.parent, ('point', 'rectangle')) if r['case'] == STEM]
        rectangles = {r['pointer']: r for r in rows if r['kind'] == 'rectangle'}
        clicks = [r for r in rows if r['kind'] == 'point' and 'control_id' in r]
        self.assertEqual(len(clicks), len({r['pointer'] for r in clicks}))
        self.assertEqual(len(clicks), 19)
        self.assertEqual([r['point'] for r in clicks if '/load/' in r['pointer']], [[425, 216], [438, 512], [357, 469]])
        for click in clicks:
            self.assertEqual((click['space'], click['viewport_size'], click['repeat']), (VIEWPORT_SPACE, SIZE, 2))
            control = rectangles[click['control_pointer']]
            self.assertEqual(click['checkpoint'], control['checkpoint'])
            x, y = click['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
