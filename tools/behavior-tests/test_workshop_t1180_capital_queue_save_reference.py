"""Check original protected Save and fresh Load of an ordered full production queue."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry
from test_workshop_t1180_capital_queue_capacity_reference import BOUNDARY, FULL
from test_workshop_t1180_quantum_apply_no_reference import OAK_QUEUE
from test_workshop_t1180_quantum_draft_cancel_reference import SOURCE, SIZE, elements
from test_workshop_t1180_quantum_waiting_project_reference import SCOUT

ROOT = Path(__file__).parent / 'state_trace'
STEM = 'workshop-t1180-capital-queue-save'
MIDDLE = 'workshop-t1180-capital-queue-middle'
FULL_CITY = 'capital-full-queue-confirmed'
SAVED = ('map-before-save', 'save-open', 'save-typed', 'save-returned-map')
LOAD = ('fresh-load-open', 'fresh-load-selected', 'fresh-load-summary')
LOADED = ('fresh-load-returned-map', 'fresh-load-capital', 'fresh-load-queue-row-4', 'fresh-load-queue-closed',
          'fresh-load-final-map')


class WorkshopT1180CapitalQueueSaveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(ROOT / 'cases' / f'{STEM}.json')
        cls.archive = read_json(ROOT / 'observations' / f'smacx-gog-2.0-{STEM}.json')
        cls.output = validate_observations(cls.archive, suite)[STEM]
        cls.spec = suite['cases'][0]['input']
        cls.rows = {row['id']: row for row in cls.output['trace']}

    def test_exact_fresh_protected_source_and_measured_full_queue_prefix(self):
        path = ROOT / 'observations' / f'smacx-gog-2.0-{MIDDLE}.json'
        previous_archive = read_json(path)
        references = validate_observations(previous_archive, read_json(ROOT / 'cases' / f'{MIDDLE}.json'))
        previous = references[self.spec['full_confirm_case']]
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual((self.spec['source_save_sha256'], self.spec['full_confirm_archive_sha256']),
                         (SOURCE, sha256(path.read_bytes()).hexdigest()))
        self.assertEqual((self.spec['ordinary_turn_advances'], self.spec['workshop_applies']), (0, 0))
        for field in ('source_save_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(self.archive['reference'][field], previous_archive['reference'][field])
        self.assertEqual((self.output['source_load'], self.output['source_isolation']), (previous['load'], previous['isolation']))
        self.assertEqual((self.output['replayed_prefix'], self.output['replayed_capacity_checkpoints']),
                         (previous['replayed_prefix'], previous['replayed_capacity_checkpoints']))
        self.assertEqual(tuple(self.rows), (BOUNDARY, FULL_CITY, *SAVED, *LOAD, *LOADED))
        self.assertEqual(self.rows[BOUNDARY], previous['trace'][0])
        self.assertEqual({key: value for key, value in self.rows[FULL_CITY].items() if key != 'input'},
                         {key: value for key, value in previous['trace'][1].items() if key != 'input'})

    def test_native_save_and_fresh_load_restore_the_full_original_world(self):
        self.assertTrue(self.output['fresh_original_process'])
        self.assertTrue(self.output['fresh_source_read_only'])
        self.assertEqual(self.output['file'], {'name': 'QUEUE8.SAV', 'byte_count': 333600, 'same_bytes_in_fresh_original': True})
        expected = self.rows[BOUNDARY]
        states = [self.rows[name] for name in (BOUNDARY, FULL_CITY, *SAVED, *LOADED)]
        for row in states:
            self.assertEqual(row['city_queues'], [{**SCOUT, 'waiting': FULL}, OAK_QUEUE])
            self.assertEqual((row['native_turn'], row['native_world_sha256'], row['all_faction_energy'], row['faction_vehicle_counts']),
                             (1181, expected['native_world_sha256'], expected['all_faction_energy'], expected['faction_vehicle_counts']))
            self.assertEqual(sum(row['faction_vehicle_counts'].values()), 2048)
        self.assertEqual([self.rows[name]['native_turn'] for name in LOAD], [1, 1, 1181])
        map_context = {'mode': 0, 'selected_native_slot': -1}
        for name in (SAVED[0], SAVED[-1], LOADED[0], LOADED[-1]):
            self.assertEqual(self.rows[name]['native_map_cursor'], map_context)

    def test_original_file_selectors_summary_and_physical_cursor(self):
        opened, typed = (self.rows[name] for name in SAVED[1:3])
        self.assertEqual(opened['filename_paint'], 'TRACE3281.SAV')
        self.assertEqual(typed['filename_paint'], r'Z:\tmp\q\QUEUE8.SAV')
        self.assertEqual(typed['typed_glyph_mask_sha256'], 'a256c78d788ac1cb4e81de90bb61cd1bfd52a1f1224f74fcdf8b8af2dd8c76a2')
        self.assertEqual(elements(opened)['save-selection']['bounds'], [366, 479, 463, 493])
        self.assertEqual(elements(typed)['save-filename']['bounds'], [362, 476, 662, 496])
        self.assertEqual(elements(typed)['save-filename-ink']['bounds'], [366, 482, 488, 493])
        selected = self.rows[LOAD[1]]
        self.assertEqual(selected['file_glyph_mask_sha256'], 'ae639031dd34ca21897bb65067d922d78c716577b0dce54825f8730a75fb273d')
        self.assertEqual(elements(selected)['file-row']['bounds'], [359, 208, 664, 224])
        self.assertEqual(elements(selected)['input-field-text']['bounds'], [367, 482, 441, 493])
        self.assertEqual(elements(self.rows[LOAD[2]])['mission-year']['label'], 'MISSION YEAR 3281')
        self.assertEqual([self.rows[name]['system_cursor_viewport_point'] for name in SAVED],
                         [[648, 524], [648, 524], [648, 524], [437, 512]])
        self.assertEqual([self.rows[name]['system_cursor_viewport_point'] for name in (*LOAD, LOADED[0])],
                         [[365, 735], [425, 216], [438, 512], [357, 469]])
        self.assertEqual(self.output['fresh_load_pointer'], {'viewport_size': SIZE, 'before_load_viewport_point': [365, 735],
                                                            'after_summary_viewport_point': [357, 469]})

    def test_fresh_middle_row_focus_and_measured_clicks_leave_restored_queue_intact(self):
        row = self.rows['fresh-load-queue-row-4']
        self.assertEqual((row['waiting_focused_slot'], row['selected_card']), (4, 7))
        design = row['native_catalogue']['options'][7]
        self.assertEqual((design['id'], design['label']), (5, 'Supply Crawler'))
        self.assertEqual(elements(row)['waiting-focus']['bounds'], [148, 640, 233, 654])
        for name in LOADED[1:4]:
            geo = elements(self.rows[name])
            self.assertEqual([geo[f'waiting-row-{i}-glyph']['native_id'] for i in range(1, 9)], FULL)
        inputs = list(trace_input_clicks(self.output))
        expected = [('ok', [356, 515]), ('close-city', [648, 524]), ('ok', [437, 512]), ('file-row', [425, 216]),
                    ('ok', [438, 512]), ('ok', [357, 469]), ('capital-map-tile', [528, 312]),
                    ('waiting-row-4-glyph', [180, 647]), ('cancel', [768, 515]), ('close-city', [648, 524])]
        self.assertEqual([(label, xy) for _, _, label, _, _, xy in inputs], expected)
        for _, path, _, _, space, _ in [*inputs, *walk_geometry(self.output, ('rectangle', 'point'))]:
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], SIZE, path)


    def test_public_locations_link_all_original_physical_inputs(self):
        rows = [row for row in locations(ROOT.parent, ('point', 'rectangle')) if row['case'] == STEM]
        locations_by_path = {row['pointer']: row for row in rows}
        clicks = [row for row in rows if row['kind'] == 'point' and 'control_id' in row]
        self.assertEqual(len(clicks), 13)
        self.assertTrue(all(row['repeat'] == 2 and row['viewport_size'] == SIZE for row in clicks))
        source_selectors = [(row['checkpoint'], row['point']) for row in clicks if '/source_load/' in row['pointer']]
        self.assertEqual(source_selectors, [('source-load-selector', [425, 216]), ('source-load-selector', [438, 512]),
                                            ('source-load-summary', [357, 469])])
        for row in clicks:
            self.assertEqual(row['space'], VIEWPORT_SPACE)
            if row['control_id'] == 'capital-map-tile':
                tile = locations_by_path[row['target_tile_pointer']]
                origin = locations_by_path[row['target_canvas_pointer']]
                self.assertEqual((tile['space'], tile['point']), (MAP_TILE, [0, 38]))
                self.assertEqual((origin['space'], origin['point']), (VIEWPORT_SPACE, [528, 312]))
                continue
            control = locations_by_path[row['control_pointer']]
            self.assertEqual((control['checkpoint'], control['space']), (row['checkpoint'], VIEWPORT_SPACE))
            left, top, right, bottom = control['bounds']
            x, y = row['point']
            self.assertTrue(left <= x < right and top <= y < bottom)


if __name__ == '__main__':
    unittest.main()
