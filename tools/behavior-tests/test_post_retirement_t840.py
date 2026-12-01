"""Asset-free checks for the original T830–T840 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace import post_retirement_t840_extract as trace

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2941.json')


class OriginalT840Tests(unittest.TestCase):
    def test_contour_diff_separates_other_native_tile_changes(self):
        a = [0, 24, 28, 97, 64, 1, 254, 2, 2, 0, 0]
        b = [1, 25, 27, 97, 64, 1, 254, 2, 2, 0, 0]
        after_a, after_b = a.copy(), b.copy()
        after_a[4] = 92
        after_b[6] = 255
        self.assertEqual(trace.compare_terrain([a, b], [after_b, after_a]),
                         ([{'tile': [24, 28], 'contour_word_before': 64, 'contour_word_after': 92}], 2))
        with self.assertRaises(ValueError):
            trace.compare_terrain([a, b], [after_a, after_a])
        with self.assertRaises(ValueError):
            trace.compare_terrain([a, b], [after_a])

    def test_contour_audit_rejects_relabelled_coordinates_and_values(self):
        rows = [{'tile': [x, y], 'contour_word_before': a, 'contour_word_after': b}
                for x, y, a, b in trace.CONTOURS]
        trace.validate_contours(rows)
        for key, value in (('tile', [26, 28]), ('contour_word_before', 63), ('contour_word_after', 93)):
            changed = deepcopy(rows)
            changed[0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                trace.validate_contours(changed)

    def test_consecutive_click_links_respect_distinct_native_clocks_and_bounds(self):
        stages = {identity: {'paint': [trace.row(element, 'OK', bounds)]}
                  for (_, identity, element), bounds in zip(
                      trace.LINKS, (trace.REFINERY_OK, trace.ASTEROID_OK), strict=True)}
        self.assertEqual([link['stage'] for link in trace.action_links(stages, trace.INPUTS)],
                         [trace.COMPLETION, trace.ASTEROID])
        self.assertEqual([trace.NAMED[i][0] for i in (trace.COMPLETION, trace.ASTEROID)], [839, 840])
        self.assertEqual([a['native_year'] for a in trace.INPUTS], [2940, 2940])
        wrong = deepcopy(trace.INPUTS)
        wrong[0]['point'] = wrong[1]['point']
        with self.assertRaises(ValueError):
            trace.action_links(stages, wrong)

    def test_rejects_shared_and_symlink_roots_before_reading(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            root = Path(tmp)
            shared = root / 'shared'
            shared.mkdir()
            shared.chmod(0o755)
            alias = root / 'alias'
            alias.symlink_to(shared, target_is_directory=True)
            for path in (shared, alias):
                with self.subTest(path=path.name), self.assertRaisesRegex(ValueError, 'owner-only'):
                    trace.project(path)

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), '77989a1fbd62a8ed201bc17721426cdbc7f68141b252440cd936e182ad357b5d')
        doc = json.loads(data)
        trace.validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())

    def test_locations_keep_exact_contours_city_sites_and_installed_refinery(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        contours = [row for row in rows if row['label'] == 'Changed native contour']
        self.assertEqual([(tuple(row['point']), row['contour_word_before'], row['contour_word_after']) for row in contours],
                         [((x, y), before, after) for x, y, before, after in trace.CONTOURS])
        self.assertTrue(all((row['space'], row['previous_checkpoint'], row['checkpoint']) ==
                            (MAP_TILE, trace.COMPLETION, trace.ASTEROID) for row in contours))
        removed = [row for row in rows if '/removed_sites/' in row['pointer']]
        self.assertEqual({tuple(row['point']) for row in removed}, trace.REMOVED_TILES)
        self.assertTrue(all(row['checkpoint'] == trace.COMPLETION and row['absent_at_checkpoint'] == trace.ASTEROID
                            and row['historical_name_year'] == 2741 for row in removed))
        project = [row for row in rows if row['label'] == 'The Living Refinery']
        self.assertEqual([(row['point'], row['project_location_slot']) for row in project],
                         [([17, 13], 30), ([17, 13], 26), ([17, 13], 26), ([17, 13], 26)])
        intake = [row for row in rows if '/dust_cloud/city_stored_intakes/' in row['pointer']]
        self.assertEqual(len(intake), 123)
        self.assertTrue(all(row['space'] == MAP_TILE for row in intake))
        clicks = [(row['checkpoint'], row['point']) for row in rows
                  if row['space'] == VIEWPORT_SPACE and 'control_pointer' in row]
        self.assertEqual(clicks, [(trace.COMPLETION, [511, 498]), (trace.ASTEROID, [511, 432])])


if __name__ == '__main__':
    unittest.main()
