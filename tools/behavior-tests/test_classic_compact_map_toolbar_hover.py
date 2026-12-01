"""Verify the exact original Classic compact toolbar hover archive."""

from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations


UI = Path(__file__).parent / 'ui'
CASE = UI / 'cases/classic-compact-map-toolbar-hover-pilot.json'
ARCHIVE = UI / 'observations/smac-gog-classic-compact-map-toolbar-hover.json'


class OriginalClassicCompactMapToolbarHoverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(ARCHIVE)
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.branches = cls.output['branches']

    def test_exact_repeat_archive_and_sample_plan(self):
        self.assertEqual(sha256(ARCHIVE.read_bytes()).hexdigest(),
                         '26741c0fe515bd0c9689e10d08f491cc53687fd0ac2ba7df6754faf7f0e46bfe')
        self.assertEqual(self.record['reference']['adapter_sha256'],
                         '07da58881f1a1a35d70aa6bf9281e9db8c5afc93b9db38eefdd6e0744d0b652a')
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.output['size'], [800, 600])
        self.assertEqual(self.output['space'], 'viewport-pixels-top-left')
        self.assertEqual(self.output['sample_plan'],
                         {'initial_wait_ms': 210, 'between_samples_ms': 180, 'count': 7})
        self.assertEqual(set(self.branches), {'globe', 'map-display'})

    def test_pointer_only_tooltips_and_measured_departure(self):
        for control, point, face, label, frame, glyph in (
            ('globe', [707, 574], [680, 558, 734, 590],
             'WORLD MAP', [674, 544, 739, 558], [677, 547, 734, 557]),
            ('map-display', [763, 574], [736, 559, 790, 590],
             'DETAIL MAP', [730, 544, 795, 558], [734, 547, 790, 557]),
        ):
            with self.subTest(control=control):
                branch = self.branches[control]
                self.assertEqual(set(branch), {'opening', 'hover_input', 'hover', 'departure_input', 'departure'})
                self.assertEqual(branch['opening']['toolbar_glyph_bounds'][control], face)
                self.assertEqual(branch['hover_input'], {
                    'kind': 'pointer-move', 'point': point, 'control': control, 'painted_bounds': face,
                })
                self.assertEqual(branch['departure_input'], {'kind': 'pointer-move', 'point': [10, 10]})
                self.assertEqual(branch['hover']['verified_pointer'], point)
                self.assertEqual(branch['hover']['status'], 'stable-frame-observed')
                self.assertEqual(branch['hover']['tooltip'], {
                    'label': label, 'text_status': 'ocr-consensus', 'bounds': frame, 'glyph_bounds': [glyph],
                })
                self.assertEqual(branch['departure']['verified_pointer'], [10, 10])
                self.assertEqual(branch['departure']['status'], 'hover-frame-cleared-and-paint-restored')
                self.assertIsNone(branch['departure']['tooltip'])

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
            for sample in (branch['opening'], branch['hover']['native'], branch['departure']['native']):
                self.assertEqual(sample['world'], world)
                self.assertEqual(sample['camera'], camera)
                self.assertEqual(sample['terrain_cell_count'], 1152)
                self.assertEqual(sample['terrain_sha256'], opening['terrain_sha256'])
                self.assertTrue(sample['fixture_bytes_preserved'])

    def test_locations_index_each_tooltip_frame_and_pointer_departure(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'ui' / 'observations'
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            indexed = list(locations(root, ('rectangle', 'point')))
        for control, point, bounds in (
            ('globe', [707, 574], [674, 544, 739, 558]),
            ('map-display', [763, 574], [730, 544, 795, 558]),
        ):
            with self.subTest(control=control):
                hover, = [row for row in indexed if row['checkpoint'] == f'{control}-hover-input'
                          and row['pointer'].endswith('/hover_input/point')]
                departure, = [row for row in indexed if row['checkpoint'] == f'{control}-departure-input'
                              and row['pointer'].endswith('/departure_input/point')]
                frame, = [row for row in indexed if row['checkpoint'] == f'{control}-hover'
                          and row['pointer'].endswith('/tooltip/bounds')]
                self.assertEqual((hover['space'], hover['viewport_size'], hover['point'], departure['point']),
                                 (VIEWPORT_SPACE, [800, 600], point, [10, 10]))
                self.assertEqual((frame['space'], frame['bounds']), (VIEWPORT_SPACE, bounds))
