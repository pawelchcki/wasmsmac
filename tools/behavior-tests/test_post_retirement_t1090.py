"""Asset-free checks for the original MY3181–3191 campaign record."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1090_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3191.json'
ARCHIVE_SHA256 = '30f075fd25af24e9f5dd75bd800ab99362876f90bcbf77aa66a419276d8a903e'


class OriginalT1090Tests(unittest.TestCase):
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
        self.assertEqual((len(self.stages), len(self.worlds)), (46, 32))
        self.assertEqual(sum(len(s['paint']) for s in self.stages.values()), 72)
        final = self.worlds[self.stages[trace.FINAL]['world']]['native']
        self.assertEqual((len(final['players']), len(final['bases']), len(final['units'])), (7, 40, 1953))
        for year in range(3181, 3192):
            self.assertEqual(len(self.stages[f'MY{year}']['research_changes']), 7)

    def test_original_save_and_physical_input_provenance(self):
        original = self.document['original_inputs']
        self.assertEqual((len(original), sum(a['action'] == 'click' for a in original)), (42, 32))
        self.assertEqual([a['native_year'] for a in original if a['action'] == 'turn-complete'], list(range(3181, 3191)))
        self.assertEqual([r['point'] for r in self.points], [a['point'] for a in original])
        linked = [r for r in self.points if 'control_pointer' in r]
        self.assertEqual(len(linked), 12)
        for entry in linked:
            control = self.by_pointer[entry['control_pointer']]
            self.assertEqual(control['checkpoint'], entry['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        seam = self.points[0]
        self.assertEqual((seam['point'], seam['witness_checkpoint']), ([437, 512], 'save-1080-named'))
        save = self.document['audit']['save_game']
        self.assertEqual((save['original_confirm_action_index'], save['preexisting_save_count']), (4287, 113))
        cadence = self.document['audit']['save_cadence']
        trace.validate_cadence(cadence)
        self.assertEqual(cadence['scheduled_primary_entries_through_confirmation'], 110)
        self.assertFalse(cadence['foreign_member_in_seal'])

    def test_actual_hail_marker_and_bound_original_radius(self):
        hail = self.document['audit']['hail']
        trace.validate_hail(hail, self.stages, self.worlds)
        self.assertEqual(hail['whole_map_solar_presence_count'], [9, 9, 7, 7, 7, 7, 7])
        missing = hail['exact_removed_solar_rows']
        self.assertEqual([p['tile'] for p in missing], [[0, 6], [3, 5]])
        losses = [r for r in self.locations if r['pointer'].startswith('/audit/hail/exact_removed_solar_rows/')]
        self.assertEqual([r['point'] for r in losses], [p['tile'] for p in missing])
        self.assertTrue(all(r['checkpoint'] == trace.HAIL and r['source_receipt_sha256'] == hail['source_sha256']
                            for r in losses))
        radius = [r for r in self.locations if r['pointer'].startswith('/audit/hail/radius_tiles/')]
        self.assertEqual([r['point'] for r in radius], hail['radius_tiles'])
        self.assertEqual(len(radius), 21)
        self.assertTrue(all(r['source_receipt_sha256'] == hail['native_radius_source']['sha256'] for r in radius))
        phases = [r for r in self.locations if '/radius_rows/' in r['pointer']]
        self.assertEqual(len(phases), 147)
        for phase in hail['ordered_sources']:
            records = [r for r in phases if r['checkpoint'] == phase['stage']]
            self.assertEqual([r['point'] for r in records], hail['radius_tiles'])
            self.assertTrue(all(r['source_receipt_sha256'] == phase['world']['sha256'] for r in records))
        click, = [r for r in self.points if r['checkpoint'] == trace.HAIL]
        self.assertEqual((click['point'], click['viewport_sha256']),
                         ([511, 432], hail['original_acknowledgement']['before_frame']['sha256']))
        self.assertEqual(self.by_pointer[click['control_pointer']]['bounds'], [182, 422, 840, 442])
        changed = deepcopy(hail)
        changed['whole_map_solar_presence_count'][2] = 9
        with self.assertRaises(ValueError):
            trace.validate_hail(changed, self.stages, self.worlds)


if __name__ == '__main__':
    unittest.main()
