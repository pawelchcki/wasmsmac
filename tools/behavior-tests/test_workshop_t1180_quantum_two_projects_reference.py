"""Check both original answers after genuinely preparing two active projects."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry
from test_workshop_t1180_quantum_apply_all_reference import CAPITAL
from test_workshop_t1180_quantum_apply_no_reference import NEW, OAK_QUEUE
from test_workshop_t1180_quantum_draft_cancel_reference import SOURCE, SIZE, bundle, elements

ROOT = Path(__file__).parent / 'state_trace'
STEM = 'workshop-t1180-quantum-two-projects'
SINGLE = 'workshop-t1180-quantum-apply-all'
ANSWERS = ('default-yes', 'yes-to-all')
CAPITAL_PREFIX = ('loaded-map', 'capital-base-control', 'capital-picker', 'capital-picker-page-1', 'capital-picker-page-2',
                  'capital-trance-focused', 'capital-trance-queued', 'two-project-map')
COMMON = CAPITAL_PREFIX + ('workshop-default-draft', 'fission-trance', 'fission-picker', 'quantum-working-draft',
                           'production-offer-default')
FINAL = 'production-answer-confirmed'
TWO = [{**CAPITAL, 'project': 72}, OAK_QUEUE]


class WorkshopT1180QuantumTwoProjectsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(ROOT / 'cases' / f'{STEM}.json')
        cls.archive = read_json(ROOT / 'observations' / f'smacx-gog-2.0-{STEM}.json')
        cases = validate_observations(cls.archive, suite)
        cls.specs = [row['input'] for row in suite['cases']]
        cls.outputs = {answer: cases[f'{STEM}-{answer}'] for answer in ANSWERS}
        cls.rows = {answer: {row['id']: row for row in output['trace']} for answer, output in cls.outputs.items()}

    def test_exact_fresh_roles_and_protected_original_save(self):
        _, single_archive, single, digest = bundle(SINGLE)
        self.assertEqual(self.archive['repeat'], 2)
        for field in ('source_save_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(self.archive['reference'][field], single_archive['reference'][field])
        for answer, spec in zip(ANSWERS, self.specs, strict=True):
            self.assertEqual((spec['source_save_sha256'], spec['single_project_archive_sha256']), (SOURCE, digest))
            self.assertEqual((spec['production_answer'], spec['ordinary_turn_advances'], spec['owned_matching_active_projects']),
                             (answer, 0, 2))
            output, rows = self.outputs[answer], self.rows[answer]
            self.assertEqual((output['load'], output['isolation']), (single['load'], single['isolation']))
            extra = ('production-offer-yes-all-focused',) if answer == 'yes-to-all' else ()
            self.assertEqual(tuple(rows), COMMON + extra + (FINAL,))
            self.assertEqual(rows['loaded-map']['native_world_sha256'], single['trace'][0]['native_world_sha256'])

    def test_genuine_capital_picker_scrolls_focus_and_sets_only_second_active_project(self):
        for rows in self.rows.values():
            for name, first, selected in (('capital-picker', 10, 25), ('capital-picker-page-1', 5, 25),
                                          ('capital-picker-page-2', 0, 25), ('capital-trance-focused', 0, 1)):
                row = rows[name]
                native = row['capital_picker']
                self.assertEqual((native['first'], native['selected'], native['visible']), (first, selected, 20))
                self.assertEqual(len(native['options']), 27)
                self.assertEqual(native['options'][1], {'id': 72, 'label': 'Trance Scout Infantry',
                                                        'details': ['-No Minerals-', '1-1t-1']})
                self.assertEqual(row['city_queues'], [CAPITAL, OAK_QUEUE])
            asked = elements(rows['capital-trance-focused'])
            self.assertEqual(asked['option-1']['bounds'], [311, 69, 443, 174])
            self.assertTrue(asked['option-1']['selected'])
            self.assertEqual(asked['focus-outline']['bounds'], [312, 70, 442, 173])
            self.assertEqual(rows['capital-trance-queued']['painted_project'], 'Trance Scout Infantry')
            self.assertEqual(rows['capital-base-control']['painted_project'], 'Stockpile Energy')
            self.assertEqual(rows['capital-trance-queued']['city_queues'], TWO)
            self.assertEqual(rows['two-project-map']['city_queues'], TWO)
            before = {rows[phase]['native_world_sha256'] for phase in CAPITAL_PREFIX[:6]}
            after = {rows[phase]['native_world_sha256'] for phase in CAPITAL_PREFIX[-2:]}
            self.assertEqual((len(before), len(after), before & after), (1, 1, set()))

    def test_both_original_answers_switch_both_current_projects_with_same_terminal_state(self):
        defaults, all_rows = (self.rows[answer] for answer in ANSWERS)
        for phase in COMMON:
            self.assertEqual({key: value for key, value in defaults[phase].items() if key != 'input'},
                             {key: value for key, value in all_rows[phase].items() if key != 'input'})
        self.assertEqual(defaults[FINAL], all_rows[FINAL])
        for answer, output in self.outputs.items():
            rows = self.rows[answer]
            self.assertEqual(output['matching_owned_active_projects_before_answer'], TWO)
            self.assertEqual(rows['production-offer-default']['city_queues'], TWO)
            self.assertEqual(rows[FINAL]['city_queues'], [{**q, 'project': 74} for q in TWO])
            self.assertEqual(rows[FINAL]['observed_trance_designs'], rows['production-offer-default']['observed_trance_designs'])
            self.assertEqual(rows[FINAL]['observed_trance_designs'][1], NEW)
            first = rows['loaded-map']
            for row in rows.values():
                self.assertEqual((row['native_turn'], row['all_faction_energy'], row['faction_vehicle_counts']),
                                 (1181, first['all_faction_energy'], first['faction_vehicle_counts']))
                self.assertEqual(sum(row['faction_vehicle_counts'].values()), 2048)
                self.assertEqual(sorted(row['faction_vehicle_counts']), [f'player:{i}' for i in range(1, 8)])
        self.assertEqual(self.outputs['default-yes']['registered_recipes_final'], self.outputs['yes-to-all']['registered_recipes_final'])
        focused = all_rows['production-offer-yes-all-focused']
        self.assertEqual(focused['native_world_sha256'], all_rows['production-offer-default']['native_world_sha256'])
        self.assertEqual({key for key, value in elements(focused).items() if value.get('selected')}, {'yes-all'})

    def test_scoped_physical_inputs_are_indexed_at_each_original_checkpoint(self):
        shared = [('capital-map-tile', [528, 312]), ('change', [187, 724]), ('scroll-up', [876, 99]),
                  ('scroll-up', [877, 96]), ('option-1', [377, 121]), ('ok', [561, 515]), ('close-city', [648, 524]),
                  ('roster-2', [206, 731]), ('reactor', [727, 217]), ('reactor-3', [511, 217]), ('apply', [295, 499])]
        for answer, output in self.outputs.items():
            inputs = list(trace_input_clicks(output))
            tail = [('yes-all', [225, 430])] if answer == 'yes-to-all' else []
            self.assertEqual([(label, xy) for _, _, label, _, _, xy in inputs], shared + tail + [('ok', [511, 460])])
            for _, path, _, _, space, _ in [*inputs, *walk_geometry(output, ('rectangle', 'point'))]:
                if space == VIEWPORT_SPACE:
                    self.assertEqual(element_metadata(output, path, space)['viewport_size'], SIZE, path)


    def test_paired_original_pointer_locations_and_capital_native_target(self):
        relative = Path('state_trace/observations') / f'smacx-gog-2.0-{STEM}.json'
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            destination = root / relative
            destination.parent.mkdir(parents=True)
            copyfile(ROOT.parent / relative, destination)
            rows = list(locations(root, ('rectangle', 'point')))
        coordinates = {row['pointer']: row for row in rows}
        clicks = [row for row in rows if row['kind'] == 'point' and
                  row['space'] == VIEWPORT_SPACE and row['pointer'].endswith('/click_viewport_point')]
        for answer, count in zip(ANSWERS, (15, 16), strict=True):
            recorded = [row for row in clicks if row['case'].endswith(answer)]
            self.assertEqual(len(recorded), count)
            map_click, = [row for row in recorded if row['control_id'] == 'capital-map-tile']
            self.assertEqual(coordinates[map_click['target_tile_pointer']]['point'], [0, 38])
            self.assertEqual(coordinates[map_click['target_canvas_pointer']]['point'], map_click['point'])
            for original in recorded:
                if original is map_click:
                    continue
                x, y = original['point']
                x0, y0, x1, y1 = coordinates[original['control_pointer']]['bounds']
                self.assertTrue(x0 <= x < x1 and y0 <= y < y1, original)


if __name__ == '__main__':
    unittest.main()
