"""Asset-free checks for the original T1010–T1020 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1020_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3121.json'
ARCHIVE_SHA256 = '38a8a1831dbf5f0da9803454227b0ba69e131d250d951245db4bd350dd294f68'


class OriginalT1020Tests(unittest.TestCase):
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
        self.assertEqual((len(self.stages), len(self.worlds)), (48, 34))
        self.assertEqual(sum(len(s['paint']) for s in self.stages.values()), 69)
        final = self.worlds[self.stages[trace.FINAL]['world']]['native']
        self.assertEqual((len(final['players']), len(final['bases']), len(final['units'])), (7, 40, 928))

    def test_exact_original_save_frames_and_physical_inputs(self):
        journal = self.document['original_inputs']
        self.assertEqual(len(journal), 44)
        self.assertEqual(sum(a['action'] == 'click' for a in journal), 34)
        self.assertEqual([a['native_year'] for a in journal if a['action'] == 'turn-complete'], list(range(3111, 3121)))
        self.assertNotIn(3735, {a['index'] for a in journal})
        by_pointer = {r['pointer']: r for r in self.locations}
        inputs = [r for r in self.locations if r['pointer'].startswith('/original_inputs/')]
        self.assertEqual([r['point'] for r in inputs], [a['point'] for a in journal])
        linked = [r for r in inputs if 'control_pointer' in r]
        self.assertEqual(len(linked), 11)
        for entry in linked:
            control = by_pointer[entry['control_pointer']]
            self.assertEqual(entry['checkpoint'], control['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        seam = inputs[0]
        self.assertEqual((seam['point'], seam['witness_checkpoint'], seam['source_receipt_sha256']),
                         ([437, 512], 'save-1010-named-second', trace.SAVE_HASHES[1010]))
        self.assertEqual(seam['viewport_sha256'], by_pointer[seam['control_pointer']]['viewport_sha256'])
        self.assertEqual(by_pointer[seam['control_pointer']]['bounds'], [364, 502, 510, 522])
        save = self.document['audit']['save_game']
        named = [r for r in self.locations if r['checkpoint'] == save['named_stage'] and r['kind'] == 'rectangle']
        self.assertEqual(len(named), 7)
        self.assertTrue(all(r['source_receipt_sha256'] == save['named_proof_sha256'] for r in named))
        ink, = [r for r in named if r['label'] == 'TRACE1020.SAV']
        self.assertEqual(ink['bounds'], [366, 482, 459, 491])
        self.assertEqual((save['original_confirm_action_index'], save['preexisting_save_count']), (3735, 105))

    def test_three_original_reserve_pairs_preserve_measured_scope(self):
        audit = self.document['audit']['reserve']
        pairs = audit['pairs']
        self.assertEqual([p['settled_native_turn'] for p in pairs], [983, 1000, 1017])
        self.assertEqual([[p['market_witness']['faction_energy']['player:2'] for p in pair['phases']]
                          for pair in pairs], [[2768, 692], [26985, 6746], [37025, 9256]])
        self.assertEqual([[p['world_and_frame_in_seal'] for p in pair['phases']] for pair in pairs],
                         [[True, False], [True, False], [True, True]])
        wrong = deepcopy(audit)
        wrong['pairs'][2]['phases'][1]['market_witness']['faction_energy']['player:2'] += 1
        with self.assertRaisesRegex(ValueError, 'Original reserve phase'):
            trace.validate_reserve(wrong)

    def test_original_ai_census_queue_locations_and_city_intakes(self):
        audit = self.document['audit']['census']
        turns = audit['recorded_turns']
        self.assertEqual([t['matter_compression_labs'] for t in turns], list(range(128, 239, 11)))
        self.assertEqual([t['all_actor_owners']['2'] for t in (turns[0], turns[-1])], [751, 908])
        self.assertEqual([t['original_hive_actor_counts_by_design']['131'] for t in (turns[0], turns[-1])], [455, 572])
        sites = [r for r in self.locations if '/original_hive_queue_sites_for_131/' in r['pointer']]
        expected = [(f"MY{2100 + t['native_turn']}", city['tile'], city['base_slot'], city['minerals'])
                    for t in turns for city in t['original_hive_queue_sites_for_131']]
        self.assertEqual(len(sites), 161)
        self.assertEqual([(r['checkpoint'], r['point'], r['actor']['native_slot'], r['production_minerals'])
                          for r in sites], expected)
        self.assertTrue(all(r['production_project'] == 131 and r['actor']['owner_slot'] == 2
                            and r['source_receipt_sha256'] == audit['source_sha256'] for r in sites))
        intakes = [r for r in self.locations if '/original_gaian_cities/' in r['pointer']]
        self.assertEqual([(r['point'], r['intake']['energy']) for r in intakes], [([0, 38], 4), ([4, 38], 3)] * 11)
        self.assertEqual([r['source_receipt_sha256'] for r in intakes],
                         [t['original_city_readback']['sha256'] for t in turns for _ in range(2)])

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
