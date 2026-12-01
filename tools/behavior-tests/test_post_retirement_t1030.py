"""Asset-free checks for the original T1020–T1030 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1030_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3131.json'
ARCHIVE_SHA256 = '60b9aa70da87e01691a8ec1dbe87113d71d392f8fb6df2867fb72a7289ad5832'


class OriginalT1030Tests(unittest.TestCase):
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
        self.assertEqual((len(self.stages), len(self.worlds)), (52, 36))
        self.assertEqual(sum(len(s['paint']) for s in self.stages.values()), 89)
        final = self.worlds[self.stages[trace.FINAL]['world']]['native']
        self.assertEqual((len(final['players']), len(final['bases']), len(final['units'])), (7, 40, 1099))

    def test_original_points_and_prior_save_paint_witness(self):
        source = self.document['original_inputs']
        self.assertEqual(len(source), 47)
        self.assertEqual(sum(a['action'] == 'click' for a in source), 37)
        self.assertEqual([a['native_year'] for a in source if a['action'] == 'turn-complete'], list(range(3121, 3131)))
        self.assertNotIn(3818, {a['index'] for a in source})
        pointers = {r['pointer']: r for r in self.locations}
        actual = [r for r in self.locations if r['pointer'].startswith('/original_inputs/')]
        self.assertEqual([r['point'] for r in actual], [a['point'] for a in source])
        linked = [r for r in actual if 'control_pointer' in r]
        self.assertEqual(len(linked), 17)
        for entry in linked:
            control = pointers[entry['control_pointer']]
            self.assertEqual(control['checkpoint'], entry['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        seam = actual[0]
        self.assertEqual((seam['point'], seam['witness_checkpoint'], seam['source_receipt_sha256']),
                         ([437, 512], 'save-1020-named', trace.SAVE_HASHES[1020]))
        self.assertEqual(seam['viewport_sha256'], pointers[seam['control_pointer']]['viewport_sha256'])
        self.assertEqual(pointers[seam['control_pointer']]['bounds'], [364, 502, 510, 522])
        save = self.document['audit']['save_game']
        named = [r for r in self.locations if r['checkpoint'] == save['named_stage'] and r['kind'] == 'rectangle']
        self.assertEqual(len(named), 6)
        self.assertTrue(all(r['source_receipt_sha256'] == save['named_proof_sha256'] for r in named))
        ink, = [r for r in named if r['label'] == 'TRACE1030.SAV']
        self.assertEqual(ink['bounds'], [366, 482, 459, 491])
        self.assertEqual((save['original_confirm_action_index'], save['preexisting_save_count']), (3818, 106))

    def test_original_research_chooser_and_native_readback(self):
        science = self.document['audit']['science']
        bindings = [r for r in self.locations if '/original_inputs/' in r['pointer'] and 'control_pointer' in r]
        chosen, = [r for r in bindings if r['point'] == [681, 246]]
        control, = [r for r in self.locations if r['pointer'] == chosen['control_pointer']]
        self.assertEqual(control['bounds'], [512, 143, 850, 651])
        focused, = [r for r in self.locations if r['checkpoint'] == chosen['checkpoint']
                    and r.get('element_state', {}).get('visually_focused')]
        self.assertEqual(focused['bounds'], [172, 143, 508, 651])
        self.assertEqual(control['element_state'], {'visually_focused': False})
        awarded = next(s for s in self.stages.values() if 'original-matter-compression-award' in s['id'])
        selected = next(s for s in self.stages.values() if 'original-unified-field-theory-selected' in s['id'])
        gaia = [self.worlds[s['world']]['native']['players'][0] for s in (awarded, selected)]
        self.assertEqual([(p['research_target'], p['research_accumulated']) for p in gaia], [(-1, 249), (20, 0)])
        self.assertTrue(all(19 in p['owned_tech_ids'] for p in gaia))
        trace.validate_science(science, self.stages, self.worlds)

    def test_four_original_local_survey_pod_facilities(self):
        audit = self.document['audit']['survey_pods']
        sites = [r for r in self.locations if '/audit/survey_pods/' in r['pointer'] and r.get('facility_id') == 41]
        self.assertEqual([(r['point'], r['actor']['native_slot']) for r in sites],
                         [([20, 28], 23), ([33, 13], 33), ([12, 48], 6), ([18, 60], 12)])
        self.assertTrue(all(r['installed'] and r['actor']['owner_slot'] == 2 and r['checkpoint'] == trace.FINAL
                            and r['source_receipt_sha256'] == audit['installed_facilities_source']['sha256'] for r in sites))
        for observation in audit['observations']:
            _, notice, _ = observation['stages']
            ack, = [r for r in self.locations if '/original_inputs/' in r['pointer'] and r['checkpoint'] == notice]
            self.assertEqual((ack['point'], ack['viewport_sha256']),
                             ([511, 432], observation['original_acknowledgement']['actual_before_frame']['sha256']))
            self.assertEqual([q['project'] for q in observation['production_queues']], [-41, -41, -30])
        wrong = deepcopy(audit)
        wrong['observations'][0]['terminal_city']['installed_facility_ids'].remove(41)
        with self.assertRaises(ValueError):
            trace.validate_pods(wrong, self.stages, self.worlds)

    def test_strict_owner_directory_and_workforce(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'shared'
            path.mkdir()
            path.chmod(0o755)
            with self.assertRaisesRegex(ValueError, 'owner-only'):
                trace.project(path, trace.PRIOR_PATH)
        with self.assertRaisesRegex(ValueError, 'strict workforce'):
            trace.validate_workers({'bases': [{'population': 7, 'specialists': 8, 'workers': None}]})


if __name__ == '__main__':
    unittest.main()
