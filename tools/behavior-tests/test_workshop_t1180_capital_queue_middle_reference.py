"""Check full original waiting-queue Replace and ordered middle-row Delete."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, element_metadata, trace_input_clicks, walk_geometry
from test_workshop_t1180_capital_queue_capacity_reference import BOUNDARY, FULL
from test_workshop_t1180_quantum_apply_no_reference import OAK_QUEUE
from test_workshop_t1180_quantum_draft_cancel_reference import SOURCE, SIZE, elements
from test_workshop_t1180_quantum_waiting_project_reference import SCOUT

ROOT = Path(__file__).parent / 'state_trace'
STEM = 'workshop-t1180-capital-queue-middle'
CAPACITY = 'workshop-t1180-capital-queue-capacity'
PHASES = (BOUNDARY, 'capital-full-queue-confirmed', 'queue-middle-row-open-for-replace', 'queue-middle-probe-card-focused',
          'queue-middle-item-replaced', 'capital-middle-replacement-confirmed', 'queue-middle-row-open-for-delete',
          'queue-middle-item-deleted', 'capital-middle-deletion-confirmed', 'map-after-middle-queue-deletion')
REPLACED = [72, 0, 6, 68, 73, 127, 66, 69]
AFTER = [72, 0, 6, 73, 127, 66, 69]


class WorkshopT1180CapitalQueueMiddleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(ROOT / 'cases' / f'{STEM}.json')
        cls.archive = read_json(ROOT / 'observations' / f'smacx-gog-2.0-{STEM}.json')
        cls.output = validate_observations(cls.archive, suite)[STEM]
        cls.spec = suite['cases'][0]['input']
        cls.rows = {row['id']: row for row in cls.output['trace']}

    def test_exact_fresh_source_and_live_capacity_prefix(self):
        source = ROOT / 'observations' / f'smacx-gog-2.0-{CAPACITY}.json'
        capacity_archive = read_json(source)
        references = validate_observations(capacity_archive, read_json(ROOT / 'cases' / f'{CAPACITY}.json'))
        reference = references[self.spec['capacity_case']]
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual((self.spec['source_save_sha256'], self.spec['capacity_archive_sha256']),
                         (SOURCE, sha256(source.read_bytes()).hexdigest()))
        self.assertEqual((self.spec['ordinary_turn_advances'], self.spec['workshop_applies']), (0, 0))
        for field in ('source_save_sha256', 'executable_sha256', 'engine_version', 'assets_sha256', 'map_sha256'):
            self.assertEqual(self.archive['reference'][field], capacity_archive['reference'][field])
        self.assertEqual((self.output['load'], self.output['isolation']), (reference['load'], reference['isolation']))
        self.assertEqual(tuple(self.rows), PHASES)
        cut = next(i for i, row in enumerate(reference['trace']) if row['id'] == BOUNDARY)
        self.assertEqual(self.output['replayed_prefix'], reference['replayed_prefix'])
        self.assertEqual(self.output['replayed_capacity_checkpoints'], [row['id'] for row in reference['trace'][:cut + 1]])
        self.assertEqual({key: value for key, value in self.rows[BOUNDARY].items() if key != 'input'},
                         {key: value for key, value in reference['trace'][cut].items() if key != 'input'})

    def test_full_middle_replace_and_delete_only_change_the_ordered_waiting_list(self):
        groups = ((PHASES[:4], FULL), (PHASES[4:7], REPLACED), (PHASES[7:], AFTER))
        digests = set()
        first = self.rows[BOUNDARY]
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
        self.assertEqual(self.output['final_city_queues'], [{**SCOUT, 'waiting': AFTER}, OAK_QUEUE])
        self.assertEqual(self.output['middle_waiting_row'], 4)

    def test_original_focus_preserves_card_while_middle_delete_shifts_native_entries(self):
        active = (PHASES[2], PHASES[3], PHASES[4], PHASES[6], PHASES[7])
        card = self.rows[PHASES[2]]['native_catalogue']['options'][7]
        self.assertEqual((card['id'], card['label']), (5, 'Supply Crawler'))
        for phase, selection, native_id in zip(active, (7, 8, 8, 8, 8), (5, 5, 68, 68, 73), strict=True):
            row = self.rows[phase]
            geo = elements(row)
            self.assertEqual((row['waiting_focused_slot'], row['selected_card']), (4, selection))
            self.assertEqual(geo['waiting-focus']['bounds'], [148, 640, 233, 654])
            self.assertEqual(geo['waiting-row-4-glyph']['native_id'], native_id)
            self.assertTrue(geo[f'option-{selection}']['selected'])
            self.assertEqual(set(row['footer']), {'help', 'ok', 'replace', 'insert', 'delete', 'cancel'})
        deleted = elements(self.rows[PHASES[7]])
        self.assertEqual(deleted['option-8']['native_id'], 68)
        self.assertEqual(deleted['waiting-row-4-glyph']['bounds'], [149, 644, 232, 651])
        self.assertIsNone(deleted['waiting-row-8-glyph']['native_id'])

    def test_real_middle_row_controls_and_clicks_use_original_viewport(self):
        before_replace = elements(self.rows[PHASES[3]])
        before_delete = elements(self.rows[PHASES[6]])
        self.assertEqual(before_replace['replace']['bounds'], [409, 505, 509, 525])
        self.assertEqual(before_delete['delete']['bounds'], [615, 505, 715, 525])
        inputs = list(trace_input_clicks(self.output))
        expected = [('ok', [356, 515]), ('waiting-row-4-glyph', [180, 647]), ('option-8', [647, 229]),
                    ('replace', [459, 515]), ('ok', [356, 515]), ('waiting-row-4-glyph', [180, 647]),
                    ('delete', [665, 515]), ('ok', [356, 515]), ('close-city', [648, 524])]
        self.assertEqual([(label, xy) for _, _, label, _, _, xy in inputs], expected)
        for _, path, _, _, space, _ in [*inputs, *walk_geometry(self.output, ('rectangle', 'point'))]:
            if space == VIEWPORT_SPACE:
                self.assertEqual(element_metadata(self.output, path, space)['viewport_size'], SIZE, path)


if __name__ == '__main__':
    unittest.main()
