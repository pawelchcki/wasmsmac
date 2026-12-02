"""Check the original Former-to-Laser Apply and Oak production order."""

import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry
from test_workshop_t1180_quantum_draft_cancel_reference import ROOT, SIZE, SOURCE, bundle, elements


STEM = 'workshop-t1180-role-apply'
BASE = 'workshop-t1180-role-ability'
PHASES = ('loaded-map', 'workshop-opened', 'registered-former', 'former-ability-picker', 'former-picker-cancelled',
          'former-equipment-picker', 'changed-equipment', 'role-applied', 'role-workshop-done', 'oak-city-before-change',
          'oak-production-picker', 'oak-recon-rover-focused', 'oak-recon-rover-queued', 'role-production-map')


class WorkshopT1180RoleApplyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case, cls.archive, cls.output, _ = bundle(STEM)
        cls.rows = {row['id']: row for row in cls.output['trace']}

    def test_exact_fresh_protected_world_and_working_draft_prefix(self):
        _, baseline, original, digest = bundle(BASE)
        self.assertEqual(self.archive['repeat'], 2)
        for field in ('source_save_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(self.archive['reference'][field], baseline['reference'][field])
        spec = self.case['input']
        self.assertEqual((spec['source_save_sha256'], spec['base_archive_sha256']), (SOURCE, digest))
        self.assertEqual((spec['ordinary_turn_advances'], spec['workshop_commits']), (0, 1))
        self.assertEqual(self.output['load'], original['load'])
        self.assertEqual(self.output['isolation'], original['isolation'])
        self.assertEqual(tuple(self.rows), PHASES)
        for got, prior in zip(self.output['trace'][:7], original['trace'][:7], strict=True):
            self.assertEqual({key: value for key, value in got.items() if key != 'input'},
                             {key: value for key, value in prior.items() if key != 'input'})

    def test_actual_apply_registers_the_same_recipe_without_opening_a_prompt(self):
        draft, applied, closed = (self.rows[name] for name in PHASES[6:9])
        self.assertEqual(draft['input']['control'], 'apply')
        self.assertEqual(draft['input']['click_viewport_point'], [295, 499])
        self.assertEqual((applied['modal'], applied['draft']), (1, draft['draft']))
        self.assertEqual(applied['preview'], {'name': 'RECON ROVER MK2', 'cost_minerals': 40,
                                              'prototype_text': 'PROTOTYPE COMPLETE'})
        self.assertEqual(self.output['registered_design'], {'slot': 74, 'name': 'Recon Rover Mk2', 'chassis': 1,
                         'weapon': 1, 'armor': 0, 'reactor': 3, 'capacity': 0, 'cost': 5, 'abilities': 0,
                         'obsolete': 0, 'flags': 269, 'prototyped': True})
        self.assertNotEqual(applied['native_world_sha256'], draft['native_world_sha256'])
        self.assertEqual(applied['city_queues'], draft['city_queues'])
        self.assertEqual((closed['modal'], closed['draft']), (0, None))

    def test_original_oak_card_focus_precedes_real_queue_change(self):
        before, opened, focused, queued, returned = (self.rows[name] for name in PHASES[9:])
        self.assertEqual(before['city_queues'], opened['city_queues'])
        self.assertEqual(opened['city_queues'], focused['city_queues'])
        card = {'id': 74, 'label': 'Recon Rover Mk2', 'details': ['18 turns', '2-1-2*3']}
        self.assertEqual((self.output['offer_index'], self.output['offer']), (1, card))
        for row, index in ((opened, 2), (focused, 1)):
            picker = row['oak_picker']
            self.assertEqual((picker['city_slot'], picker['first'], len(picker['options']), picker['selected']), (36, 0, 27, index))
            self.assertEqual(picker['options'][1], card)
            self.assertEqual(elements(row)['option-1']['bounds'], [311, 69, 443, 174])
            self.assertEqual(elements(row)['option-1']['selected'], index == 1)
        self.assertEqual((before['city_queues'][1]['project'], queued['city_queues'][1]['project']), (72, 74))
        self.assertEqual(queued['city_queues'][1], {**before['city_queues'][1], 'project': 74})
        self.assertEqual(queued['city_queues'][1]['minerals'], 5)
        self.assertEqual(queued['city_queues'], returned['city_queues'])
        self.assertEqual((before['painted_project'], queued['painted_project']), ('TRANCE SCOUT INFANTRY', 'RECON ROVER MK2'))
        self.assertEqual((before['turn_estimate'], queued['turn_estimate']), (2, 18))
        for city in (before, queued):
            self.assertEqual(city['painted_minerals'], {'intake': 3, 'support': 1, 'net': 2})
        self.assertEqual(elements(returned)['oak-projected-project']['bounds'], [476, 345, 578, 356])

    def test_all_faction_world_guard_and_physical_inputs(self):
        first = self.rows['loaded-map']
        for row in self.rows.values():
            self.assertEqual(row['native_turn'], 1181)
            self.assertEqual(sorted(row['faction_vehicle_counts']), [f'player:{i}' for i in range(1, 8)])
            self.assertEqual(sum(row['faction_vehicle_counts'].values()), 2048)
            self.assertEqual((row['city_queues'][0], row['all_faction_energy'], row['faction_vehicle_counts']),
                             (first['city_queues'][0], first['all_faction_energy'], first['faction_vehicle_counts']))
        clicks = list(trace_input_clicks(self.output))
        self.assertIn(('oak-map-tile', [720, 312]), [(label, point) for _, _, label, _, _, point in clicks])
        for _, path, _, _, space, _ in [*clicks, *walk_geometry(self.output, ('rectangle', 'point'))]:
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], SIZE, path)

    def test_public_locations_link_all_original_apply_and_production_clicks(self):
        rows = [r for r in locations(ROOT.parent, ('point', 'rectangle')) if r['case'] == STEM]
        clicks = [r for r in rows if r['kind'] == 'point' and 'control_id' in r]
        self.assertEqual(len(clicks), len({r['pointer'] for r in clicks}))
        self.assertEqual(len(clicks), 15)
        self.assertEqual([r['point'] for r in clicks if '/load/' in r['pointer']], [[425, 216], [438, 512], [357, 469]])
        indexed = {r['pointer']: r for r in rows}
        city, = (r for r in clicks if r['control_id'] == 'oak-map-tile')
        target = indexed[city['target_tile_pointer']]
        projected = indexed[city['target_canvas_pointer']]
        self.assertEqual((city['point'], projected['point']), ([720, 312], [720, 312]))
        self.assertEqual((target['space'], target['point']), (MAP_TILE, [4, 38]))
        for click in clicks:
            self.assertEqual((click['space'], click['viewport_size'], click['repeat']), (VIEWPORT_SPACE, SIZE, 2))
            if click is city:
                continue
            control = indexed[click['control_pointer']]
            self.assertEqual(click['checkpoint'], control['checkpoint'])
            x, y = click['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
