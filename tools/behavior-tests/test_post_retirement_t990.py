"""Asset-free checks for the original T980–T990 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t990_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3091.json'
ARCHIVE_SHA256 = '7c8ede77d51000383d76a7a859895c07c78dd2cd067c2b7a4373f5d6425bbf52'


class OriginalT990Tests(unittest.TestCase):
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
        self.assertEqual(len(trace.INPUTS), 96)
        self.assertEqual(len({entry['index'] for entry in trace.INPUTS}), 96)
        self.assertEqual(sum(a['action'] == 'click' for a in trace.INPUTS), 86)
        self.assertEqual([a['native_year'] for a in trace.INPUTS if a['action'] == 'turn-complete'],
                         list(range(3081, 3091)))
        self.assertEqual(len(trace.ORDER), len(set(trace.ORDER)))
        self.assertEqual(trace.NAMED[trace.FINAL], (991, 0, 40, 593))
        self.assertNotIn(trace.ONSET, trace.ORDER)
        self.assertNotIn(3172, {a['index'] for a in trace.INPUTS})

    def test_strict_workforce_and_owner_directory(self):
        trace.validate_workers({'bases': [{'population': 7, 'specialists': 2, 'workers': 5}]})
        with self.assertRaisesRegex(ValueError, 'strict workforce'):
            trace.validate_workers({'bases': [{'population': 7, 'specialists': 8, 'workers': None}]})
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
        self.assertEqual((len(self.stages), len(self.worlds)), (99, 87))
        self.assertEqual(sum(len(s['paint']) for s in self.stages.values()), 73)
        final = self.worlds[self.stages[trace.FINAL]['world']]['native']
        self.assertEqual((len(final['players']), len(final['bases']), len(final['units'])), (7, 40, 593))

    def test_original_economic_reads_and_market_endpoints(self):
        audit = self.document['audit']['economic_brackets']
        samples = audit['samples']
        self.assertEqual([sample['line'] for sample in samples], list(range(2, 95)))
        self.assertEqual([(sample['native_turn'], sample['action_cursor'], sample['all_seven_balances']['player:2'])
                          for sample in (samples[0], samples[-1])], [(983, 3362, 875), (991, 3492, 8820)])
        self.assertEqual([self.stages[key]['displayed_market_deadline_year'] for key in trace.MARKETS],
                         list(range(3101, 3111)))
        wrong = deepcopy(samples)
        wrong[0]['all_seven_markets']['player:7']['stake'] = True
        with self.assertRaisesRegex(ValueError, 'faction or context fields'):
            trace.validate_brackets(wrong)
        header = {'scope': 'Original typed source shape',
                  'original_executable_sha256': trace.CAMPAIGN_PROVENANCE['executable_sha256'],
                  'session_sha256': trace.SESSION_SHA}
        # Synthetic re-encoding checks the header/row boundary with the real typed values.
        records = [header, *[{k: s[k] for k in sorted(trace.BRACKET_FIELDS)} for s in samples]]
        encoded = ('\n'.join(map(json.dumps, records)) + '\n').encode()
        self.assertEqual([s['all_seven_balances'] for s in trace.economic_brackets(encoded)],
                         [s['all_seven_balances'] for s in samples])

    def test_original_perihelion_notice_points_and_current_input_links(self):
        by_pointer = {r['pointer']: r for r in self.locations}
        journal = [r for r in self.locations if r['pointer'].startswith('/original_inputs/')]
        self.assertEqual([r['point'] for r in journal], [entry['point'] for entry in trace.INPUTS])
        linked = [r for r in journal if 'control_pointer' in r]
        self.assertEqual(len(linked), 19)
        recession, = [r for r in linked if r['checkpoint'] == trace.RECESSION]
        historical = [r for r in self.locations if r['pointer'].startswith('/audit/hercules/notices/0/')]
        self.assertEqual((sum(r['kind'] == 'rectangle' for r in historical), len(historical)), (4, 5))
        onset, = [r for r in historical if r['kind'] == 'point']
        self.assertEqual((onset['checkpoint'], onset['point'], recession['point']),
                         (trace.ONSET, [511, 432], [511, 432]))
        self.assertEqual(onset['viewport_sha256'], self.document['audit']['hercules']['notices'][0]['frame']['sha256'])
        for entry in (onset, *linked):
            control = by_pointer[entry['control_pointer']]
            self.assertEqual(entry['checkpoint'], control['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        wrong = deepcopy(self.document['audit']['hercules'])
        wrong['notices'][1]['native_turn'] = 991
        with self.assertRaisesRegex(ValueError, 'glyph, clock or acknowledgment'):
            trace.validate_hercules(self.stages, self.worlds, wrong)

    def test_original_city_sites_and_save_checkpoint_receipts(self):
        named_hqs = [r for r in self.locations if '/original_installed_headquarters/' in r['pointer']]
        self.assertEqual(len(named_hqs), 44)
        self.assertEqual({(tuple(r['point']), r['actor']['native_slot']) for r in named_hqs}, {((1, 3), 0), ((0, 38), 38)})
        facilities = [r for r in self.locations if '/city_facility_witnesses/' in r['pointer']]
        self.assertEqual(len(facilities), 132)
        self.assertEqual([(r['point'], r['actor']['native_slot']) for r in facilities if r['facility_id'] == 19],
                         [([4, 38], 39)] * 11)
        self.assertTrue(all(r['source_receipt_sha256'] == trace.FACILITIES_SHA for r in facilities))
        self.assertEqual(len([r for r in self.locations if '/original_builders/' in r['pointer']]), 8)
        self.assertEqual(len([r for r in self.locations if '/city_witness/' in r['pointer']]), 20)
        save = self.stages[trace.FINAL]['paint_witnesses'][0]
        paint = [r for r in self.locations if '/paint_witnesses/' in r['pointer']]
        self.assertEqual(len(paint), 6)
        self.assertEqual([r['bounds'] for r in paint], [r['bounds'] for r in save['paint']])
        self.assertTrue(all(r['witness_checkpoint'] == 'save-990-named'
                            and r['viewport_sha256'] == save['source']['frame_sha256']
                            and r['source_receipt_sha256'] == save['source']['save_receipt_sha256'] for r in paint))


if __name__ == '__main__':
    unittest.main()
