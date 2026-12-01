"""Asset-free checks for the original T990–T1000 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1000_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3101.json'
ARCHIVE_SHA256 = 'd068bf578848c0b77d30b91d32d5706824a8bd284321e8401b0f5cc5caff37a3'


class OriginalT1000Tests(unittest.TestCase):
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
        self.assertEqual((len(self.stages), len(self.worlds)), (58, 42))
        self.assertEqual(sum(len(s['paint']) for s in self.stages.values()), 92)
        final = self.worlds[self.stages[trace.FINAL]['world']]['native']
        self.assertEqual((len(final['players']), len(final['bases']), len(final['units'])), (7, 40, 633))

    def test_scoped_journal_and_seam(self):
        journal = [dict(entry) for entry in self.document['original_inputs']]
        for entry in journal:
            if entry['action'] == 'turn-complete':
                entry['year'] = entry.pop('native_year')
        self.assertEqual(trace.scoped_actions(journal), trace.INPUTS)
        self.assertEqual(len(journal), 52)
        self.assertEqual(sum(a['action'] == 'click' for a in journal), 42)
        self.assertEqual([a['year'] for a in journal if a['action'] == 'turn-complete'], list(range(3091, 3101)))
        self.assertNotIn(3581, {a['index'] for a in journal})
        journal[0]['year'] = 3081
        with self.assertRaisesRegex(ValueError, 'scoped input journal'):
            trace.scoped_actions(journal)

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

    def test_native_research_choice_and_original_input_locations(self):
        by_pointer = {r['pointer']: r for r in self.locations}
        journal = [r for r in self.locations if r['pointer'].startswith('/original_inputs/')]
        self.assertEqual([r['point'] for r in journal], [entry['point'] for entry in trace.INPUTS])
        linked = [r for r in journal if 'control_pointer' in r]
        self.assertEqual(len(linked), 19)
        for entry in linked:
            control = by_pointer[entry['control_pointer']]
            self.assertEqual(entry['checkpoint'], control['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        choice, = [r for r in journal if r['checkpoint'] == trace.CHOOSER]
        self.assertEqual((choice['point'], choice['viewport_sha256'], choice['source_receipt_sha256']),
                         ([628, 313], trace.CHOOSER_FRAME, trace.RESEARCH_AUDIT_SHA))
        self.assertNotIn('control_pointer', choice)
        selected = self.worlds[self.stages[trace.SELECTED]['world']]['native']['players'][0]
        self.assertIn(15, selected['owned_tech_ids'])
        self.assertEqual((selected['research_target'], selected['research_accumulated']), (19, 0))
        wrong = deepcopy(self.document['audit']['research'])
        wrong['selection_input']['point'][0] = 630
        with self.assertRaisesRegex(ValueError, 'award audit'):
            trace.validate_research(self.stages, self.worlds, wrong)

    def test_original_haze_markets_and_city_sites(self):
        site, = [r for r in self.locations if r['checkpoint'] == trace.HAZE and '/city_witness/' in r['pointer']]
        self.assertEqual((site['point'], site['actor']['native_slot']), ([4, 38], 39))
        raw = [self.stages[key]['intake_witness'] for key in (trace.HAZE, 'MY3101')]
        self.assertEqual([r['stored_dust_cloud_word'] for r in raw], [0, 0])
        self.assertEqual([[r['intake']['energy'] for r in phase['city_stored_intakes'] if r['owner'] == 1]
                          for phase in raw], [[4, 3], [4, 2]])
        self.assertEqual([self.stages[key]['displayed_market_deadline_year'] for key in trace.MARKETS],
                         list(range(3111, 3121)))
        unknown = [s for s in self.stages.values() if s.get('input_link_status')]
        self.assertTrue(unknown)
        self.assertTrue(all(s['id'] not in {r['checkpoint'] for r in self.locations if 'control_pointer' in r}
                            for s in unknown))

    def test_four_digit_original_save_paint_and_receipt(self):
        save = self.document['audit']['save_game']
        stage = self.stages[save['named_stage']]
        paint = [r for r in self.locations if r['checkpoint'] == save['named_stage'] and r['kind'] == 'rectangle']
        self.assertEqual([r['bounds'] for r in paint], [r['bounds'] for r in stage['paint']])
        self.assertEqual(len(paint), 6)
        self.assertTrue(all(r['viewport_sha256'] == stage['source']['frame_sha256']
                            and r['source_receipt_sha256'] == save['named_proof_sha256'] for r in paint))
        ink, = [r for r in paint if r['label'] == 'TRACE1000.SAV']
        self.assertEqual(ink['bounds'], [366, 482, 459, 491])
        self.assertEqual(save['original_confirm_action_index'], 3581)
        self.assertEqual(self.stages[save['confirmed_stage']]['world'], self.stages[trace.FINAL]['world'])
        wrong = dict(save, original_confirm_action_index=3580)
        with self.assertRaisesRegex(ValueError, 'one-time save confirmation'):
            trace.validate_save(self.stages, wrong, self.document['original_inputs'])


if __name__ == '__main__':
    unittest.main()
