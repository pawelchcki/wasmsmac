"""Check the exact two-run original Classic compact overwrite acceptance."""

from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, locations


UI = Path(__file__).resolve().parent / 'ui'
CASE = UI / 'cases/classic-compact-save-overwrite-acceptance-pilot.json'
RECORD = UI / 'observations/smac-gog-classic-compact-save-overwrite-acceptance.json'


class ClassicCompactSaveOverwriteAcceptanceReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.trace = {step['id']: step for step in cls.output['trace']}

    def test_exact_repeat_archive_and_refusal_binding(self):
        self.assertEqual(sha256(RECORD.read_bytes()).hexdigest(),
                         '73ddb23203704e140f7cdbf734628cc9a1e6dac4d1c411b63d5ddf16582cd8b2')
        ref = self.record['reference']
        self.assertEqual(ref['kind'], 'original-executable')
        self.assertEqual(ref['contract'], 'ui.classic_compact_save_overwrite_acceptance_pilot.v1')
        self.assertEqual(ref['adapter_sha256'],
                         'deb90e2480a81319eda21c9777179fcccaf686606d4f7dd4dd8ab6e7d379c8bd')
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.output['size'], [800, 600])
        self.assertEqual(self.output['refusal_sha256'],
                         'eb6b11f61e490e7b2e62c286ece7093ce1ad6079617dfcb2a4dfec02b2b01ab4')

    def test_exact_private_path_warning_approval_and_load_selector(self):
        for name in ('save-path', 'second-save-path'):
            observed = self.trace[name]['paint']['field']['text']
            self.assertEqual(observed['label'], r'L:\REEF.SAV')
            self.assertEqual(observed['bounds'], [255, 300, 324, 309])
        prompt = self.trace['overwrite-warning']['paint']
        self.assertEqual((prompt['prompt']['label'], prompt['prompt']['bounds']),
                         (r'L:\REEF.SAV ALREADY EXISTS. OVERWRITE?', [277, 125, 515, 138]))
        self.assertEqual([(entry['glyph']['text'], entry['bounds']) for entry in prompt['controls']],
                         [('OK', [239, 149, 397, 169]), ('CANCEL', [401, 149, 559, 169])])
        accepted = self.trace['overwrite-return']
        self.assertEqual(accepted['input_viewport_point'], [318, 159])
        self.assertEqual(accepted['accepted_control'], prompt['controls'][0])
        self.assertTrue(self.output['dedicated_save_bytes_changed'])
        selector = self.trace['fresh-load-selector']
        self.assertEqual(selector['input_viewport_point'], [334, 560])
        self.assertEqual(selector['paint']['selected_file'], {
            'bounds': [256, 278, 561, 294], 'glyph_bounds': [282, 282, 338, 291],
            'label': 'REEF.SAV', 'selected': True,
        })

    def test_zoom_stays_live_through_acceptance_but_fresh_camera_matches_first(self):
        first = self.trace['saved-map']['camera']
        changed = self.trace['zoomed-before-overwrite']['camera']
        self.assertEqual(self.trace['zoomed-before-overwrite']['input_key'], 'z')
        self.assertEqual((first['zoom_factor'], first['pixels_per_tile_xy'], first['top_left_tile_xy']),
                         (0, [96, 48], [21, 11]))
        self.assertEqual((changed['zoom_factor'], changed['pixels_per_tile_xy'], changed['top_left_tile_xy']),
                         (2, [112, 56], [22, 12]))
        self.assertEqual(first['target_tile_xy'], [30, 20])
        self.assertEqual(changed['target_tile_xy'], first['target_tile_xy'])
        self.assertEqual(self.trace['overwrite-warning']['camera'], changed)
        self.assertEqual(self.trace['overwrite-return']['camera'], changed)
        self.assertEqual(self.trace['fresh-loaded-map']['camera'], first)
        self.assertEqual(self.output['fresh_load_camera_result'], 'matches-first-camera')

    def test_original_all_owner_world_and_terrain_receipt(self):
        first = self.trace['saved-map']
        self.assertEqual([owner['slot'] for owner in first['world']['players']], list(range(1, 8)))
        self.assertEqual((len(first['world']['bases']), len(first['world']['units'])), (6, 10))
        for name, step in self.trace.items():
            if name == 'fresh-load-selector':
                continue
            for field in ('world', 'tiles', 'waypoints', 'exploration_flags'):
                with self.subTest(checkpoint=name, field=field):
                    self.assertEqual(step[field], first[field])
        self.assertEqual(self.output['terrain_census'], {
            'tile_count': 1152, 'fields_sha256': 'f21383a037a01ecf5683f6793d6b80b8b9d9f941a47912b97032122d95751f21',
        })
        self.assertTrue(self.output['source']['bytes_preserved'])
        self.assertEqual(self.trace['fresh-loaded-map']['paint']['focus'],
                         {'tile_coordinates': None, 'unit_caption': None})

    def test_affirmative_hit_and_both_physical_camera_windows_are_indexed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'ui' / 'observations'
            directory.mkdir(parents=True)
            (directory / RECORD.name).symlink_to(RECORD)
            indexed = list(locations(root, ('rectangle', 'point')))
        controls = [row for row in indexed if row['checkpoint'] == 'overwrite-warning'
                    and row['pointer'].endswith('/paint/controls/0/bounds')]
        face, = controls
        hit, = [row for row in indexed if row['checkpoint'] == 'overwrite-return'
                and row['pointer'].endswith('/input_viewport_point')]
        self.assertEqual((face['space'], face['bounds'], face['viewport_size'], hit['space'], hit['point']),
                         (VIEWPORT_SPACE, [239, 149, 397, 169], [800, 600], VIEWPORT_SPACE, [318, 159]))
        cameras = {row['checkpoint']: (row['space'], row['point']) for row in indexed
                   if row['pointer'].endswith('/camera/top_left_tile_xy')}
        self.assertEqual(cameras['overwrite-return'], (MAP_TILE, [22, 12]))
        self.assertEqual(cameras['fresh-loaded-map'], (MAP_TILE, [21, 11]))
