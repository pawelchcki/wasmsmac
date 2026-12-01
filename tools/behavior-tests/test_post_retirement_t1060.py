"""Asset-free checks for the original MY3151–3161 campaign record."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1060_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3161.json'
ARCHIVE_SHA256 = 'dddb18fbdc71188e03fdc51e468cadd0e49c0006254af531f4fd488aba171d46'


class OriginalT1060Tests(unittest.TestCase):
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

    def test_exact_owner_archive_and_original_worlds(self):
        self.assertEqual(sha256(self.encoded).hexdigest(), ARCHIVE_SHA256)
        self.assertEqual(self.encoded, (json.dumps(self.document, indent=2) + '\n').encode())
        trace.validate(self.document)
        self.assertEqual((len(self.stages), len(self.worlds)), (46, 32))
        self.assertEqual(sum(len(s['paint']) for s in self.stages.values()), 70)
        final = self.worlds[self.stages[trace.FINAL]['world']]['native']
        self.assertEqual((len(final['players']), len(final['bases']), len(final['units'])), (7, 40, 1521))
        for year in range(3151, 3162):
            self.assertEqual(len(self.stages[f'MY{year}']['research_changes']), 7)

    def test_input_locations_and_genuine_save_boundaries(self):
        original = self.document['original_inputs']
        self.assertEqual((len(original), sum(a['action'] == 'click' for a in original)), (42, 32))
        self.assertEqual([a['native_year'] for a in original if a['action'] == 'turn-complete'], list(range(3151, 3161)))
        by_pointer = {r['pointer']: r for r in self.locations}
        points = [r for r in self.locations if r['pointer'].startswith('/original_inputs/')]
        self.assertEqual([r['point'] for r in points], [a['point'] for a in original])
        linked = [r for r in points if 'control_pointer' in r]
        self.assertEqual(len(linked), 12)
        for entry in linked:
            control = by_pointer[entry['control_pointer']]
            self.assertEqual(control['checkpoint'], entry['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        seam = points[0]
        self.assertEqual((seam['point'], seam['witness_checkpoint']), ([437, 512], trace.PRIOR_NAMED))
        self.assertEqual(by_pointer[seam['control_pointer']]['bounds'], [364, 502, 510, 522])
        save = self.document['audit']['save_game']
        named = [r for r in self.locations if r['checkpoint'] == save['named_stage'] and r['kind'] == 'rectangle']
        ink, = [r for r in named if r['label'] == 'TRACE1060.SAV']
        self.assertEqual(ink['bounds'], [366, 482, 459, 491])
        self.assertTrue(all(r['source_receipt_sha256'] == save['named_proof_sha256'] for r in named))
        self.assertEqual(save['original_confirm_action_index'], 4047)
        self.assertNotIn(4047, {a['index'] for a in original})
        self.assertNotIn('filename-caret', {p['id'] for p in self.stages[save['named_stage']]['paint']})

    def test_original_market_counterexample(self):
        reserve = self.document['audit']['reserve']
        trace.validate_reserve(reserve, self.stages)
        self.assertEqual([p['all_faction_treasury']['player:2'] for p in reserve['phases']], [127071, 31785])
        self.assertEqual(reserve['floor_quarter_of_observed_pending'], 31767)
        self.assertEqual(reserve['actual_settled_minus_floor_quarter'], 18)
        bad = deepcopy(reserve)
        bad['actual_settled_minus_floor_quarter'] = 0
        with self.assertRaises(ValueError):
            trace.validate_reserve(bad, self.stages)

    def test_original_local_facility_location(self):
        audit = self.document['audit']['survey_pods']
        trace.validate_horde(audit, self.stages, self.worlds)
        rows = [r for r in self.locations if r['pointer'].startswith('/audit/survey_pods/observations/0/terminal_city/')]
        facility, = [r for r in rows if r.get('facility_id') == 41]
        self.assertEqual((facility['point'], facility['actor']), ([19, 5], {'kind': 'base', 'owner_slot': 2, 'native_slot': 20}))
        self.assertEqual(facility['source_receipt_sha256'], audit['installed_facilities_source']['sha256'])
        observation, = audit['observations']
        queues = [r for r in self.locations if '/production_queues/' in r['pointer']]
        self.assertEqual([r['checkpoint'] for r in queues], observation['stages'])
        self.assertEqual([(r['point'], r['actor']) for r in queues], [(facility['point'], facility['actor'])] * 4)
        self.assertEqual([(r['production_project'], r['production_minerals']) for r in queues],
                         [(-41, 140), (-41, 16), (-30, 29), (133, 71)])
        self.assertEqual([r['source_receipt_sha256'] for r in queues],
                         [p['source']['sha256'] for p in observation['native_city_boundaries']])
        self.assertEqual(observation['next_original_view']['sha256'],
                         observation['original_acknowledgement']['actual_after_frame']['sha256'])

    def test_separate_workshop_save_excluded_from_original_cadence(self):
        evidence = self.document['audit']['save_cadence']
        trace.validate_inventory(evidence)
        self.assertEqual(evidence['primary_scheduled_save_count'], 107)
        self.assertEqual(evidence['foreign_save']['name'], 'OAK010.SAV')
        self.assertFalse(evidence['foreign_save_bytes_in_seal'])
        self.assertTrue(evidence['foreign_save_excluded_from_primary_cadence'])
        self.assertTrue(evidence['current_files_byte_exact_through_confirm'])
        bad = deepcopy(evidence)
        bad['primary_scheduled_save_count'] = 108
        with self.assertRaises(ValueError):
            trace.validate_inventory(bad)


if __name__ == '__main__':
    unittest.main()
