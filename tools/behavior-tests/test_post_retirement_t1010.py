"""Asset-free checks for the original T1000–T1010 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1010_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3111.json'
ARCHIVE_SHA256 = '4bae27258d7b39bc507a71db49b01e67b9a060be372adb10f497316ebdd2c588'


class OriginalT1010Tests(unittest.TestCase):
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

    def test_exact_owner_normalized_archive(self):
        self.assertEqual(sha256(self.encoded).hexdigest(), ARCHIVE_SHA256)
        self.assertEqual(self.encoded, (json.dumps(self.document, indent=2) + '\n').encode())
        trace.validate(self.document)
        self.assertEqual((len(self.stages), len(self.worlds)), (48, 33))
        self.assertEqual(sum(len(s['paint']) for s in self.stages.values()), 72)
        final = self.worlds[self.stages[trace.FINAL]['world']]['native']
        self.assertEqual((len(final['players']), len(final['bases']), len(final['units'])), (7, 40, 772))

    def test_scoped_journal_and_two_genuine_save_boundaries(self):
        journal = [dict(entry) for entry in self.document['original_inputs']]
        for entry in journal:
            if entry['action'] == 'turn-complete':
                entry['year'] = entry.pop('native_year')
        self.assertEqual(trace.scoped_actions(journal), trace.INPUTS)
        self.assertEqual(len(journal), 43)
        self.assertEqual(sum(a['action'] == 'click' for a in journal), 33)
        self.assertEqual([a['year'] for a in journal if a['action'] == 'turn-complete'], list(range(3101, 3111)))
        self.assertNotIn(3657, {a['index'] for a in journal})
        journal[1]['year'] = 3091
        with self.assertRaisesRegex(ValueError, 'scoped input journal'):
            trace.scoped_actions(journal)

        indexed = [r for r in self.locations if r['pointer'].startswith('/original_inputs/')]
        self.assertEqual([r['point'] for r in indexed], [action['point'] for action in trace.INPUTS])
        by_pointer = {r['pointer']: r for r in self.locations}
        linked = [r for r in indexed if 'control_pointer' in r]
        self.assertEqual(len(linked), 12)
        for entry in linked:
            control = by_pointer[entry['control_pointer']]
            self.assertEqual(entry['checkpoint'], control['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        seam = indexed[0]
        self.assertEqual((seam['point'], seam['witness_checkpoint'], seam['viewport_sha256'],
                          seam['source_receipt_sha256']),
                         ([437, 512], 'save-1000-named', trace.SEAM_FRAME_SHA, trace.SAVE_HASHES[1000]))
        self.assertEqual(by_pointer[seam['control_pointer']]['bounds'], [364, 502, 510, 522])
        self.assertEqual(by_pointer[seam['control_pointer']]['viewport_sha256'], seam['viewport_sha256'])

        proof = self.document['audit']['save_game']
        saved = self.stages[proof['named_stage']]
        paint = [r for r in self.locations if r['checkpoint'] == saved['id'] and r['kind'] == 'rectangle']
        self.assertEqual([r['bounds'] for r in paint], [r['bounds'] for r in saved['paint']])
        self.assertEqual(len(paint), 7)
        self.assertTrue(all(r['viewport_sha256'] == saved['source']['frame_sha256']
                            and r['source_receipt_sha256'] == proof['named_proof_sha256'] for r in paint))
        self.assertIn([462, 481, 463, 492], [r['bounds'] for r in paint])
        self.assertEqual((proof['original_confirm_action_index'], proof['preexisting_save_count']), (3657, 104))

    def test_strict_original_inputs_and_city_record_digest(self):
        with TemporaryDirectory() as root:
            path = Path(root) / 'shared'
            path.mkdir()
            path.chmod(0o755)
            with self.assertRaisesRegex(ValueError, 'owner-only'):
                trace.project(path)
        with self.assertRaisesRegex(ValueError, 'strict workforce'):
            trace.validate_workers({'bases': [{'population': 7, 'specialists': 8, 'workers': None}]})
        example = bytearray(308)
        example[292] = 10
        city = {'raw_native_row_sha256': sha256(example).hexdigest(), 'raw_native_row_hex': example.hex()}
        self.assertEqual(trace.checked_city_byte(city), 10)
        example[292] = 0
        for malformed in (example, example[:-1]):
            with self.assertRaisesRegex(ValueError, 'authenticated 308-byte'):
                trace.checked_city_byte(city | {'raw_native_row_hex': malformed.hex()})

    def test_original_hail_sites_and_measured_acknowledgment(self):
        hail = self.document['audit']['hail']
        self.assertEqual(hail['whole_map_solar_presence_count'], [17, 17, 11, 11, 11])
        tiles = [r for r in self.locations if r['checkpoint'] == trace.HAIL and '/scoped_tiles/' in r['pointer']]
        self.assertEqual([r['point'] for r in tiles], [list(tile) for tile in trace.SOLAR_TILES])
        self.assertTrue(all(r['source_receipt_sha256'] == trace.HAIL_AUDIT_SHA for r in tiles))
        site, = [r for r in self.locations if r['checkpoint'] == trace.HAIL and '/original_builders/' in r['pointer']]
        self.assertEqual((site['point'], site['actor']['native_slot'], site['actor']['owner_slot']), ([14, 60], 3, 2))
        ack, = [r for r in self.locations if r['checkpoint'] == trace.HAIL and '/original_inputs/' in r['pointer']]
        self.assertEqual(ack['point'], [511, 432])
        control = next(row for row in self.locations if row['pointer'] == ack['control_pointer'])
        self.assertEqual(ack['viewport_sha256'], hail['original_ack_before_frame']['sha256'])
        self.assertEqual(ack['control_viewport_sha256'], control['viewport_sha256'])
        self.assertNotEqual(ack['viewport_sha256'], ack['control_viewport_sha256'])
        wrong = deepcopy(hail['exact_removed_solar_rows'])
        next(row for row in wrong if row['tile'] == [13, 59])['simultaneously_changed_other_item_bits'] = 0
        with self.assertRaisesRegex(ValueError, 'simultaneous item-bit'):
            trace.validate_solar_rows(wrong)

    def test_local_haze_reads_and_original_radius_sites(self):
        haze = self.document['audit']['haze']
        owners = [stage['gaian_cities'][1] for stage in haze['annual']]
        self.assertEqual([city['raw_byte_292'] for city in owners], list(range(10, -1, -1)))
        self.assertEqual([city['stored_intakes'][2] for city in owners], [2] * 10 + [3])
        self.assertEqual(haze['pending']['original_cities'][1]['stored_intakes'][2], 2)
        self.assertFalse(haze['visible_expiry_notice_observed'])
        annual = [r for r in self.locations if r['pointer'].startswith('/audit/haze/annual/')]
        self.assertEqual([r['point'] for r in annual], [[0, 38], [4, 38]] * 11)
        self.assertEqual([r['source_receipt_sha256'] for r in annual],
                         [sample['original_haze_observation']['sha256'] for sample in haze['annual'] for _ in range(2)])
        radius = [r for r in self.locations if r['pointer'].startswith('/audit/haze/radius_tiles/')]
        self.assertEqual([r['point'] for r in radius], [t[1:3] for city in haze['radius_tiles'] for t in city['tiles']])
        self.assertEqual(len(radius), 42)
        self.assertTrue(all(r['checkpoint'] == 'MY3111' for r in radius))
        pending = [r for r in self.locations if r['pointer'].startswith('/audit/haze/pending/')]
        self.assertEqual([r['point'] for r in pending], [[0, 38], [4, 38]])
        self.assertTrue(all(r['checkpoint'] == trace.PENDING_STAGE and
                            r['source_receipt_sha256'] == trace.HAZE_PENDING_SHA for r in pending))


if __name__ == '__main__':
    unittest.main()
