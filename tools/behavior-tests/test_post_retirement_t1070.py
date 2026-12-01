"""Asset-free checks for the original MY3161–3171 campaign record."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1070_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3171.json'
ARCHIVE_SHA256 = 'd069452f86f5f5be37dec840add233d9431253be78e5d76c54e2fa844564ba1e'


class OriginalT1070Tests(unittest.TestCase):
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
        cls.points = [r for r in cls.locations if r['pointer'].startswith('/original_inputs/')]
        cls.by_pointer = {r['pointer']: r for r in cls.locations}

    def test_exact_owner_archive_and_original_worlds(self):
        self.assertEqual(sha256(self.encoded).hexdigest(), ARCHIVE_SHA256)
        self.assertEqual(self.encoded, (json.dumps(self.document, indent=2) + '\n').encode())
        trace.validate(self.document)
        self.assertEqual((len(self.stages), len(self.worlds)), (54, 38))
        self.assertEqual(sum(len(s['paint']) for s in self.stages.values()), 99)
        final = self.worlds[self.stages[trace.FINAL]['world']]['native']
        self.assertEqual((len(final['players']), len(final['bases']), len(final['units'])), (7, 40, 1661))
        for year in range(3161, 3172):
            self.assertEqual(len(self.stages[f'MY{year}']['research_changes']), 7)

    def test_physical_journal_and_seam(self):
        original = self.document['original_inputs']
        self.assertEqual((len(original), sum(a['action'] == 'click' for a in original)), (49, 39))
        self.assertEqual([a['native_year'] for a in original if a['action'] == 'turn-complete'], list(range(3161, 3171)))
        self.assertEqual([r['point'] for r in self.points], [a['point'] for a in original])
        linked = [r for r in self.points if 'control_pointer' in r]
        self.assertEqual(len(linked), 19)
        for entry in linked:
            control = self.by_pointer[entry['control_pointer']]
            self.assertEqual(control['checkpoint'], entry['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        seam = self.points[0]
        self.assertEqual((seam['point'], seam['witness_checkpoint']), ([437, 512], 'save-1060-named'))
        self.assertEqual(self.by_pointer[seam['control_pointer']]['bounds'], [364, 502, 510, 522])

    def test_original_research_choice_and_current_save(self):
        science = self.document['audit']['science']
        trace.validate_science(science, self.stages, self.worlds)
        choice, = [r for r in self.points if r['point'] == [153, 312]]
        self.assertEqual(self.by_pointer[choice['control_pointer']]['bounds'], [40, 206, 271, 587])
        self.assertEqual(choice['label'], 'FRICTIONLESS SURFACES')
        save = self.document['audit']['save_game']
        named = [r for r in self.locations if r['checkpoint'] == save['named_stage'] and r['kind'] == 'rectangle']
        ink, = [r for r in named if r['label'] == 'TRACE1070.SAV']
        self.assertEqual(ink['bounds'], [366, 482, 459, 491])
        self.assertTrue(all(r['source_receipt_sha256'] == save['named_proof_sha256'] for r in named))
        self.assertEqual((save['original_confirm_action_index'], save['preexisting_save_count']), (4134, 111))
        cadence = self.document['audit']['save_cadence']
        trace.validate_cadence(cadence)
        self.assertEqual(cadence['scheduled_primary_entries_through_confirmation'], 108)
        self.assertFalse(cadence['foreign_member_in_seal'])

    def test_original_event_site_locations_and_production_boundaries(self):
        events = self.document['audit']['events']
        trace.validate_events(events, self.stages, self.worlds)
        orbitals = [r for r in self.locations if r['pointer'].startswith('/audit/events/society_grid/')]
        self.assertEqual([(r['point'], r['actor']['native_slot']) for r in orbitals], [([17, 13], 26)] * 9)
        self.assertEqual([r['production_project'] for r in orbitals], [131, -65, -66, -66, -66, -67, -67, -67, 131])
        self.assertEqual([r['source_receipt_sha256'] for r in orbitals],
                         [c['sha256'] for phase in events['society_grid'] for c in phase['original_checkpoints']])
        tubes = [r for r in self.locations if r['pointer'].startswith('/audit/events/discipline_tubes/')]
        self.assertEqual([(r['point'], r['actor']['native_slot']) for r in tubes], [([9, 1], 32)] * 3)
        self.assertEqual([r['production_minerals'] for r in tubes], [158, 5, 19])
        elevator = [r for r in self.locations if '/named_project_readback/' in r['pointer']]
        self.assertEqual([(r['point'], r['label']) for r in elevator], [([14, 60], 'The Space Elevator production')] * 2)
        self.assertEqual([r['source_receipt_sha256'] for r in elevator],
                         [p['native_source']['sha256'] for p in events['space_elevator']['native_readbacks']])
        self.assertEqual([len(s['neutral_actors']) for s in events['hercules']['actor_native_samples']], [2, 4, 3, 2])
        changed = deepcopy(events)
        changed['space_elevator']['native_readbacks'][1]['status']['project_location_slot'] = 3
        with self.assertRaises(ValueError):
            trace.validate_events(changed, self.stages, self.worlds)


if __name__ == '__main__':
    unittest.main()
