"""Asset-free checks for the original T940–T950 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from state_trace import post_retirement_t950_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3051.json'
ARCHIVE_SHA256 = 'e6e4a0727d037936aabf64493f68af204b14e56442b7d8c44955265cd718fafb'


class OriginalT950Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.encoded = ARCHIVE.read_bytes()
        cls.document = json.loads(cls.encoded)
        cls.stages = {stage['id']: stage for stage in cls.document['route']}
        cls.worlds = cls.document['worlds']

    def test_journal_and_seam(self):
        self.assertEqual(len(trace.INPUTS), 41)
        self.assertEqual(len({entry['index'] for entry in trace.INPUTS}), 41)
        self.assertEqual([entry['native_year'] for entry in trace.INPUTS if entry['action'] == 'turn-complete'],
                         list(range(3041, 3051)))
        self.assertEqual([a['index'] for a in trace.INPUTS if 2993 <= a['index'] <= 2997], [2993, 2997])
        self.assertNotIn(trace.PRE_ACK, {stage for _, stage, _ in trace.LINKS})
        self.assertEqual(trace.NAMED[trace.FINAL], (951, 0, 40, 367))
        self.assertEqual(len(trace.ORDER), len(set(trace.ORDER)))

    def test_worker_exception_is_exact(self):
        anomalous = deepcopy(trace.ANOMALOUS_ROW)
        strict = anomalous | {'runtime_id': 35, 'population': 10, 'workers': 4}
        trace.validate_workers({'turn': 947, 'bases': [anomalous, strict]})
        for turn, city in ((946, anomalous), (948, anomalous), (947, anomalous | {'workers': 0}),
                           (947, anomalous | {'raw_minerals': 0})):
            with self.subTest(turn=turn, city=city), self.assertRaises(ValueError):
                trace.validate_workers({'turn': turn, 'bases': [city]})
        with self.assertRaises(ValueError):
            trace.validate_workers({'turn': 947, 'bases': [anomalous, strict | {'workers': None}]})

    def test_owner_only_directory(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'shared'
            path.mkdir()
            path.chmod(0o755)
            with self.assertRaisesRegex(ValueError, 'owner-only'):
                trace.project(path)

    def test_counter_whitelist(self):
        raw = {'scope': '', 'caption': '', 'summary_selected': True, 'controls': [], 'visible_rule_lines': [],
               'rows': [{'owner': 2, 'label': 'Hive', 'counters': [{
                   'column': 'Nessus Mining Station', 'ocr': '14', 'bounds': [1, 2, 4, 5],
                   'ink_rgb': [[144, 184, 228]], 'glyph_pixels': [[1]], 'numeral_matrix': [[1]],
               }]}]}
        result = trace.clean_survey(raw)
        self.assertEqual(set(result['rows'][0]['counters'][0]), {'column', 'ocr', 'bounds', 'ink_rgb'})
        trace.reject_glyph_matrices(result)

    def test_exact_owner_normalized_archive(self):
        self.assertEqual(sha256(self.encoded).hexdigest(), ARCHIVE_SHA256)
        self.assertEqual(self.encoded, (json.dumps(self.document, indent=2) + '\n').encode())
        trace.validate(self.document)

    def test_actual_survey_and_transport_receipts(self):
        for key, counts in zip(trace.SURVEYS, ((15, 3), (15, 14)), strict=True):
            view = self.stages[key]['satellite_survey']
            trace.survey_counts(view, *counts)
            self.assertEqual(len([p for p in trace.survey_paint(view) if p['id'].startswith('counter-')]), 35)
        recovered = self.document['recovered_input']
        observer = self.document['audit']['observer']
        with self.assertRaisesRegex(ValueError, 'merged into the journal|misbound'):
            trace.validate_observer(self.stages, self.worlds, observer, recovered | {'before': 'MY3047'}, trace.INPUTS)

    def test_locations_retain_recovered_click_city_history_and_project_queue(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            path = directory / FOLLOW_ON_DIRECTORY / ARCHIVE.name
            path.parent.mkdir(parents=True)
            path.symlink_to(ARCHIVE.resolve())
            locations = list(post_retirement_campaign_locations(directory, ('rectangle', 'point')))

        clicks = [row for row in locations if row['pointer'].startswith('/original_inputs/')]
        self.assertEqual(len(clicks), 41)
        self.assertEqual(sum('control_pointer' in row for row in clicks), 20)
        (recovered,) = [row for row in locations if row['pointer'] == '/recovered_input/point']
        self.assertEqual((recovered['point'], recovered['checkpoint'], recovered['after_checkpoint']),
                         ([511, 432], trace.PRE_ACK, 'MY3047'))
        self.assertEqual(recovered['source_receipt_sha256'], trace.TRANSPORT_SHA)
        (control,) = [row for row in locations if row['pointer'] == recovered['control_pointer']]
        self.assertEqual(control['bounds'], [182, 422, 840, 442])
        self.assertEqual(control['checkpoint'], trace.PRE_ACK)

        anomaly = [row for row in locations if row['pointer'].startswith('/audit/observer/phases/')]
        self.assertEqual([(row['point'], row['workers']) for row in anomaly], [([33, 13], n) for n in (4, 4, None, 3)])
        self.assertEqual({row['label'] for row in anomaly}, {'Great Clustering'})
        absence = [row for row in locations if row['pointer'].startswith('/audit/absence/phases/')]
        self.assertEqual([(row['point'], row['city_present']) for row in absence],
                         [([38, 10], present) for present in (True, True, True, False, False)])
        self.assertEqual({row['label'] for row in absence}, {"Laborer's Throng"})
        names = [row for row in locations if '/original_city_names/' in row['pointer']]
        self.assertEqual(len(names), 40)
        sparta, = [row for row in names if row['label'] == 'Sparta Command']
        self.assertEqual((sparta['checkpoint'], sparta['point'], sparta['actor']['native_slot']), ('MY3051', [32, 20], 1))
        grid = [row for row in locations if row.get('project_id') == 106]
        self.assertEqual([(row['point'], row['installed'], row['actor']['native_slot']) for row in grid],
                         [([32, 20], False, 1)] * 2)
        self.assertEqual(len([row for row in locations if row['pointer'].startswith('/audit/assembly/worked_tiles/')]), 22)
        (new_tile,) = [row for row in locations if row['label'] == 'Newly worked city tile']
        self.assertEqual((new_tile['point'], new_tile['worked_tile_bit']), ([39, 37], 7))
        self.assertEqual(len([row for row in locations if '/original_builders/' in row['pointer']]), 11)


if __name__ == '__main__':
    unittest.main()
