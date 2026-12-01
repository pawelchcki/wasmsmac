"""Asset-free checks for the original T970–T980 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t980_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3081.json'
ARCHIVE_SHA256 = 'fe18ae837bfe1153f421c16a1bb02125e0a81462f9bde7bc72d39ea101dc90d7'


class OriginalT980Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.encoded = ARCHIVE.read_bytes()
        cls.document = json.loads(cls.encoded)
        cls.stages = {stage['id']: stage for stage in cls.document['route']}
        cls.worlds = cls.document['worlds']
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            path = directory / FOLLOW_ON_DIRECTORY / ARCHIVE.name
            path.parent.mkdir(parents=True)
            path.symlink_to(ARCHIVE.resolve())
            cls.locations = list(post_retirement_campaign_locations(directory, ('rectangle', 'point')))

    def test_scoped_journal_and_seam(self):
        self.assertEqual(len(trace.INPUTS), 78)
        self.assertEqual(len({entry['index'] for entry in trace.INPUTS}), 78)
        self.assertEqual(sum(a['action'] == 'click' for a in trace.INPUTS), 68)
        self.assertEqual([a['native_year'] for a in trace.INPUTS if a['action'] == 'turn-complete'],
                         list(range(3071, 3081)))
        self.assertEqual(len(trace.ORDER), len(set(trace.ORDER)))
        self.assertEqual(trace.NAMED[trace.FINAL], (981, 0, 40, 571))
        self.assertEqual({key for key in trace.ORDER if key.startswith('campaign-')}, set(trace.NAMED))

    def test_unavailable_workers_are_rejected(self):
        trace.validate_workers({'bases': [{'population': 7, 'specialists': 2, 'workers': 5}]})
        for workers in (None, 0, True):
            with self.subTest(workers=workers), self.assertRaisesRegex(ValueError, 'strict workforce'):
                trace.validate_workers({'bases': [{'population': 7, 'specialists': 2, 'workers': workers}]})

    def test_rejects_non_owner_only_directory(self):
        with TemporaryDirectory() as root:
            path = Path(root) / 'shared'
            path.mkdir()
            path.chmod(0o755)
            with self.assertRaisesRegex(ValueError, 'owner-only'):
                trace.project(path)

    def test_exact_owner_normalized_archive(self):
        self.assertEqual(sha256(self.encoded).hexdigest(), ARCHIVE_SHA256)
        self.assertEqual(self.encoded, (json.dumps(self.document, indent=2) + '\n').encode())
        trace.validate(self.document)
        self.assertEqual((len(self.stages), len(self.worlds)), (76, 62))
        self.assertEqual(sum(len(s['paint']) for s in self.stages.values()), 74)
        final = self.worlds[self.stages[trace.FINAL]['world']]['native']
        self.assertEqual((len(final['players']), len(final['bases']), len(final['units'])), (7, 40, 571))

    def test_original_research_offer_bounds_focus_and_actions(self):
        chooser = self.stages[trace.CHOOSER]
        expected = [([91, 216, 218, 235], 'NANOMETALLURGY'), ([305, 216, 476, 235], 'PLANETARY ECONOMICS'),
                    ([544, 216, 707, 235], 'UNIFIED FIELD THEORY'), ([796, 216, 929, 231], 'FIELD MODULATION')]
        self.assertEqual([(row['bounds'], row['label']) for row in chooser['paint'] if row['id'].startswith('offer-')], expected)
        focused, = [row for row in self.locations if row['checkpoint'] == trace.CHOOSER
                    and row.get('element_state', {}).get('focused')]
        self.assertEqual((focused['bounds'], focused['label']), ([40, 206, 271, 587], 'NANOMETALLURGY'))
        journal = [row for row in self.locations if row['pointer'].startswith('/original_inputs/')]
        self.assertEqual([row['point'] for row in journal], [entry['point'] for entry in trace.INPUTS])
        linked = [row for row in journal if 'control_pointer' in row]
        self.assertEqual(len(linked), 16)
        by_pointer = {row['pointer']: row for row in self.locations}
        for entry in linked:
            control = by_pointer[entry['control_pointer']]
            self.assertEqual(control['checkpoint'], entry['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        self.assertEqual([(row['checkpoint'], row['point']) for row in linked if row['checkpoint'] in (trace.AWARD, trace.CHOOSER)],
                         [(trace.AWARD, [512, 658]), (trace.CHOOSER, [153, 312])])
        wrong = self.stages | {trace.CHOOSER: deepcopy(chooser)}
        wrong[trace.CHOOSER]['paint'][1]['bounds'][0] += 1
        with self.assertRaisesRegex(ValueError, 'four measured chooser offers'):
            trace.validate_research(wrong, self.worlds, self.document['audit']['research'])

    def test_native_city_locations_and_save_geometry_keep_original_receipts(self):
        self.assertEqual([self.stages[key]['displayed_market_deadline_year'] for key in trace.MARKETS], list(range(3092, 3101)))
        hqs = [row for row in self.locations if '/original_installed_headquarters/' in row['pointer']]
        self.assertEqual(len(hqs), 42)
        self.assertEqual({(tuple(row['point']), row['actor']['native_slot']) for row in hqs}, {((1, 3), 0), ((0, 38), 38)})
        self.assertTrue(all(row['source_receipt_sha256'] == self.stages[row['checkpoint']]['source']['market-campaign_sha256']
                            for row in hqs))
        facilities = [row for row in self.locations if '/city_facility_witnesses/' in row['pointer']]
        self.assertEqual(len(facilities), 132)
        self.assertTrue(all(row['source_receipt_sha256'] == trace.FACILITIES_SHA for row in facilities))
        self.assertEqual([(row['point'], row['actor']['native_slot']) for row in facilities if row['facility_id'] == 19],
                         [([4, 38], 39)] * 11)
        save = self.stages[trace.FINAL]['paint_witnesses'][0]
        rectangles = [row for row in self.locations if '/paint_witnesses/' in row['pointer']]
        self.assertEqual([row['bounds'] for row in rectangles], [p['bounds'] for p in save['paint']])
        self.assertEqual(len(rectangles), 6)
        self.assertTrue(all(row['witness_checkpoint'] == 'save-980-named'
                            and row['viewport_sha256'] == save['source']['frame_sha256']
                            and row['source_receipt_sha256'] == save['source']['save_receipt_sha256'] for row in rectangles))
        self.assertEqual(len([row for row in self.locations if '/city_witness/' in row['pointer']]), 20)
        self.assertEqual(len([row for row in self.locations if '/original_builders/' in row['pointer']]), 5)


if __name__ == '__main__':
    unittest.main()
