"""Asset-free checks for the original T950–T960 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from state_trace import post_retirement_t960_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3061.json'
ARCHIVE_SHA256 = 'db4c4cc1288c9707c8c4e3178a474f76e6f618e89a7f05bd1c915409fb9de15b'


class OriginalT960Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.encoded = ARCHIVE.read_bytes()
        cls.document = json.loads(cls.encoded)
        cls.stages = {stage['id']: stage for stage in cls.document['route']}
        cls.worlds = cls.document['worlds']
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            path = directory / FOLLOW_ON_DIRECTORY / ARCHIVE.name
            path.parent.mkdir(parents=True)
            path.symlink_to(ARCHIVE.resolve())
            cls.locations = list(post_retirement_campaign_locations(directory, ('rectangle', 'point')))

    def test_owner_only_directory(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'shared'
            path.mkdir()
            path.chmod(0o755)
            with self.assertRaisesRegex(ValueError, 'owner-only'):
                trace.project(path)

    def test_route_and_input_scope(self):
        self.assertEqual(len(trace.INPUTS), 51)
        self.assertEqual(len({entry['index'] for entry in trace.INPUTS}), 51)
        self.assertEqual([entry['native_year'] for entry in trace.INPUTS if entry['action'] == 'turn-complete'],
                         list(range(3051, 3061)))
        self.assertEqual(len(trace.ORDER), len(set(trace.ORDER)))
        self.assertEqual(set(trace.NAMED), {key for key in trace.ORDER if key.startswith('campaign-')})
        self.assertEqual(trace.NAMED[trace.GRID][:2], (954, 1))
        self.assertEqual(trace.NAMED[trace.FINAL], (961, 0, 40, 428))

    def test_survey_output_whitelists_counter_fields(self):
        data = {'scope': '', 'caption': '', 'summary_selected': True, 'controls': [], 'visible_rule_lines': [],
                'rows': [{'owner': 2, 'label': 'Hive', 'counters': [{
                    'column': 'Orbital Power Transmitter', 'ocr': '13', 'bounds': [1, 2, 4, 5],
                    'ink_rgb': [[224, 156, 28]], 'glyph_pixels': [[1]], 'numeral_matrix': [[1]],
                }]}]}
        result = trace.clean_survey(data)
        self.assertEqual(set(result['rows'][0]['counters'][0]), {'column', 'ocr', 'bounds', 'ink_rgb'})
        trace.reject_glyph_matrices(result)

    def test_exact_owner_normalized_archive(self):
        self.assertEqual(sha256(self.encoded).hexdigest(), ARCHIVE_SHA256)
        self.assertEqual(self.encoded, (json.dumps(self.document, indent=2) + '\n').encode())
        trace.validate(self.document)
        self.assertEqual((len(self.stages), len(self.worlds)), (49, 29))
        self.assertEqual(sum(len(s['paint']) for s in self.stages.values()), 277)
        final = self.worlds[self.stages[trace.FINAL]['world']]['native']
        self.assertEqual((len(final['players']), len(final['bases']), len(final['units'])), (7, 40, 428))

    def test_measured_input_locations(self):
        receipts = [row for row in self.locations if row['pointer'].startswith('/original_inputs/')]
        native_points = [entry['point'] for entry in self.document['original_inputs'] if 'point' in entry]
        self.assertEqual(len(receipts), 48)
        self.assertEqual([row['point'] for row in receipts], native_points)
        links = [row for row in receipts if 'control_pointer' in row]
        self.assertEqual(len(links), 22)
        by_pointer = {row['pointer']: row for row in self.locations}
        for entry in links:
            control = by_pointer[entry['control_pointer']]
            self.assertEqual(control['checkpoint'], entry['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)

    def test_original_social_geometry_and_lab_coordinates(self):
        widgets = [row for row in self.locations if '/social_witness/registered/' in row['pointer']]
        self.assertEqual(len(widgets), 246)
        self.assertEqual({row['geometry_source'] for row in widgets}, {'original-native-widget'})
        self.assertEqual({space: sum(row['space'] == space for row in widgets) for space in (
            'original-element-local', 'viewport-pixels-top-left')}, {
                'original-element-local': 123, 'viewport-pixels-top-left': 123,
            })
        focus = self.stages[trace.FOCUS]
        increase = [row for row in widgets if row['checkpoint'] == trace.FOCUS and
                    row['label'] == 'labs-increase flat-button']
        self.assertEqual({row['space']: row['bounds'] for row in increase}, {
            'original-element-local': [738, 198, 758, 218],
            'viewport-pixels-top-left': [738, 709, 758, 729],
        })
        self.assertEqual({row['source_receipt_sha256'] for row in increase},
                         {focus['source']['allocation-reading_sha256']})
        (paint,) = [row for row in focus['paint'] if row['id'] == 'labs-increase']
        self.assertEqual((paint['bounds'], paint['focused']), ([738, 709, 758, 729], True))
        labs = [row for row in self.locations if row['label'] == 'Stored city Labs']
        self.assertEqual(len(labs), 18)
        self.assertEqual({(tuple(row['point']), row['actor']['native_slot']) for row in labs},
                         {((0, 38), 38), ((4, 38), 39)})

    def test_market_rocket_and_worked_city_sites(self):
        self.assertEqual([self.stages[key]['displayed_market_deadline_year'] for key in trace.MARKETS],
                         [3072, 3077, 3080])
        wrong = self.stages | {trace.MARKETS[0]: deepcopy(self.stages[trace.MARKETS[0]])}
        wrong[trace.MARKETS[0]]['displayed_market_deadline_year'] = 3053
        with self.assertRaisesRegex(ValueError, 'displayed Market deadline'):
            trace.validate_markets(wrong, self.worlds, self.document['audit']['market'])
        headquarters = [row for row in self.locations if '/original_installed_headquarters/' in row['pointer']]
        self.assertEqual(len(headquarters), 16)
        for entry in headquarters:
            self.assertEqual(entry['source_receipt_sha256'],
                             self.stages[entry['checkpoint']]['source']['market-campaign_sha256'])
        hive = [row for row in headquarters if row['actor']['owner_slot'] == 2]
        self.assertEqual(len(hive), 8)
        self.assertEqual({(tuple(row['point']), row['actor']['native_slot']) for row in hive}, {((1, 3), 0)})
        self.assertEqual(len([row for row in self.locations if '/original_builders/' in row['pointer']]), 13)
        self.assertEqual([sum(p['id'].startswith('counter-') for p in self.stages[stage]['paint'])
                          for stage in trace.SURVEYS], [35, 35, 35])
        grid = [row for row in self.locations if row.get('project_id') == 106]
        self.assertEqual([(row['point'], row['installed'], row['actor']['native_slot']) for row in grid],
                         [([32, 20], installed, 1) for installed in (False, False, True, False, True, True)])
        growth = [row for row in self.locations if row['pointer'].startswith('/audit/growth/worked_tiles/')]
        self.assertEqual(len(growth), 19)
        self.assertEqual({row['source_receipt_sha256'] for row in growth},
                         {self.document['audit']['growth']['source_sha256']})
        (new_tile,) = [row for row in self.locations if row['label'] == 'Newly worked city tile']
        self.assertEqual((new_tile['checkpoint'], new_tile['point'], new_tile['worked_tile_bit']),
                         ('MY3059', [2, 36], 9))


if __name__ == '__main__':
    unittest.main()
