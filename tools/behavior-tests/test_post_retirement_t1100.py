"""Asset-free checks for the original MY3191–3201 campaign record."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1100_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ARCHIVE = Path(__file__).parent / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3201.json'
ARCHIVE_SHA256 = '1e7d5f9069e2b121831fe4730070539d114099ca9f8044d5959dcd80521164f5'


class OriginalT1100Tests(unittest.TestCase):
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
        self.assertEqual((len(self.stages), len(self.worlds)), (50, 34))
        self.assertEqual(sum(len(s['paint']) for s in self.stages.values()), 85)
        final = self.worlds[self.stages[trace.FINAL]['world']]['native']
        self.assertEqual((len(final['players']), len(final['bases']), len(final['units'])), (7, 37, 1674))
        for year in range(3191, 3202):
            self.assertEqual(len(self.stages[f'MY{year}']['research_changes']), 7)

    def test_original_save_and_sole_research_choice_locations(self):
        original = self.document['original_inputs']
        self.assertEqual((len(original), sum(a['action'] == 'click' for a in original)), (45, 35))
        self.assertEqual([a['native_year'] for a in original if a['action'] == 'turn-complete'], list(range(3191, 3201)))
        self.assertEqual([r['point'] for r in self.points], [a['point'] for a in original])
        linked = [r for r in self.points if 'control_pointer' in r]
        self.assertEqual(len(linked), 14)
        for entry in linked:
            control = self.by_pointer[entry['control_pointer']]
            self.assertEqual(control['checkpoint'], entry['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        seam = self.points[0]
        self.assertEqual((seam['point'], seam['witness_checkpoint']), ([437, 512], 'save-1090-named'))
        science = self.document['audit']['science']
        trace.validate_science(science, self.stages, self.worlds)
        choice, = [r for r in linked if r['checkpoint'] == science['stages']['actual_chooser']]
        self.assertEqual((choice['point'], choice['label']), ([512, 244], 'SECRETS OF THE HUMAN BRAIN'))
        save = self.document['audit']['save_game']
        self.assertEqual((save['original_confirm_action_index'], save['preexisting_save_count']), (4366, 114))
        cadence = self.document['audit']['save_cadence']
        trace.validate_cadence(cadence)
        self.assertEqual(cadence['scheduled_primary_entries_through_confirmation'], 111)

    def test_actual_asteroid_original_site_terrain_and_intake(self):
        impact = self.document['audit']['asteroid']
        trace.validate_asteroid(impact, self.stages, self.worlds)
        notice, = [r for r in self.points if r['checkpoint'] == impact['notice']['stage']]
        self.assertEqual((notice['point'], notice['viewport_sha256']),
                         ([511, 432], impact['notice']['before_frame']['sha256']))
        self.assertEqual(self.by_pointer[notice['control_pointer']]['bounds'], [182, 422, 840, 442])
        self.assertNotEqual(notice['viewport_sha256'], impact['notice']['frame']['sha256'])
        cities = [r for r in self.locations if r['pointer'].startswith('/audit/asteroid/missing_city_records/')]
        self.assertEqual([r['point'] for r in cities], [[27, 1], [31, 1], [35, 1]])
        self.assertEqual([r['label'] for r in cities], ['Hive city slot 13', 'Proletarian Knot', 'Hive city slot 9'])
        self.assertTrue(all(r['absent_at_checkpoint'] == impact['notice']['stage'] for r in cities))
        contours = [r for r in self.locations if r['pointer'].startswith('/audit/asteroid/contour_changes/')]
        self.assertEqual(len(contours), 19)
        center, = [r for r in contours if r['point'] == [31, 1]]
        self.assertEqual((center['contour_word_before'], center['contour_word_after']), (64, 70))
        weather = [r for r in self.locations if r['pointer'].startswith('/audit/asteroid/weather/')]
        self.assertEqual([r['stored_global_dust'] for r in weather[::2]], [0, 10, 9, 8, 7])
        self.assertEqual([r['intake'][2] for r in weather[:4]], [4, 3, 3, 2])
        self.assertEqual(impact['maximum_observed_actors']['value'], 2048)
        changed = deepcopy(impact)
        changed['maximum_observed_actors']['value'] = 2047
        with self.assertRaises(ValueError):
            trace.validate_asteroid(changed, self.stages, self.worlds)


if __name__ == '__main__':
    unittest.main()
