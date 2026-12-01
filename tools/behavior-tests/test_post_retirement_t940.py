"""Asset-free checks for the T940 original campaign continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from state_trace import post_retirement_t940_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3041.json'
ARCHIVE_SHA256 = '21741c968869419362b9f3838ed753fb1375c65962bbdfdbf69f2edd68d0daca'


class T940Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.encoded = ARCHIVE.read_bytes()
        cls.document = json.loads(cls.encoded)
        cls.stages = {stage['id']: stage for stage in cls.document['route']}
        cls.worlds = cls.document['worlds']

    def test_scoped_journal_and_two_clocks(self):
        self.assertEqual(len(trace.INPUTS), 44)
        self.assertEqual(len({entry['index'] for entry in trace.INPUTS}), 44)
        self.assertEqual([entry['native_year'] for entry in trace.INPUTS if entry['action'] == 'turn-complete'],
                         list(range(3031, 3041)))
        self.assertEqual(len(trace.ORDER), len(set(trace.ORDER)))
        self.assertEqual(set(trace.NAMED), {key for key in trace.ORDER if key.startswith('campaign-')})
        self.assertEqual(trace.NAMED[trace.NANO][:2], (933, 1))
        self.assertEqual(trace.NAMED[trace.MINES[0]][:2], (931, 1))
        self.assertLess(trace.ORDER.index(trace.NANO), trace.ORDER.index('MY3034'))
        self.assertEqual(trace.NAMED[trace.FINAL], (941, 0, 41, 327))

    def test_scope_and_output_contract(self):
        with tempfile.TemporaryDirectory() as path:
            root = Path(path) / 'not-owner-only'
            root.mkdir(mode=0o755)
            root.chmod(0o755)
            with self.assertRaisesRegex(ValueError, 'owner-only'):
                trace.project(root)

    def test_click_must_fit_measured_pre_input_control(self):
        # Synthetic geometry checks only. The original points come from the journal.
        journal = {entry['index']: entry for entry in trace.INPUTS}
        stages = {}
        for index, stage, element in trace.LINKS:
            x, y = journal[index]['point']
            stages.setdefault(stage, {'paint': []})['paint'].append(trace.row(element, element, [x, y, x + 1, y + 1]))
        self.assertEqual(len(trace.action_links(stages, trace.INPUTS)), len(trace.LINKS))
        actions = deepcopy(trace.INPUTS)
        entry = next(entry for entry in actions if entry['index'] == 2909)
        entry['point'][0] += 1
        with self.assertRaisesRegex(ValueError, 'misses measured control'):
            trace.action_links(stages, actions)

    def test_report_filters_raw_counter_fields(self):
        raw = {'scope': '', 'caption': '', 'summary_selected': True, 'controls': [], 'visible_rule_lines': [],
               'rows': [{'owner': 2, 'label': 'Hive', 'counters': [{
                   'column': 'Nessus Mining Station', 'ocr': '1', 'bounds': [1, 2, 4, 5],
                   'ink_rgb': [[144, 184, 228]], 'glyph_pixels': [[1]], 'numeral_matrix': [[1]],
               }]}]}
        result = trace.clean_survey(raw)
        self.assertEqual(set(result['rows'][0]['counters'][0]), {'column', 'ocr', 'bounds', 'ink_rgb'})
        trace.reject_glyph_matrices(result)

    def test_exact_owner_normalized_archive(self):
        self.assertEqual(sha256(self.encoded).hexdigest(), ARCHIVE_SHA256)
        self.assertEqual(self.encoded, (json.dumps(self.document, indent=2) + '\n').encode())
        trace.validate(self.document)

    def test_actual_surveys_and_native_worker_census(self):
        for key, counts in zip(trace.SURVEYS, ((11, 0), (12, 1), (15, 3)), strict=True):
            view = self.stages[key]['satellite_survey']
            trace.survey_counts(view, *counts)
            self.assertEqual(len([p for p in trace.survey_paint(view) if p['id'].startswith('counter-')]), 35)
        altered = deepcopy(self.document['audit']['growth']['worked_tiles'])
        altered[-1]['worked'][-1]['tile'][0] = 36
        with self.assertRaisesRegex(ValueError, 'mask and tile coordinates'):
            trace.validate_worked_tiles(self.stages, self.worlds, altered)

    def test_edited_nano_factory_completion_stock_is_rejected(self):
        changed = deepcopy(self.document['audit']['nano'])
        changed['native_boundaries'][1]['raw_minerals'] += 1
        with self.assertRaisesRegex(ValueError, 'production phase'):
            trace.validate_nano(self.stages, self.worlds, changed)

    def test_locations_retain_both_native_project_roles_and_worker_tile(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            path = directory / FOLLOW_ON_DIRECTORY / ARCHIVE.name
            path.parent.mkdir(parents=True)
            path.symlink_to(ARCHIVE.resolve())
            locations = list(post_retirement_campaign_locations(directory, ('rectangle', 'point')))

        clicks = [row for row in locations if row['pointer'].startswith('/original_inputs/')]
        self.assertEqual(len(clicks), 44)
        self.assertEqual(sum('control_pointer' in row for row in clicks), 17)
        self.assertEqual(len({row['pointer'] for row in clicks}), 44)
        origins = [row for row in locations if row['pointer'].endswith('/native_camera/origin_tile')]
        self.assertEqual([(row['label'], row['point']) for row in origins], [('Camera top left tile', [32, 26])] * 2)
        worked = [row for row in locations if row['label'] == 'Worked city tile']
        self.assertEqual(len(worked), 31)
        self.assertEqual({row['worked_base_slot'] for row in worked}, {39})
        (new_tile,) = [row for row in locations if row['label'] == 'Newly worked city tile']
        self.assertEqual((new_tile['point'], new_tile['worked_tile_bit']), ([38, 38], 6))
        self.assertEqual(new_tile['source_receipt_sha256'], trace.WORKED_SHA)
        self.assertTrue(new_tile['pointer'].endswith('/newly_worked_tile/tile'))
        nano = [row for row in locations if row.get('project_id') == 92]
        self.assertEqual([(row['point'], row['actor']['native_slot'], row['installed']) for row in nano],
                         [([27, 1], 13, present) for present in (True, False, True, True)])
        self.assertEqual(nano[0]['city_name'], 'The Colony')
        self.assertTrue(nano[1]['pointer'].endswith('/all_queued_sites/0'))
        hab = [row for row in locations if row.get('facility_id') == 24]
        self.assertEqual([(row['point'], row['actor']['native_slot']) for row in hab], [([0, 38], 39)] * 6)
        builders = [row for row in locations if '/original_builders/' in row['pointer']]
        self.assertEqual(sorted(row['point'] for row in builders), [[14, 60]] * 3 + [[17, 13]] * 4)


if __name__ == '__main__':
    unittest.main()
