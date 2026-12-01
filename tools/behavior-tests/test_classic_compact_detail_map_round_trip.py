"""Check the exact original first-click boundary of the Detail Map pilot."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations


UI = Path(__file__).parent / 'ui'
CASE = UI / 'cases/classic-compact-detail-map-round-trip-pilot.json'
ARCHIVE = UI / 'observations/smac-gog-classic-compact-detail-map-round-trip.json'


class OriginalClassicCompactDetailMapRoundTripTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(ARCHIVE)
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.opening, cls.target, cls.departure = cls.output['stages']

    def test_exact_repeat_archive_and_scope(self):
        self.assertEqual(sha256(ARCHIVE.read_bytes()).hexdigest(),
                         '2711a45356e9daecc182375c2c376dfe6b01e6db1e5839219a468e8da9269fa6')
        self.assertEqual(self.record['reference']['adapter_sha256'],
                         '705555b06015fa84c8aa776f94fd14b38363602fce006cc1c8171bfe9a45e2d0')
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.output['size'], [800, 600])
        self.assertEqual(self.output['space'], 'viewport-pixels-top-left')
        self.assertEqual(self.output['sample_plan'],
                         {'initial_wait_ms': 210, 'between_samples_ms': 180, 'count': 7})
        self.assertEqual(self.output['stop'], 'second-target-paint-unavailable')

    def test_one_click_and_verified_neutral_with_retained_tooltip(self):
        self.assertEqual([stage['stage'] for stage in self.output['stages']],
                         ['opening', 'first-target', 'after-first-click-and-departure'])
        self.assertEqual(self.opening['input'], {'kind': 'pointer-move', 'point': [10, 10]})
        self.assertEqual(self.target['input'], {'kind': 'pointer-move', 'point': [763, 574]})
        self.assertEqual(self.departure['inputs'], [
            {'kind': 'left-click', 'control': 'map-display', 'point': [763, 574],
             'painted_bounds': [736, 559, 790, 590]},
            {'kind': 'pointer-move', 'point': [10, 10]},
        ])
        self.assertEqual(self.departure['verified_pointer'], [10, 10])
        self.assertEqual(self.departure['toolbar_glyph_bounds'],
                         {'globe': [736, 559, 737, 589], 'map-display': [733, 559, 773, 589]})
        self.assertEqual(self.departure['tooltip'], {
            'status': 'stable-frame-observed',
            'tooltip': {'bounds': [730, 544, 795, 558], 'glyph_bounds': [[734, 547, 790, 557]],
                        'label': 'DETAIL MAP', 'text_status': 'ocr-consensus'},
        })

    def test_settled_crops_changed_and_old_palette_was_absent(self):
        self.assertEqual(self.opening['content']['status'], 'settled')
        self.assertEqual(self.departure['content']['status'], 'settled')
        self.assertEqual(self.departure['content']['terrain_palette_bounds'], {'land': None, 'water': None})
        for name, bounds in (('pane', [556, 432, 795, 544]), ('terrain', [650, 464, 735, 512])):
            first = self.opening['content']['crops'][name]
            last = self.departure['content']['crops'][name]
            self.assertEqual(first['bounds'], bounds)
            self.assertEqual(last['bounds'], bounds)
            self.assertLessEqual(bounds[3], self.departure['tooltip']['tooltip']['bounds'][1])
            self.assertTrue(first['matches_opening'])
            self.assertFalse(last['matches_opening'])
            self.assertNotEqual(first['rgb_sha256'], last['rgb_sha256'])

    def test_full_native_world_camera_terrain_and_fixture_bytes_are_preserved(self):
        native = self.departure['native']
        self.assertEqual(self.opening['native'], {
            **native, 'size': [800, 600], 'space': 'viewport-pixels-top-left',
        })
        world = native['world']
        self.assertEqual([owner['slot'] for owner in world['players']], list(range(1, 8)))
        self.assertEqual((len(world['bases']), len(world['units'])), (6, 9))
        self.assertEqual(native['camera'], {
            'target_tile_xy': [28, 22], 'top_left_tile_xy': [19, 13],
            'pixel_origin_xy': [0, 0], 'zoom_factor': 0,
            'pixels_per_tile_xy': [96, 48], 'pixels_per_half_tile_xy': [48, 24],
        })
        self.assertEqual(native['terrain_cell_count'], 1152)
        self.assertTrue(native['fixture_bytes_preserved'])
        self.assertTrue(self.output['source']['bytes_preserved'])

    def test_locations_index_measured_detail_map_and_pointer_paths(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'ui' / 'observations'
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(locations(root, ('rectangle', 'point')))
        departure = [r for r in rows if r['checkpoint'] == self.departure['stage']]
        actual, = [r for r in departure if r['label'] == 'Detail Map click']
        self.assertEqual((actual['space'], actual['viewport_size'], actual['point']),
                         (VIEWPORT_SPACE, [800, 600], [763, 574]))
        self.assertEqual([r['point'] for r in departure if r['label'] == 'Pointer move'], [[10, 10]])
        self.assertEqual([r['bounds'] for r in departure if r['label'] == 'DETAIL MAP'],
                         [[730, 544, 795, 558], [734, 547, 790, 557]])
