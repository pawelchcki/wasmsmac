"""Asset-free checks for the original T1040–T1050 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1050_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3151.json'
ARCHIVE_SHA256 = 'bba50a192312c1943703f1e1a29fdfedc5b2e2ef8f2d56cb5d8144da12ce6f82'


class OriginalT1050Tests(unittest.TestCase):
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
        self.assertEqual((len(self.stages), len(self.worlds)), (52, 35))
        self.assertEqual(sum(len(s['paint']) for s in self.stages.values()), 96)
        final = self.worlds[self.stages[trace.FINAL]['world']]['native']
        self.assertEqual((len(final['players']), len(final['bases']), len(final['units'])), (7, 40, 1365))

    def test_physical_journal_and_genuine_save_boundaries(self):
        source = self.document['original_inputs']
        self.assertEqual(len(source), 46)
        self.assertEqual(sum(a['action'] == 'click' for a in source), 36)
        self.assertEqual([a['native_year'] for a in source if a['action'] == 'turn-complete'], list(range(3141, 3151)))
        self.assertNotIn(3973, {a['index'] for a in source})
        pointers = {r['pointer']: r for r in self.locations}
        inputs = [r for r in self.locations if r['pointer'].startswith('/original_inputs/')]
        self.assertEqual([r['point'] for r in inputs], [a['point'] for a in source])
        linked = [r for r in inputs if 'control_pointer' in r]
        self.assertEqual(len(linked), 16)
        for entry in linked:
            control = pointers[entry['control_pointer']]
            self.assertEqual(control['checkpoint'], entry['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        seam = inputs[0]
        self.assertEqual((seam['point'], seam['witness_checkpoint'], seam['source_receipt_sha256']),
                         ([437, 512], 'save-1040-named', trace.SAVE_HASHES[1040]))
        self.assertEqual(seam['viewport_sha256'], pointers[seam['control_pointer']]['viewport_sha256'])
        self.assertEqual(pointers[seam['control_pointer']]['bounds'], [364, 502, 510, 522])
        save = self.document['audit']['save_game']
        named = [r for r in self.locations if r['checkpoint'] == save['named_stage'] and r['kind'] == 'rectangle']
        self.assertEqual(len(named), 7)
        self.assertTrue(all(r['source_receipt_sha256'] == save['named_proof_sha256'] for r in named))
        ink, = [r for r in named if r['label'] == 'TRACE1050.SAV']
        self.assertEqual(ink['bounds'], [366, 482, 459, 491])
        self.assertIn([462, 481, 463, 492], [r['bounds'] for r in named])
        self.assertEqual((save['original_confirm_action_index'], save['preexisting_save_count']), (3973, 109))

    def test_actual_research_choice_and_original_project_site(self):
        science = self.document['audit']['science']
        trace.validate_science(science, self.stages, self.worlds)
        points = [r for r in self.locations if r['pointer'].startswith('/original_inputs/')]
        choice, = [r for r in points if r['point'] == [390, 307]]
        card, = [r for r in self.locations if r['pointer'] == choice['control_pointer']]
        self.assertEqual(card['bounds'], [275, 206, 508, 587])
        own = next(p for s in self.stages.values() if 'original-super-tensile-solids-selected' in s['id']
                   for p in self.worlds[s['world']]['native']['players'] if p['id'] == 1)
        self.assertEqual((own['research_target'], own['research_accumulated']), (31, 6))

        project = self.document['audit']['theory_of_everything']
        readings = project['readings']
        self.assertEqual([p['status']['project_location_slot'] for p in readings], [-1, 3, 3, 3])
        self.assertEqual([p['native_turn'] for p in readings], [1046, 1047, 1048, 1051])
        self.assertEqual([(p['status']['actual_queue']['project'], p['status']['actual_queue']['minerals'])
                          for p in readings], [(-88, 3763), (-88, 3502), (131, 3502), (-69, 3587)])
        for p in readings[:2]:
            bound, = [r for r in points if r['checkpoint'] == p['stage']]
            self.assertEqual((bound['point'], bound['viewport_sha256']),
                             (p['ack']['point'], p['ack']['before']['sha256']))
        queues = [r for r in self.locations if '/theory_of_everything/ordinary_native_site_queue/' in r['pointer']]
        self.assertEqual(len(queues), 6)
        self.assertEqual([(r['point'], r['actor']['native_slot']) for r in queues], [([14, 60], 3)] * 6)
        self.assertEqual([r['production_project'] for r in queues], [131, -88, 131, 155, 131, -69])
        self.assertTrue(all(r['source_receipt_sha256'] == project['source_sha256'] for r in queues))
        named = [r for r in self.locations if '/named_project_readback/' in r['pointer']]
        self.assertEqual({r['source_receipt_sha256'] for r in named}, {p['native']['sha256'] for p in readings})

    def test_original_perihelion_location_and_scoped_samples(self):
        audit = self.document['audit']['hercules']
        original = [r for r in self.locations if r['checkpoint'] == audit['stages'][1]]
        notice, = [r for r in original if r['pointer'].startswith('/original_inputs/')]
        tile, = [r for r in original if '/scoped_tiles/' in r['pointer']]
        self.assertEqual((notice['point'], tile['point'], tile['label']), ([511, 432], [3, 1], 'Observed perihelion tile'))
        self.assertEqual(tile['source_receipt_sha256'], audit['source_sha256'])
        self.assertEqual([len(s['neutral_actors']) for s in audit['native_stages']], [7, 9, 6, 6])

    def test_primary_cadence_excludes_separate_workshop_save(self):
        cadence = self.document['audit']['save_cadence']
        self.assertEqual(cadence['primary_scheduled_save_count'], 106)
        self.assertEqual(cadence['foreign_save'], {
            'name': 'OAK010.SAV', 'bytes': 296696,
            'sha256': 'a4b993106496d65bb477295844569eaaf6024ab55bd988cef2d4788fc986c859',
        })
        self.assertTrue(cadence['foreign_save_excluded_from_primary_cadence'])
        self.assertFalse(cadence['foreign_save_bytes_in_seal'])
        self.assertTrue(cadence['prior_files_byte_exact'])
        self.assertTrue(cadence['current_files_byte_exact_through_confirm'])
        wrong = deepcopy(cadence)
        wrong['primary_scheduled_save_count'] = 107
        with self.assertRaises(ValueError):
            trace.validate_cadence(wrong)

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
