"""Check the exact repeat-backed original Classic warm Save observation."""

from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations


UI = Path(__file__).resolve().parent / 'ui'
CASE = UI / 'cases/classic-compact-message-warm-save-pilot.json'
RECORD = UI / 'observations/smac-gog-classic-compact-message-warm-save.json'


class ClassicCompactMessageWarmSaveReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.trace = {step['id']: step for step in cls.output['trace']}

    def test_exact_archive_and_two_fresh_original_receipts(self):
        self.assertEqual(sha256(RECORD.read_bytes()).hexdigest(),
                         '2859a59095b67bd5144736534308b29d5b3d0ea82e54812ebf40c9a800dec7b2')
        self.assertEqual(self.record['reference']['adapter_sha256'],
                         'f1e6d8cb755caea546597baa29b82a80470116effa45a96690574c01ad9ff40a')
        self.assertEqual(self.record['reference']['kind'], 'original-executable')
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.output['size'], [800, 600])
        self.assertTrue(self.output['continued_save_process'])
        self.assertIsNone(self.output['load_process'])

    def test_saved_information_and_warm_m_repaint_are_distinct(self):
        before = self.trace['intact-after-M']['paint']
        saved = self.trace['saved-map']
        after = self.trace['warm-after-M']
        self.assertIsNone(saved['paint']['build_lines'])
        self.assertIn('COLONEL SANTIAGO', [row['label'] for row in saved['paint']['status_rows']])
        self.assertEqual(after['input_viewport_point'], [521, 428])
        self.assertEqual(after['paint']['status_mode'], 'verified-build-announcement')
        self.assertEqual(after['paint']['map']['build_lines'], before['build_lines'])
        self.assertEqual(after['paint']['map']['build_lines'], {
            'build-line1': {'label': 'GOVERNOR OF BUNKER 118 BUILDS SCOUT', 'bounds': [293, 420, 492, 429]},
            'build-line2': {'label': 'PATROL.', 'bounds': [293, 434, 326, 443]},
        })
        self.assertIsNone(after['paint']['map']['tooltip'])
        self.assertTrue(self.output['caption_comparison']['matches_baseline_text_and_bounds'])
        self.assertIsNone(self.output['caption_comparison']['matching_caption_band_paint'])

    def test_guarded_actor_and_camera_projection_is_constant(self):
        before = self.trace['before-buttons']
        self.assertEqual(tuple(len(before['world'][key]) for key in ('players', 'bases', 'units')), (7, 6, 10))
        self.assertEqual(before['camera']['target_tile_xy'], [30, 20])
        self.assertEqual(self.output['terrain_census']['tile_count'], 1152)
        self.assertTrue(self.output['source']['bytes_preserved'])
        for step in self.trace.values():
            for field in ('world', 'camera', 'tiles', 'waypoints', 'exploration_flags'):
                with self.subTest(checkpoint=step['id'], field=field):
                    self.assertEqual(step[field], before[field])

    def test_warm_original_map_indexes_the_caption_and_measured_m_hit(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            observations = root / 'ui' / 'observations'
            observations.mkdir(parents=True)
            (observations / RECORD.name).symlink_to(RECORD)
            indexed = {row['pointer']: row for row in locations(root, ('rectangle', 'point'))
                       if row['checkpoint'] == 'warm-after-M'}
        prefix = '/observations/0/output/trace/7'
        captions = [indexed[f'{prefix}/paint/map/build_lines/build-line{i}/bounds'] for i in (1, 2)]
        hit = indexed[f'{prefix}/input_viewport_point']
        self.assertEqual([row['bounds'] for row in captions], [[293, 420, 492, 429], [293, 434, 326, 443]])
        self.assertEqual(hit['point'], [521, 428])
        self.assertTrue(all(row['space'] == VIEWPORT_SPACE and row['viewport_size'] == [800, 600]
                            for row in [*captions, hit]))
