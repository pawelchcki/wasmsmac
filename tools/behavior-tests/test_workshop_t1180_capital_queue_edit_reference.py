"""Check the original capital's in-chooser Replace, Delete and retained card focus."""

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
STEM = 'workshop-t1180-capital-queue-edit'
WAITING_STEM = 'workshop-t1180-quantum-waiting-project'
PHASES = (
    'waiting-project-map', 'capital-one-item-reopened', 'queue-second-row-open', 'queue-pod-card-focused',
    'queue-pod-inserted', 'capital-two-items-confirmed', 'queue-first-row-open-for-replace', 'queue-probe-card-focused',
    'queue-first-item-replaced', 'capital-replacement-confirmed', 'queue-first-row-open-for-delete',
    'queue-first-item-deleted', 'capital-deletion-confirmed',
)


class WorkshopT1180CapitalQueueEditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(ROOT / 'cases' / f'{STEM}.json')
        cls.archive = read_json(ROOT / 'observations' / f'smacx-gog-2.0-{STEM}.json')
        cls.output = validate_observations(cls.archive, suite)[STEM]
        cls.spec = suite['cases'][0]['input']
        cls.rows = {row['id']: row for row in cls.output['trace']}

    def test_exact_repeated_protected_source_and_measured_waiting_prefix(self):
        source = ROOT / 'observations' / f'smacx-gog-2.0-{WAITING_STEM}.json'
        previous_archive = read_json(source)
        verified = validate_observations(previous_archive, read_json(ROOT / 'cases' / f'{WAITING_STEM}.json'))
        previous = verified[self.spec['waiting_prefix_case']]
        end = next(i for i, row in enumerate(previous['trace']) if row['id'] == 'waiting-project-map')
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual((self.spec['source_save_sha256'], self.spec['waiting_prefix_archive_sha256']),
                         (SOURCE, sha256(source.read_bytes()).hexdigest()))
        self.assertEqual((self.spec['ordinary_turn_advances'], self.spec['workshop_applies']), (0, 0))
        for field in ('source_save_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(self.archive['reference'][field], previous_archive['reference'][field])
        for field in ('load', 'isolation'):
            self.assertEqual(self.output[field], previous[field])
        self.assertEqual(tuple(self.rows), PHASES)
        self.assertEqual(self.output['replayed_prefix'], [row['id'] for row in previous['trace'][:end + 1]])
        self.assertEqual({key: value for key, value in self.rows[PHASES[0]].items() if key != 'input'},
                         {key: value for key, value in previous['trace'][end].items() if key != 'input'})

    def test_options_preview_only_and_original_mutations_apply_before_ok(self):
        groups = ((PHASES[:4], [72]), (PHASES[4:8], [72, 0]), (PHASES[8:11], [6, 0]), (PHASES[11:], [0]))
        digests = set()
        first = self.rows[PHASES[0]]
        for group, waiting in groups:
            found = set()
            for name in group:
                row = self.rows[name]
                self.assertEqual(row['city_queues'], [{**SCOUT, 'waiting': waiting}, OAK_QUEUE])
                self.assertEqual((row['native_turn'], row['all_faction_energy'], row['faction_vehicle_counts']),
                                 (1181, first['all_faction_energy'], first['faction_vehicle_counts']))
                self.assertEqual(sum(row['faction_vehicle_counts'].values()), 2048)
                found.add(row['native_world_sha256'])
            self.assertEqual(len(found), 1)
            digests.update(found)
        self.assertEqual(len(digests), len(groups))
        self.assertEqual(self.output['final_city_queues'], [{**SCOUT, 'waiting': [0]}, OAK_QUEUE])

    def test_original_delete_shifts_pod_and_retains_probe_team_card_focus(self):
        active = ('queue-second-row-open', 'queue-pod-card-focused', 'queue-pod-inserted',
                  'queue-first-row-open-for-replace', 'queue-probe-card-focused', 'queue-first-item-replaced',
                  'queue-first-row-open-for-delete', 'queue-first-item-deleted')
        expected = ((2, 5), (2, 5), (3, 5), (1, 1), (1, 9), (1, 9), (1, 9), (1, 9))
        for phase, (slot, card) in zip(active, expected, strict=True):
            row = self.rows[phase]
            geo = elements(row)
            catalogue = row['waiting_picker']
            self.assertEqual((catalogue['first'], catalogue['visible'], len(catalogue['options'])), (0, 20, 27))
            self.assertEqual((row['waiting_focused_slot'], catalogue['selected']), (slot, card))
            top = 598 + 14 * (slot - 1)
            self.assertEqual(geo['waiting-focus']['bounds'], [148, top, 233, top + 14])
            self.assertTrue(geo[f'option-{card}']['selected'])
        live = elements(self.rows['queue-first-item-deleted'])
        self.assertEqual((live['waiting-row-1-glyph']['native_id'], live['option-9']['native_id']), (0, 6))
        self.assertEqual(self.rows['queue-first-item-deleted']['waiting_picker']['options'][9]['label'], 'Probe Team')
        self.assertIsNone(elements(self.rows['capital-deletion-confirmed'])['waiting-row-2-glyph']['native_id'])

    def test_original_replace_delete_and_row_points_use_measured_viewport_geometry(self):
        self.assertEqual(elements(self.rows['queue-probe-card-focused'])['replace']['bounds'], [409, 505, 509, 525])
        self.assertEqual(elements(self.rows['queue-first-row-open-for-delete'])['delete']['bounds'], [615, 505, 715, 525])
        measured = list(trace_input_clicks(self.output))
        expected = [('capital-map-tile', [528, 312]), ('waiting-row-2-glyph', [180, 619]), ('option-5', [242, 229]),
                    ('insert', [562, 515]), ('ok', [356, 515]), ('waiting-row-1-glyph', [180, 605]),
                    ('option-9', [782, 229]), ('replace', [459, 515]), ('ok', [356, 515]),
                    ('waiting-row-1-glyph', [180, 605]), ('delete', [665, 515]), ('ok', [356, 515])]
        self.assertEqual([(label, xy) for _, _, label, _, _, xy in measured], expected)
        for _, path, _, _, space, _ in [*measured, *walk_geometry(self.output, ('rectangle', 'point'))]:
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], SIZE, path)

    def test_scoped_original_location_index_keeps_queue_controls(self):
        relative = Path('state_trace/observations') / 'smacx-gog-2.0-workshop-t1180-capital-queue-edit.json'
        root = Path(__file__).parent
        with TemporaryDirectory() as scratch:
            destination = Path(scratch) / relative
            destination.parent.mkdir(parents=True)
            copyfile(root / relative, destination)
            rows = list(locations(Path(scratch), ('point', 'rectangle')))
        coordinates = {row['pointer']: row for row in rows}
        clicks = [row for row in rows if row['pointer'].endswith('/click_viewport_point')]
        self.assertEqual(len(clicks), 15)
        self.assertEqual(sum(r['checkpoint'].startswith('load-') for r in clicks), 3)
        self.assertEqual(sum(row['kind'] == 'rectangle' for row in rows), 978)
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
