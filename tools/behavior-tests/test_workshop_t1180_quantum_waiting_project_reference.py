"""Check both real original answers with an active and a waiting use of Fission Trance."""

from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, element_metadata, locations, trace_input_clicks, walk_geometry
from test_workshop_t1180_quantum_apply_all_reference import CAPITAL
from test_workshop_t1180_quantum_apply_no_reference import NEW, OAK_QUEUE
from test_workshop_t1180_quantum_draft_cancel_reference import SOURCE, SIZE, elements

ROOT = Path(__file__).parent / 'state_trace'
STEM = 'workshop-t1180-quantum-waiting-project'
PAIR = 'workshop-t1180-quantum-two-projects'
ANSWERS = ('default-yes', 'yes-to-all')
SCOUT = {**CAPITAL, 'project': 2}
WAITING = {**SCOUT, 'waiting': [72]}
FINAL = 'production-answer-confirmed'
QUEUE_PHASES = ('queue-picker', 'queue-trance-focus', 'queue-trance-inserted', 'capital-waiting-confirmed')


class WorkshopT1180QuantumWaitingProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(ROOT / 'cases' / f'{STEM}.json')
        cls.archive = read_json(ROOT / 'observations' / f'smacx-gog-2.0-{STEM}.json')
        cases = validate_observations(cls.archive, suite)
        cls.specs = [row['input'] for row in suite['cases']]
        cls.outputs = {answer: cases[f'{STEM}-{answer}'] for answer in ANSWERS}
        cls.rows = {answer: {row['id']: row for row in output['trace']} for answer, output in cls.outputs.items()}

    def test_exact_fresh_roles_and_protected_original_save(self):
        source = ROOT / 'observations' / f'smacx-gog-2.0-{PAIR}.json'
        prior = read_json(source)
        cases = validate_observations(prior, read_json(ROOT / 'cases' / f'{PAIR}.json'))
        self.assertEqual(self.archive['repeat'], 2)
        for field in ('source_save_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(self.archive['reference'][field], prior['reference'][field])
        for answer, spec in zip(ANSWERS, self.specs, strict=True):
            previous = cases[f'{PAIR}-{answer}']
            output, rows = self.outputs[answer], self.rows[answer]
            self.assertEqual((spec['source_save_sha256'], spec['two_project_archive_sha256']),
                             (SOURCE, sha256(source.read_bytes()).hexdigest()))
            self.assertEqual((spec['production_answer'], spec['ordinary_turn_advances'],
                              spec['matching_current_projects'], spec['matching_waiting_entries']), (answer, 0, 1, 1))
            self.assertEqual((output['load'], output['isolation']), (previous['load'], previous['isolation']))
            self.assertEqual(rows['loaded-map']['native_world_sha256'], previous['trace'][0]['native_world_sha256'])

    def test_waiting_insert_separately_measures_focus_and_keeps_scout_current(self):
        for rows in self.rows.values():
            self.assertEqual(rows['capital-stockpile']['city_queues'], [CAPITAL, OAK_QUEUE])
            for i, first in enumerate((10, 5, 0)):
                self.assertEqual(rows[f'change-page-{i}']['capital_picker']['first'], first)
            picker = rows['change-scout-focus']['capital_picker']
            self.assertEqual((picker['selected'], picker['options'][4]['id']), (4, 2))
            for phase in ('capital-scout-active', 'capital-scout-map', 'capital-scout-reopened', *QUEUE_PHASES[:2]):
                self.assertEqual(rows[phase]['city_queues'], [SCOUT, OAK_QUEUE])
            for phase, selection, waiting_slot in zip(QUEUE_PHASES, (5, 1, 1, None), (1, 1, 2, None), strict=True):
                row = rows[phase]
                self.assertEqual(row['waiting_focused_slot'], waiting_slot)
                geometry = elements(row)
                self.assertEqual(len([id_ for id_ in geometry if id_.startswith('waiting-row-')]), 8)
                if selection is not None:
                    picker = row['waiting_picker']
                    self.assertEqual((picker['first'], picker['visible'], picker['selected'], len(picker['options'])),
                                     (0, 20, selection, 27))
                    self.assertEqual(picker['options'][1], {'id': 72, 'label': 'Trance Scout Infantry',
                                                           'details': ['-No Minerals-', '1-1t-1']})
                    self.assertTrue(geometry[f'option-{selection}']['selected'])
                    for button in ('help', 'ok', 'replace', 'insert', 'delete', 'cancel'):
                        self.assertEqual(geometry[button]['role'], 'button')
                self.assertEqual(geometry['waiting-row-1-glyph']['native_id'], 72 if waiting_slot in (2, None) else None)
                if waiting_slot is not None:
                    top = 598 + 14 * (waiting_slot - 1)
                    self.assertEqual(geometry['waiting-focus']['bounds'], [148, top, 233, top + 14])
                    self.assertEqual(geometry[f'waiting-row-{waiting_slot}-glyph']['bounds'], [149, top + 3, 219, top + 14])
            for phase in (*QUEUE_PHASES[2:], 'waiting-project-map'):
                self.assertEqual(rows[phase]['city_queues'], [WAITING, OAK_QUEUE])
            before = {rows[phase]['native_world_sha256'] for phase in QUEUE_PHASES[:2]}
            after = {rows[phase]['native_world_sha256'] for phase in (*QUEUE_PHASES[2:], 'waiting-project-map')}
            self.assertEqual((len(before), len(after), before & after), (1, 1, set()))

    def test_both_answers_switch_waiting_and_current_references_with_same_final_world(self):
        default, all_ = (self.rows[answer] for answer in ANSWERS)
        self.assertEqual(default[FINAL], all_[FINAL])
        for answer, rows in self.rows.items():
            offer, final = rows['production-offer-default'], rows[FINAL]
            self.assertEqual(self.outputs[answer]['matching_owned_production_before_answer'], [WAITING, OAK_QUEUE])
            self.assertEqual(offer['city_queues'], [WAITING, OAK_QUEUE])
            self.assertEqual(final['city_queues'], [{**SCOUT, 'waiting': [74]}, {**OAK_QUEUE, 'project': 74}])
            fission, quantum = offer['observed_trance_designs']
            self.assertEqual((fission['slot'], fission['reactor'], fission['obsolete'], fission['flags']), (72, 1, 2, 5))
            self.assertEqual(quantum, NEW)
            self.assertEqual(final['observed_trance_designs'], [fission, quantum])
            first = rows['loaded-map']
            for row in rows.values():
                self.assertEqual((row['native_turn'], row['all_faction_energy'], row['faction_vehicle_counts']),
                                 (1181, first['all_faction_energy'], first['faction_vehicle_counts']))
                self.assertEqual(sum(row['faction_vehicle_counts'].values()), 2048)
        focused = all_['production-offer-yes-all-focused']
        self.assertEqual(focused['native_world_sha256'], all_['production-offer-default']['native_world_sha256'])
        self.assertEqual({key for key, value in elements(focused).items() if value.get('selected')}, {'yes-all'})

    def test_original_inputs_and_geometry_are_bound_to_the_actual_physical_viewport(self):
        common = [('capital-map-tile', [528, 312]), ('change', [187, 724]), ('scroll-up', [876, 99]),
                  ('scroll-up', [877, 96]), ('option-4', [782, 121]), ('ok', [561, 515]), ('close-city', [648, 524]),
                  ('capital-map-tile', [528, 312]), ('queue', [190, 585]), ('option-1', [377, 121]),
                  ('insert', [562, 515]), ('ok', [356, 515]), ('close-city', [648, 524]), ('roster-2', [206, 731]),
                  ('reactor', [727, 217]), ('reactor-3', [511, 217]), ('apply', [295, 499])]
        for answer, output in self.outputs.items():
            inputs = list(trace_input_clicks(output))
            tail = [('yes-all', [225, 430])] if answer == 'yes-to-all' else []
            self.assertEqual([(label, xy) for _, _, label, _, _, xy in inputs], common + tail + [('ok', [511, 460])])
            for _, path, _, _, space, _ in [*inputs, *walk_geometry(output, ('rectangle', 'point'))]:
                if space == VIEWPORT_SPACE:
                    self.assertEqual(element_metadata(output, path, space)['viewport_size'], SIZE, path)


    def test_scoped_original_location_index_keeps_every_click_and_both_map_targets(self):
        relative = Path('state_trace/observations') / f'smacx-gog-2.0-{STEM}.json'
        self.assertEqual(sha256((ROOT.parent / relative).read_bytes()).hexdigest(),
                         'be04f843be1de5d75852cec52e7f8f5b0e002c558812f9d31e311b31aef56861')
        with TemporaryDirectory() as scratch:
            root = Path(scratch)
            destination = root / relative
            destination.parent.mkdir(parents=True)
            copyfile(ROOT.parent / relative, destination)
            rows = list(locations(root, ('rectangle', 'point')))
        coordinates = {row['pointer']: row for row in rows}
        for answer, count, measured in zip(ANSWERS, (21, 22), (1066, 1079), strict=True):
            case = [row for row in rows if row['case'].endswith(answer)]
            self.assertEqual(sum(r['kind'] == 'rectangle' and r['space'] == VIEWPORT_SPACE for r in case), measured)
            clicks = [row for row in case if row['kind'] == 'point' and
                      row['space'] == VIEWPORT_SPACE and row['pointer'].endswith('/click_viewport_point')]
            self.assertEqual(len(clicks), count)
            self.assertEqual(sum(row['checkpoint'].startswith('load-') for row in clicks), 3)
            self.assertEqual(sum(row['control_id'] == 'capital-map-tile' for row in clicks), 2)
            for click in clicks:
                if 'target_tile_pointer' in click:
                    self.assertEqual(coordinates[click['target_tile_pointer']]['point'], [0, 38])
                    self.assertEqual(coordinates[click['target_canvas_pointer']]['point'], click['point'])
                    continue
                target = coordinates[click['control_pointer']]
                x, y = click['point']
                x0, y0, x1, y1 = target['bounds']
                self.assertTrue(x0 <= x < x1 and y0 <= y < y1, click)


if __name__ == '__main__':
    unittest.main()
