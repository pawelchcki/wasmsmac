"""Check the exact twice-observed Classic compact minimap recenter."""

from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, locations


UI = Path(__file__).parent / 'ui'
CASE = UI / 'cases/classic-compact-minimap-seam-pilot.json'
ARCHIVE = UI / 'observations/smac-gog-classic-compact-minimap-recenter.json'


class OriginalClassicCompactMinimapRecenterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(ARCHIVE)
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.start, cls.west, cls.east = cls.output['trace']

    def test_exact_repeat_archive(self):
        self.assertEqual(sha256(ARCHIVE.read_bytes()).hexdigest(),
                         '14be6aff9eab15022eb8e731dd2a0092bf1d06a834c67ec5f534039baa224630')
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.output['stop'], 'both-edge-clicks-sampled')
        self.assertEqual(self.output['size'], [800, 600])
        self.assertEqual(self.output['space'], 'viewport-pixels-top-left')

    def test_live_clicks_match_previous_paint_and_recenter_the_native_camera(self):
        self.assertNotIn('input', self.start)
        for previous, current, edge, point, target, top_left, delta in (
            (self.start, self.west, 'west', [652, 497], [18, 26], [9, 17], -10),
            (self.west, self.east, 'east', [713, 489], [33, 23], [24, 14], 15),
        ):
            with self.subTest(edge=edge):
                witness = previous['minimap']['edge_witnesses'][edge]
                self.assertEqual(witness['point'], point)
                self.assertEqual(current['input'], {'kind': 'left-click', 'edge': edge, **witness})
                self.assertEqual(current['camera']['target_tile_xy'], target)
                self.assertEqual(current['camera']['top_left_tile_xy'], top_left)
                self.assertEqual(current['camera_transition'], {
                    'branch': 'target-changed-without-opposite-edge-evidence',
                    'normalized_x_endpoints': [previous['camera']['target_tile_xy'][0], target[0]],
                    'direct_x_delta_tiles': delta, 'short_wrapped_x_delta_tiles': delta,
                })
        self.assertEqual(self.start['camera']['target_tile_xy'], [28, 22])
        self.assertEqual(self.start['camera']['top_left_tile_xy'], [19, 13])

    def test_minimap_strokes_and_preserved_native_state(self):
        world = self.start['world']
        self.assertEqual([owner['slot'] for owner in world['players']], list(range(1, 8)))
        self.assertEqual((len(world['bases']), len(world['units'])), (6, 9))
        self.assertTrue(self.output['source']['bytes_preserved'])
        for sample, strokes in (
            (self.start, {'horizontal': [], 'vertical': []}),
            (self.west, {'horizontal': [[615, 478, 687, 479], [615, 510, 687, 511]],
                         'vertical': [[615, 478, 616, 511], [686, 478, 687, 511]]}),
            (self.east, {'horizontal': [[675, 472, 747, 473], [675, 504, 747, 505]],
                         'vertical': [[675, 472, 676, 505], [746, 472, 747, 505]]}),
        ):
            self.assertEqual(sample['world'], world)
            self.assertEqual(sample['map_anchors'], self.start['map_anchors'])
            self.assertEqual(sample['terrain_cell_count'], 1152)
            self.assertEqual(sample['terrain_sha256'], self.start['terrain_sha256'])
            self.assertEqual(sample['camera']['pixel_origin_xy'], [0, 0])
            self.assertEqual(sample['camera']['zoom_factor'], 0)
            self.assertEqual(sample['camera']['pixels_per_tile_xy'], [96, 48])
            self.assertEqual(sample['camera']['pixels_per_half_tile_xy'], [48, 24])
            self.assertEqual(sample['minimap']['terrain_paint_bounds'], [651, 468, 715, 503])
            self.assertEqual(sample['minimap']['white_strokes'], strokes)

    def test_locations_index_measured_strokes_actual_clicks_and_native_tile(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'ui' / 'observations'
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            indexed = list(locations(root, ('rectangle', 'point')))
        west, east = [row for row in indexed if row['pointer'].endswith('/input/point')]
        self.assertEqual([(row['space'], row['viewport_size'], row['point']) for row in (west, east)],
                         [(VIEWPORT_SPACE, [800, 600], [652, 497]), (VIEWPORT_SPACE, [800, 600], [713, 489])])
        stroke, = [row for row in indexed if row['pointer'].endswith('/minimap/white_strokes/vertical/1')
                   and row['checkpoint'] == self.east['id']]
        self.assertEqual((stroke['space'], stroke['bounds']), (VIEWPORT_SPACE, [746, 472, 747, 505]))
        target, = [row for row in indexed if row['pointer'].endswith('/camera/target_tile_xy')
                   and row['checkpoint'] == self.east['id']]
        self.assertEqual((target['space'], target['point']), (MAP_TILE, [33, 23]))
