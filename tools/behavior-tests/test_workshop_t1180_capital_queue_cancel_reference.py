"""Check original Queue Cancel rolls back a sampled Replace or Delete."""

from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import locations, VIEWPORT_SPACE, element_metadata, trace_input_clicks, walk_geometry
from test_workshop_t1180_quantum_apply_no_reference import OAK_QUEUE
from test_workshop_t1180_quantum_draft_cancel_reference import SOURCE, SIZE, elements
from test_workshop_t1180_quantum_waiting_project_reference import SCOUT

ROOT = Path(__file__).parent / 'state_trace'
STEM = 'workshop-t1180-capital-queue-cancel'
EDIT = 'workshop-t1180-capital-queue-edit'
ROUTES = {'replace': ('queue-probe-card-focused', 'queue-first-item-replaced', 'capital-replacement-confirmed'),
          'delete': ('queue-first-row-open-for-delete', 'queue-first-item-deleted', 'capital-deletion-confirmed')}
BEFORE, DURING = {'replace': [72, 0], 'delete': [6, 0]}, {'replace': [6, 0], 'delete': [0]}
CITY, MAP = 'capital-after-queue-cancel', 'map-after-queue-cancel'


class WorkshopT1180CapitalQueueCancelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(ROOT / 'cases' / f'{STEM}.json')
        cls.archive = read_json(ROOT / 'observations' / f'smacx-gog-2.0-{STEM}.json')
        cases = validate_observations(cls.archive, suite)
        cls.specs = {row['input']['cancel_after']: row['input'] for row in suite['cases']}
        cls.outputs = {action: cases[f'{STEM}-{action}'] for action in ROUTES}
        cls.edit_file = ROOT / 'observations' / f'smacx-gog-2.0-{EDIT}.json'
        cls.edit_archive = read_json(cls.edit_file)
        cls.confirmed = validate_observations(cls.edit_archive, read_json(ROOT / 'cases' / f'{EDIT}.json'))[EDIT]

    def test_exact_fresh_protected_cases_replay_the_measured_edit_before_cancel(self):
        self.assertEqual(self.archive['repeat'], 2)
        previous = {row['id']: row for row in self.confirmed['trace']}
        for field in ('source_save_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(self.archive['reference'][field], self.edit_archive['reference'][field])
        for action, spec in self.specs.items():
            self.assertEqual((spec['source_save_sha256'], spec['confirmed_edit_archive_sha256']),
                             (SOURCE, sha256(self.edit_file.read_bytes()).hexdigest()))
            self.assertEqual((spec['ordinary_turn_advances'], spec['workshop_applies']), (0, 0))
            output = self.outputs[action]
            self.assertEqual((output['cancel_after'], output['cancel_result'], spec['observed_cancel_result']),
                             (action, 'reverted', 'reverted'))
            self.assertEqual((output['load'], output['isolation']), (self.confirmed['load'], self.confirmed['isolation']))
            self.assertEqual(output['replayed_prefix'], self.confirmed['replayed_prefix'])
            before, edited, _ = ROUTES[action]
            actual = output['trace']
            self.assertEqual([row['id'] for row in actual], [before, edited, CITY, MAP])
            self.assertEqual(actual[0], previous[before])
            self.assertEqual({key: value for key, value in actual[1].items() if key != 'input'},
                             {key: value for key, value in previous[edited].items() if key != 'input'})
            cut = list(previous).index(edited) + 1
            self.assertEqual(output['replayed_edit_checkpoints'], list(previous)[:cut])

    def test_cancel_restores_the_pre_edit_order_and_full_original_world(self):
        accepted = {row['id']: row for row in self.confirmed['trace']}
        for action, output in self.outputs.items():
            before, edited, city, game_map = output['trace']
            for row, waiting in zip((before, edited, city, game_map), (BEFORE[action], DURING[action],
                                                                      BEFORE[action], BEFORE[action]), strict=True):
                self.assertEqual(row['city_queues'], [{**SCOUT, 'waiting': waiting}, OAK_QUEUE])
                self.assertEqual((row['native_turn'], row['all_faction_energy'], row['faction_vehicle_counts']),
                                 (1181, before['all_faction_energy'], before['faction_vehicle_counts']))
                self.assertEqual(sum(row['faction_vehicle_counts'].values()), 2048)
            self.assertEqual(output['final_city_queues'], game_map['city_queues'])
            self.assertEqual(before['native_world_sha256'], city['native_world_sha256'])
            self.assertEqual(city['native_world_sha256'], game_map['native_world_sha256'])
            self.assertNotEqual(edited['native_world_sha256'], city['native_world_sha256'])
            self.assertEqual(accepted[ROUTES[action][2]]['native_world_sha256'], edited['native_world_sha256'])
            self.assertEqual((before['modal'], edited['modal'], city['modal'], game_map['modal']), (1, 1, 0, 0))
            self.assertEqual(game_map['city_projection'], {'capital': {'tile_xy': [0, 38], 'tile_viewport_point': [528, 312]},
                                                          'oak': {'tile_xy': [4, 38], 'tile_viewport_point': [720, 312]}})

    def test_original_cancel_and_city_close_use_measured_faces_and_waiting_geometry(self):
        for action, output in self.outputs.items():
            before, edited, city, returned = output['trace']
            overlay, restored = elements(edited), elements(city)
            self.assertEqual(overlay['cancel']['bounds'], [718, 505, 818, 525])
            self.assertEqual(overlay['waiting-focus']['bounds'], [148, 598, 233, 612])
            self.assertTrue(overlay['option-9']['selected'])
            self.assertEqual(restored['close-city']['bounds'], [530, 514, 768, 534])
            for index, design in enumerate(BEFORE[action], 1):
                self.assertEqual(restored[f'waiting-row-{index}-glyph']['native_id'], design)
            self.assertEqual([elements(returned)[slot]['bounds'] for slot in ('capital-label', 'oak-label')],
                             [[483, 331, 573, 340], [674, 331, 769, 342]])
            first = (action, [459, 515] if action == 'replace' else [665, 515])
            inputs = list(trace_input_clicks(output))
            self.assertEqual([(label, xy) for _, _, label, _, _, xy in inputs],
                             [first, ('cancel', [768, 515]), ('close-city', [648, 524])])
            for _, path, _, _, space, _ in [*inputs, *walk_geometry(output, ('rectangle', 'point'))]:
                if space == VIEWPORT_SPACE:
                    self.assertEqual(element_metadata(output, path, space)['viewport_size'], SIZE, path)

    def test_scoped_original_location_index_keeps_each_cancel_control(self):
        relative = Path('state_trace/observations') / 'smacx-gog-2.0-workshop-t1180-capital-queue-cancel.json'
        root = Path(__file__).parent
        with TemporaryDirectory() as scratch:
            destination = Path(scratch) / relative
            destination.parent.mkdir(parents=True)
            copyfile(root / relative, destination)
            rows = list(locations(Path(scratch), ('point', 'rectangle')))
        coordinates = {row['pointer']: row for row in rows}
        for action in ('replace', 'delete'):
            scoped = [row for row in rows if row['case'].endswith(action)]
            clicks = [row for row in scoped if row['pointer'].endswith('/click_viewport_point')]
            self.assertEqual(len(clicks), 6)
            self.assertEqual(sum(r['checkpoint'].startswith('load-') for r in clicks), 3)
            self.assertEqual(sum(row['kind'] == 'rectangle' for row in scoped), 264)
            for click in clicks:
                rectangle = coordinates[click['control_pointer']]
                x, y = click['point']
                x0, y0, x1, y1 = rectangle['bounds']
                self.assertTrue(x0 <= x < x1 and y0 <= y < y1, click)
            cancel, = [r for r in clicks if r['control_id'] == 'cancel']
            self.assertEqual(cancel['point'], [768, 515])
            self.assertEqual(coordinates[cancel['control_pointer']]['bounds'], [718, 505, 818, 525])


if __name__ == '__main__':
    unittest.main()
