"""Check the exact twice-observed original Classic compact toolbar clicks."""

from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, locations


UI = Path(__file__).parent / 'ui'
CASE = UI / 'cases/classic-compact-map-toolbar-pilot.json'
ARCHIVE = UI / 'observations/smac-gog-classic-compact-map-toolbar.json'
OPENING_GLYPHS = {'globe': [680, 558, 734, 590], 'map-display': [736, 559, 790, 590]}


class OriginalClassicCompactMapToolbarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(ARCHIVE)
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.branches = cls.output['branches']

    def test_exact_repeat_archive(self):
        self.assertEqual(sha256(ARCHIVE.read_bytes()).hexdigest(),
                         '4a51de7f39d2bb89e0fa32a7068359a73c1e65d6a0e9cce2d554febae49c457d')
        self.assertEqual(self.record['reference']['adapter_sha256'],
                         '403def3874b88d572e7d63da49b3882799f833ab509ce757e336b7c967205d0f')
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.output['size'], [800, 600])
        self.assertEqual(self.output['space'], 'viewport-pixels-top-left')
        self.assertEqual(set(self.branches), {'globe', 'map-display'})

    def test_clicks_and_scoped_paint(self):
        for control, point, changed, land, water, glyphs in (
            ('globe', [707, 574], [674, 544, 739, 558], [651, 468, 707, 501],
             [655, 472, 715, 503], OPENING_GLYPHS),
            ('map-display', [763, 574], [556, 433, 795, 590], None, None,
             {'globe': [736, 559, 737, 589], 'map-display': [733, 559, 773, 589]}),
        ):
            with self.subTest(control=control):
                branch = self.branches[control]
                self.assertEqual(branch['opening']['toolbar_glyph_bounds'], OPENING_GLYPHS)
                self.assertEqual(branch['input'], {'kind': 'left-click', 'control': control,
                                                  'point': point, 'painted_bounds': OPENING_GLYPHS[control]})
                self.assertEqual(branch['after_click']['paint'], {
                    'changed_pixel_bounds': {'lower-right': changed},
                    'toolbar_glyph_bounds': glyphs,
                    'lower_pane_paint': {'land_bounds': land, 'water_bounds': water,
                                         'white_strokes': {'horizontal': [], 'vertical': []}},
                    'surface_identity': 'unqualified',
                })

    def test_native_world_camera_terrain_and_fixture_bytes_are_preserved(self):
        opening = self.branches['globe']['opening']
        world = opening['world']
        self.assertEqual([owner['slot'] for owner in world['players']], list(range(1, 8)))
        self.assertEqual((len(world['bases']), len(world['units'])), (6, 9))
        self.assertTrue(self.output['source']['bytes_preserved'])
        camera = {'target_tile_xy': [28, 22], 'top_left_tile_xy': [19, 13],
                  'pixel_origin_xy': [0, 0], 'zoom_factor': 0,
                  'pixels_per_tile_xy': [96, 48], 'pixels_per_half_tile_xy': [48, 24]}
        for branch in self.branches.values():
            self.assertFalse(branch['after_click']['camera_changed'])
            for sample in (branch['opening'], branch['after_click']):
                self.assertEqual(sample['world'], world)
                self.assertEqual(sample['camera'], camera)
                self.assertEqual(sample['terrain_cell_count'], 1152)
                self.assertEqual(sample['terrain_sha256'], opening['terrain_sha256'])
                self.assertTrue(sample['fixture_bytes_preserved'])

    def test_locations_index_each_toolbar_hit_paint_change_and_native_camera(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'ui' / 'observations'
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            indexed = list(locations(root, ('rectangle', 'point')))
        for control, point, bounds in (
            ('globe', [707, 574], [674, 544, 739, 558]),
            ('map-display', [763, 574], [556, 433, 795, 590]),
        ):
            with self.subTest(control=control):
                click, = [row for row in indexed if row['checkpoint'] == f'{control}-input'
                          and row['pointer'].endswith('/input/point')]
                self.assertEqual((click['space'], click['viewport_size'], click['point']),
                                 (VIEWPORT_SPACE, [800, 600], point))
                after = [row for row in indexed if row['checkpoint'] == f'{control}-after-click']
                change, = [row for row in after if row['pointer'].endswith('/changed_pixel_bounds/lower-right')]
                target, = [row for row in after if row['pointer'].endswith('/camera/target_tile_xy')]
                self.assertEqual((change['space'], change['bounds'], target['space'], target['point']),
                                 (VIEWPORT_SPACE, bounds, MAP_TILE, [28, 22]))
