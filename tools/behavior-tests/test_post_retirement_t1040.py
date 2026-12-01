"""Asset-free checks for the original T1030–T1040 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1040_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3141.json'
ARCHIVE_SHA256 = '2eefe890f7dbce0ca44d3cdd47465150e8978540453e90fdd480d61086e92d61'


class OriginalT1040Tests(unittest.TestCase):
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
        self.assertEqual((len(self.stages), len(self.worlds)), (46, 32))
        self.assertEqual(sum(len(s['paint']) for s in self.stages.values()), 73)
        final = self.worlds[self.stages[trace.FINAL]['world']]['native']
        self.assertEqual((len(final['players']), len(final['bases']), len(final['units'])), (7, 40, 1310))
        gaia = final['players'][0]
        self.assertEqual((gaia['research_target'], gaia['research_accumulated']), (20, 209))

    def test_actual_save_frames_and_physical_inputs(self):
        source = self.document['original_inputs']
        self.assertEqual(len(source), 42)
        self.assertEqual(sum(a['action'] == 'click' for a in source), 32)
        self.assertEqual([a['native_year'] for a in source if a['action'] == 'turn-complete'], list(range(3131, 3141)))
        self.assertNotIn(3892, {a['index'] for a in source})
        pointers = {r['pointer']: r for r in self.locations}
        actual = [r for r in self.locations if r['pointer'].startswith('/original_inputs/')]
        self.assertEqual([r['point'] for r in actual], [a['point'] for a in source])
        linked = [r for r in actual if 'control_pointer' in r]
        self.assertEqual(len(linked), 12)
        for entry in linked:
            control = pointers[entry['control_pointer']]
            self.assertEqual(control['checkpoint'], entry['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        seam = actual[0]
        self.assertEqual((seam['point'], seam['witness_checkpoint'], seam['source_receipt_sha256']),
                         ([437, 512], 'save-1030-named', trace.SAVE_HASHES[1030]))
        self.assertEqual(seam['viewport_sha256'], pointers[seam['control_pointer']]['viewport_sha256'])
        self.assertEqual(pointers[seam['control_pointer']]['bounds'], [364, 502, 510, 522])
        save = self.document['audit']['save_game']
        named = [r for r in self.locations if r['checkpoint'] == save['named_stage'] and r['kind'] == 'rectangle']
        self.assertEqual(len(named), 7)
        self.assertTrue(all(r['source_receipt_sha256'] == save['named_proof_sha256'] for r in named))
        ink, = [r for r in named if r['label'] == 'TRACE1040.SAV']
        self.assertEqual(ink['bounds'], [366, 482, 459, 491])
        self.assertIn([462, 481, 463, 492], [r['bounds'] for r in named])
        self.assertEqual((save['original_confirm_action_index'], save['preexisting_save_count']), (3892, 107))

    def test_population_hud_is_original_measured_text_at_four_city_sites(self):
        audit = self.document['audit']['population_boundary']
        stage = self.stages[audit['paint_stage']]
        hud = [p for p in stage['paint'] if p['id'].startswith('population-hud')]
        self.assertEqual([(p['role'], p['bounds']) for p in hud],
                         [('text', [294, 588, 723, 599]), ('text', [294, 602, 331, 611])])
        indexed = [r for r in self.locations if r['checkpoint'] == stage['id']
                   and r.get('bounds') in [p['bounds'] for p in hud]]
        self.assertEqual([(r['role'], r['bounds']) for r in indexed], [(p['role'], p['bounds']) for p in hud])
        by_key = {r['pointer']: r for r in self.locations}
        control_bounds = [by_key[r['control_pointer']]['bounds'] for r in self.locations if 'control_pointer' in r]
        self.assertTrue(all(p['bounds'] not in control_bounds for p in hud))
        samples = [r for r in self.locations if '/audit/population_boundary/native_city_boundaries/' in r['pointer']]
        self.assertEqual([(r['point'], r['population'], r['actor']['native_slot']) for r in samples], [([0, 38], 14, 38)] * 4)
        self.assertEqual([r['checkpoint'] for r in samples], [r['stage'] for r in audit['native_city_boundaries']])
        stocks = [row['city']['raw_nutrients'] for row in audit['native_city_boundaries']]
        self.assertEqual(stocks, [66, 66, 80, 94])
        checked = [r for r in self.locations if '/audit/population_boundary/terminal_city/' in r['pointer']]
        self.assertEqual([(r['facility_id'], r['installed'], r['point']) for r in checked],
                         [(24, True, [0, 38]), (25, False, [0, 38])])
        self.assertTrue(all(r['source_receipt_sha256'] == audit['facility_source']['sha256'] for r in checked))

    def test_yang_mine_facility_and_original_reserve_counterexample(self):
        audit = self.document['audit']['survey_pods']
        pod, = audit['observations']
        self.assertEqual([(q['project'], q['minerals']) for q in pod['production_queues']],
                         [(-41, 130), (-41, 3), (-30, 17)])
        site, = [r for r in self.locations if '/audit/survey_pods/' in r['pointer'] and r.get('facility_id') == 41]
        self.assertEqual((site['point'], site['actor']['native_slot'], site['actor']['owner_slot']), ([21, 9], 29, 2))
        notice, = [r for r in self.locations if '/original_builders/' in r['pointer'] and r['checkpoint'] == pod['stages'][1]]
        self.assertEqual((notice['point'], notice['source_receipt_sha256']), ([21, 9], audit['source_sha256']))
        ack, = [r for r in self.locations if '/original_inputs/' in r['pointer'] and r['checkpoint'] == pod['stages'][1]]
        self.assertEqual((ack['point'], ack['viewport_sha256']), ([511, 432], pod['notice_frame']['sha256']))
        reserve = self.document['audit']['reserve']
        pending, settled = (self.stages[key] for key in reserve['current_stages'])
        self.assertEqual([s['native']['turn'] for s in (pending, settled)], [1033, 1034])
        self.assertEqual([s['market_witness']['faction_energy']['player:2'] for s in (pending, settled)], [48758, 48758])
        self.assertEqual([s['market_witness']['faction_market_native_fields']['player:2'] for s in (pending, settled)],
                         [{'deadline_turn': 1053, 'stake': 1000}] * 2)
        wrong = deepcopy(self.document)
        wrong['audit']['reserve']['current_stages'].reverse()
        with self.assertRaises(ValueError):
            trace.validate(wrong)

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
