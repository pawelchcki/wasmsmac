"""Asset-free source-boundary checks for the original T680 continuation."""

from copy import deepcopy
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.original_campaign_extract import CAMPAIGN_PROVENANCE
from state_trace.post_retirement_t680_extract import (
    ACK, ACKNOWLEDGED, CAMERA, HIT_AREA, MENU, NOTICE, NOTICE_LINES, NOTICE_NOISE, OK, SELECTION, VERIFIED,
    notice_paint, validate, verified_map_geometry, verify_terminal,
)

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2781.json')
SOURCE = {'frame_sha256': 'a' * 64, 'checkpoint_sha256': 'b' * 64}


class PostRetirementT680Test(unittest.TestCase):
    def test_notice_uses_only_measured_semantic_ocr(self):
        receipt = {'frame_sha256': SOURCE['frame_sha256'],
                   'blocks': [[bounds, label] for bounds, label in NOTICE_LINES] + [NOTICE_NOISE],
                   'measured_controls': [OK]}
        paint = notice_paint(receipt, SOURCE['frame_sha256'])
        self.assertEqual([(p['bounds'], p['label']) for p in paint[:-1]], list(NOTICE_LINES))
        self.assertEqual(paint[-1], {'id': 'ok', 'label': 'OK', 'bounds': [182, 422, 840, 442]})
        self.assertEqual(ACK['point'], [511, 432])
        with self.assertRaisesRegex(ValueError, 'OCR frame differs'):
            notice_paint(receipt, 'c' * 64)
        altered = deepcopy(receipt)
        altered['blocks'][1][1] = 'UNMEASURED'
        with self.assertRaisesRegex(ValueError, 'OCR or control differs'):
            notice_paint(altered, SOURCE['frame_sha256'])

    def test_terminal_is_bound_to_native_checkpoint_and_frame(self):
        state = {'test-only': [1, 2]}
        terminal = {'context': {'path': 'synthetic-only'}, 'world': deepcopy(state),
                    'frame_sha256': SOURCE['frame_sha256'],
                    'native_checkpoint_sha256': SOURCE['checkpoint_sha256'],
                    'original_executable_sha256': CAMPAIGN_PROVENANCE['executable_sha256']}
        self.assertIsNone(verify_terminal(terminal, SOURCE, state))
        for key in ('world', 'native_checkpoint_sha256', 'frame_sha256', 'original_executable_sha256'):
            with self.subTest(key=key):
                changed = terminal | {key: None}
                with self.assertRaisesRegex(ValueError, 'Direct terminal receipt differs'):
                    verify_terminal(changed, SOURCE, state)

    def test_map_geometry_is_source_bound_and_has_no_recorded_click(self):
        raw_camera = {('origin_tile' if key == 'top_left_tile' else key): value for key, value in CAMERA.items()}
        colony = SOURCE | {'selection': SELECTION, 'camera': raw_camera, 'paint': [MENU]}
        hit = SOURCE | {key: value for key, value in HIT_AREA.items() if key != 'coordinate_space'}
        baseline = verified_map_geometry(colony, hit, SOURCE, {'active_selection': SELECTION})
        self.assertEqual(baseline['world_map_hit_area'], HIT_AREA)
        self.assertEqual(baseline['paint'][0], MENU)
        self.assertEqual(baseline['native_camera'], CAMERA)
        self.assertNotIn('original_inputs', baseline)
        for override in ({'frame_sha256': 'd' * 64}, {'measured_input_point': [800, 658]}):
            with self.assertRaises(ValueError):
                verified_map_geometry(colony, hit | override, SOURCE, {'active_selection': SELECTION})

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), 'cb027877ec1983376b5c8aa42a74aecbb9db9f7da0b3819e5a555cc8cf1b6e16')
        doc = json.loads(data)
        validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())
        self.assertEqual(doc['route'][-1]['id'], VERIFIED)
        self.assertEqual(doc['original_inputs'], [ACK])

    def test_sunspots_pointer_and_verified_map_spatial_index(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        point, = [r for r in rows if r['checkpoint'] == NOTICE and r['label'] == 'OK' and r['kind'] == 'point']
        self.assertEqual((point['space'], point['point']), (VIEWPORT_SPACE, [511, 432]))
        hit, = [r for r in rows if r['checkpoint'] == VERIFIED and r['label'] == 'World Map hit area']
        self.assertEqual((hit['space'], hit['bounds']), (VIEWPORT_SPACE, [780, 599, 1019, 718]))
        top_left, = [r for r in rows if r['checkpoint'] == VERIFIED and r['label'] == 'Camera top left tile']
        self.assertEqual((top_left['space'], top_left['point']), (MAP_TILE, [3, 45]))
        self.assertFalse(any(r['checkpoint'] == ACKNOWLEDGED and r.get('point') == [800, 657] for r in rows))
