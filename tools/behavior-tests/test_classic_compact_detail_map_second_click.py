"""Verify the exact original Classic compact Detail Map second-click observation."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations


UI = Path(__file__).parent / 'ui'
CASE = UI / 'cases/classic-compact-detail-map-second-click-pilot.json'
ARCHIVE = UI / 'observations/smac-gog-classic-compact-detail-map-second-click.json'


class OriginalClassicCompactDetailMapSecondClickTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(ARCHIVE)
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.opening, cls.first_target, cls.first, cls.second_target, cls.second = cls.output['stages']

    def test_exact_repeat_archive_and_scope(self):
        self.assertEqual(sha256(ARCHIVE.read_bytes()).hexdigest(),
                         'e3f52d70729e8815aa6ab42dcc65f3a269b442ee96f83a8d43319b40bf597621')
        self.assertEqual(self.record['reference']['adapter_sha256'],
                         'bbc4906931ae7015d0e78b82c0e5f3bd109abfc2c56545a518202b4bcb9b3229')
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.output['size'], [800, 600])
        self.assertEqual(self.output['space'], 'viewport-pixels-top-left')
        self.assertEqual(self.output['sample_plan'],
                         {'initial_wait_ms': 210, 'between_samples_ms': 180, 'count': 7})
        self.assertEqual(self.output['stop'], 'second-click-sampled')
        self.assertEqual([stage['stage'] for stage in self.output['stages']], [
            'opening', 'first-target', 'after-first-click-and-departure',
            'second-target', 'after-second-click-and-departure',
        ])

    def test_both_original_clicks_and_scoped_tooltip_read(self):
        neutral = {'kind': 'pointer-move', 'point': [10, 10]}
        over = {'kind': 'pointer-move', 'point': [763, 574]}
        self.assertEqual(self.opening['input'], neutral)
        self.assertEqual(self.first_target['input'], over)
        self.assertEqual(self.second_target['inputs'], [over])
        self.assertEqual(self.second_target['verified_pointer'], [763, 574])
        for stage, bounds in ((self.first, [736, 559, 790, 590]), (self.second, [733, 559, 773, 589])):
            self.assertEqual(stage['inputs'], [
                {'kind': 'left-click', 'control': 'map-display', 'point': [763, 574], 'painted_bounds': bounds},
                neutral,
            ])
            self.assertEqual(stage['verified_pointer'], [10, 10])
        self.assertEqual(self.first['tooltip'], {
            'status': 'stable-frame-observed',
            'tooltip': {'bounds': [730, 544, 795, 558], 'glyph_bounds': [[734, 547, 790, 557]],
                        'label': 'DETAIL MAP', 'text_status': 'ocr-consensus'},
        })
        self.assertEqual(self.second_target['tooltip'], self.first['tooltip'])
        self.assertEqual(self.second['tooltip'], {'status': 'no-supported-frame-observed', 'tooltip': None})

    def test_both_settled_neutral_crops_match_each_other_and_differ_from_opening(self):
        self.assertEqual(self.first['content'], self.second['content'])
        self.assertEqual(self.second['content']['status'], 'settled')
        self.assertEqual(self.second['content']['terrain_palette_bounds'], {'land': None, 'water': None})
        for name, bounds in (('pane', [556, 432, 795, 544]), ('terrain', [650, 464, 735, 512])):
            first = self.opening['content']['crops'][name]
            last = self.second['content']['crops'][name]
            self.assertEqual(first['bounds'], bounds)
            self.assertEqual(last['bounds'], bounds)
            self.assertTrue(first['matches_opening'])
            self.assertFalse(last['matches_opening'])
            self.assertNotEqual(first['rgb_sha256'], last['rgb_sha256'])

    def test_camera_world_terrain_and_fixture_bytes_are_preserved(self):
        native = self.first['native']
        self.assertEqual(self.opening['native'], {**native, 'size': [800, 600], 'space': 'viewport-pixels-top-left'})
        for stage in (self.second_target, self.second):
            self.assertEqual(stage['native'], native)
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

    def test_both_original_clicks_retain_viewport_location_and_stage(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'ui' / 'observations'
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(locations(root, ('rectangle', 'point')))
        clicks = [(r['checkpoint'], r['space'], r['viewport_size'], r['point'])
                  for r in rows if r['label'] == 'Detail Map click']
        self.assertEqual(clicks, [
            ('after-first-click-and-departure', VIEWPORT_SPACE, [800, 600], [763, 574]),
            ('after-second-click-and-departure', VIEWPORT_SPACE, [800, 600], [763, 574]),
        ])
        self.assertEqual([r['checkpoint'] for r in rows if r['label'] == 'DETAIL MAP'],
                         [self.first['stage']] * 2 + [self.second_target['stage']] * 2)
