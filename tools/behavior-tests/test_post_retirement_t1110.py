"""Asset-free checks for the original MY3201–3211 campaign record."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1110_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3211.json'
ARCHIVE_SHA256 = 'f777b441fc205cb6f6531f7db1a2a9a4c3e50761ed76974e1fec7893552a9545'


class OriginalT1110Tests(unittest.TestCase):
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
        self.assertEqual((len(self.stages), len(self.worlds)), (45, 32))
        self.assertEqual(sum(len(s['paint']) for s in self.stages.values()), 72)
        final = self.worlds[self.stages[trace.FINAL]['world']]['native']
        self.assertEqual((len(final['players']), len(final['bases']), len(final['units'])), (7, 37, 1837))
        for year in range(3201, 3212):
            self.assertEqual(len(self.stages[f'MY{year}']['research_changes']), 7)

    def test_original_save_and_ordinary_journal_cadence(self):
        original = self.document['original_inputs']
        self.assertEqual((len(original), sum(a['action'] == 'click' for a in original)), (40, 30))
        self.assertEqual([a['native_year'] for a in original if a['action'] == 'turn-complete'], list(range(3201, 3211)))
        self.assertEqual([r['point'] for r in self.points], [a['point'] for a in original])
        self.assertEqual(len([r for r in self.points if 'control_pointer' in r]), 12)
        seam = self.points[0]
        self.assertEqual((seam['point'], seam['witness_checkpoint']), ([437, 512], 'save-1100-named'))
        save = self.document['audit']['save_game']
        self.assertEqual((save['original_confirm_action_index'], save['preexisting_save_count']), (4439, 115))
        cadence = self.document['audit']['save_cadence']
        trace.validate_cadence(cadence)
        self.assertEqual(cadence['scheduled_primary_entries_through_confirmation'], 112)

    def test_dust_clears_before_observed_energy_restoration(self):
        weather = self.document['audit']['dust']
        trace.validate_dust(weather, self.stages, self.worlds)
        epochs = [r for r in self.locations if r['pointer'].startswith('/audit/dust/settled_weather/')]
        self.assertEqual(len(epochs), 22)
        self.assertEqual([r['stored_global_dust'] for r in epochs[::2]], [7, 6, 5, 4, 3, 2, 1, 0, 0, 0, 0])
        self.assertEqual([r['intake'][2] for r in epochs[12:16]], [3, 2, 4, 3])
        original = self.stages[weather['notice']['stage']]['intake_witness']['city_stored_intakes']
        self.assertEqual([(r['tile'], r['intake']['energy']) for r in original if r['owner'] == 1],
                         [([0, 38], 3), ([4, 38], 2)])

    def test_recovery_keeps_original_transport_separate_and_measured(self):
        audit = self.document['audit']['recovery']
        trace.validate_recovery(audit, self.stages, self.document['original_inputs'])
        actions = [r for r in self.locations if 'transport_message' in r]
        self.assertEqual([(a['transport_message'], a['point']) for a in actions], [(10, [511, 452]), (11, [675, 482])])
        self.assertTrue(all('journal_index' not in a for a in actions))
        self.assertEqual([self.by_pointer[a['control_pointer']]['bounds'] for a in actions],
                         [[183, 442, 838, 462], [514, 472, 838, 492]])
        for action in actions:
            control = self.by_pointer[action['control_pointer']]
            self.assertEqual((action['checkpoint'], action['viewport_sha256']),
                             (control['checkpoint'], control['viewport_sha256']))
        paint = [r for r in self.locations if r['pointer'].startswith('/audit/recovery/riot_views/')]
        self.assertEqual(len(paint), 26)
        self.assertEqual([r['label'] for r in paint if r.get('selected')], ['ZOOM TO BASE CONTROL', 'PROCEED'])
        self.assertEqual(audit['restoration']['save_files_unchanged'], 123)
        self.assertEqual([(r['bytes'], r['disagreements']) for r in audit['mapped_spans']],
                         [(2506752, 0), (102400, 879), (270336, 0)])
        altered = deepcopy(audit)
        altered['transport_controls'][-1]['journal_index'] = 4385
        with self.assertRaises(ValueError):
            trace.validate_recovery(altered, self.stages, self.document['original_inputs'])


if __name__ == '__main__':
    unittest.main()
