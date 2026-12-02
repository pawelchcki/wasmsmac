"""Check eight original waiting entries, a physically enabled extra Insert and Cancel."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, element_metadata, trace_input_clicks, walk_geometry
from test_workshop_t1180_quantum_apply_no_reference import OAK_QUEUE
from test_workshop_t1180_quantum_draft_cancel_reference import SOURCE, SIZE, elements
from test_workshop_t1180_quantum_waiting_project_reference import SCOUT

ROOT = Path(__file__).parent / 'state_trace'
STEM = 'workshop-t1180-capital-queue-capacity'
CANCEL = 'workshop-t1180-capital-queue-cancel'
WAITING = 'workshop-t1180-quantum-waiting-project'
ORDER = [0, 6, 5, 73, 127, 66, 69]
FULL = [72, *ORDER]
FIRST = 'capacity-first-empty-row'
BOUNDARY = 'capacity-insert-69'
EXTRA = 'capacity-extra-card-focused'
AFTER = 'capacity-after-extra-insert'
CLOSED = 'capacity-after-cancel'
RETURNED = 'capacity-returned-map'


class WorkshopT1180CapitalQueueCapacityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(ROOT / 'cases' / f'{STEM}.json')
        cls.archive = read_json(ROOT / 'observations' / f'smacx-gog-2.0-{STEM}.json')
        cls.output = validate_observations(cls.archive, suite)[STEM]
        cls.spec = suite['cases'][0]['input']
        cls.rows = {row['id']: row for row in cls.output['trace']}

    def test_exact_fresh_protected_source_and_original_waiting_prefix(self):
        waiting_suite = read_json(ROOT / 'cases' / f'{WAITING}.json')
        waiting_archive = read_json(ROOT / 'observations' / f'smacx-gog-2.0-{WAITING}.json')
        reference = validate_observations(waiting_archive, waiting_suite)[self.spec['waiting_prefix_case']]
        cancel = ROOT / 'observations' / f'smacx-gog-2.0-{CANCEL}.json'
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual((self.spec['source_save_sha256'], self.spec['cancel_archive_sha256']),
                         (SOURCE, sha256(cancel.read_bytes()).hexdigest()))
        self.assertEqual((self.spec['ordinary_turn_advances'], self.spec['workshop_applies']), (0, 0))
        for field in ('source_save_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(self.archive['reference'][field], waiting_archive['reference'][field])
        self.assertEqual((self.output['load'], self.output['isolation']), (reference['load'], reference['isolation']))
        end = next(i for i, row in enumerate(reference['trace']) if row['id'] == 'waiting-project-map')
        self.assertEqual(self.output['replayed_prefix'], [row['id'] for row in reference['trace'][:end + 1]])
        self.assertEqual({key: value for key, value in self.rows['waiting-project-map'].items() if key != 'input'},
                         {key: value for key, value in reference['trace'][end].items() if key != 'input'})

    def test_each_actual_insert_appends_and_advances_empty_row_focus_until_full(self):
        self.assertEqual(self.output['successful_insertions'], ORDER)
        self.assertEqual([option['id'] for option in self.spec['insert_order']], ORDER)
        preceding = self.rows[FIRST]
        for index, option in enumerate(self.spec['insert_order'], 2):
            design = option['id']
            focused = self.rows[f'capacity-card-{design}-focused']
            inserted = self.rows[f'capacity-insert-{design}']
            card = focused['native_catalogue']['options'][focused['selected_card']]
            self.assertEqual((card['id'], card['label']), (design, option['label']))
            self.assertEqual((focused['waiting_focused_slot'], focused['city_queues'][0]['waiting']), (index, FULL[:index - 1]))
            self.assertEqual(focused['native_world_sha256'], preceding['native_world_sha256'])
            self.assertEqual(inserted['city_queues'][0]['waiting'], FULL[:index])
            self.assertEqual(inserted['waiting_focused_slot'], index + 1 if index < len(FULL) else None)
            self.assertNotEqual(inserted['native_world_sha256'], focused['native_world_sha256'])
            self.assertEqual(focused['input']['control'], 'insert')
            self.assertTrue(focused['footer']['insert']['matches_previously_used_face'])
            preceding = inserted

    def test_extra_visibly_supported_insert_preserves_full_list_and_cancel_restores_whole_world(self):
        full, extra, after, cancelled, game_map = (self.rows[name] for name in (BOUNDARY, EXTRA, AFTER, CLOSED, RETURNED))
        boundary = self.output['capacity_boundary']
        self.assertEqual((boundary['checkpoint'], boundary['waiting_order'], boundary['visible_rows'],
                          self.spec['observed_capacity']), (BOUNDARY, FULL, 8, 8))
        self.assertEqual(boundary['extra_insert'], {'candidate_design': 68, 'waiting_order': FULL, 'native_count': 8})
        self.assertEqual(boundary['after_cancel'], {'waiting_order': [72], 'restored_initial_scope': True})
        self.assertEqual(full['native_world_sha256'], extra['native_world_sha256'])
        self.assertEqual(full['native_world_sha256'], after['native_world_sha256'])
        self.assertEqual(self.rows[FIRST]['native_world_sha256'], cancelled['native_world_sha256'])
        self.assertEqual(cancelled['native_world_sha256'], game_map['native_world_sha256'])
        self.assertNotEqual(full['native_world_sha256'], game_map['native_world_sha256'])
        self.assertEqual((full['selected_card'], extra['selected_card'], after['selected_card']), (6, 8, 8))
        for row in (full, extra, after):
            geo = elements(row)
            self.assertIsNone(row['waiting_focused_slot'])
            self.assertNotIn('waiting-focus', geo)
            self.assertEqual([geo[f'waiting-row-{i}-glyph']['native_id'] for i in range(1, 9)], FULL)
        for row in (cancelled, game_map):
            self.assertEqual(row['city_queues'], [{**SCOUT, 'waiting': [72]}, OAK_QUEUE])
        first = self.rows[FIRST]
        for row in self.rows.values():
            self.assertEqual(row['city_queues'][0], {**SCOUT, 'waiting': row['city_queues'][0]['waiting']})
            self.assertEqual(row['city_queues'][1], OAK_QUEUE)
            self.assertEqual((row['native_turn'], row['all_faction_energy'], row['faction_vehicle_counts']),
                             (1181, first['all_faction_energy'], first['faction_vehicle_counts']))
            self.assertEqual(sum(row['faction_vehicle_counts'].values()), 2048)

    def test_original_extra_click_uses_same_actual_insert_face_and_measured_viewport(self):
        extra, after = self.rows[EXTRA], self.rows[AFTER]
        self.assertEqual(extra['footer']['insert']['face_sha256'], self.rows['capacity-card-0-focused']['footer']['insert']['face_sha256'])
        self.assertNotEqual(self.rows[BOUNDARY]['footer']['insert']['face_sha256'], extra['footer']['insert']['face_sha256'])
        self.assertTrue(extra['footer']['insert']['native_visible'])
        self.assertTrue(extra['footer']['insert']['matches_previously_used_face'])
        self.assertEqual(extra['footer']['insert']['bounds'], [512, 505, 612, 525])
        self.assertEqual(elements(extra)['insert']['bounds'], [512, 505, 612, 525])
        self.assertEqual(elements(after)['cancel']['bounds'], [718, 505, 818, 525])
        inputs = list(trace_input_clicks(self.output))
        clicks = [(label, xy) for _, _, label, _, _, xy in inputs]
        self.assertEqual(clicks.count(('insert', [562, 515])), 8)
        self.assertEqual(clicks[-4:], [('option-8', [647, 229]), ('insert', [562, 515]),
                                       ('cancel', [768, 515]), ('close-city', [648, 524])])
        for _, path, _, _, space, _ in [*inputs, *walk_geometry(self.output, ('rectangle', 'point'))]:
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], SIZE, path)


if __name__ == '__main__':
    unittest.main()
