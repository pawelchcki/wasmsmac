"""Asset-free checks for the original Classic compact minimap probe."""

import os
import struct
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw

from compare import read_json, validate_observations
from protocol import probe_request
from ui.vision import VisionError

# One archived dependency resolves this environment variable on import.
with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': '/nonexistent'}):
    from ui import classic_compact_minimap_seam_pilot_original as pilot


class ClassicCompactMinimapSeamPilotTests(unittest.TestCase):
    def test_case_binds_the_frozen_classic_compact_source(self):
        spec = probe_request(read_json(pilot.CASES))['cases'][0]['input']
        frozen, = validate_observations(read_json(pilot.OPENING),
                                        read_json(pilot.camera.CASES)).values()
        opening = frozen['trace'][0]
        self.assertEqual(spec['viewport'], frozen['size'])
        self.assertEqual(spec['source_case'], frozen['source']['case'])
        self.assertEqual(spec['source_checkpoints'], frozen['source']['save_checkpoints'])
        self.assertEqual(spec['edges'], ['west', 'east'])
        self.assertEqual([owner['slot'] for owner in opening['world']['players']], list(range(1, 8)))
        self.assertEqual(opening['world']['map_dimensions'], [48, 48])

    def test_disconnected_terrain_qualifies_independent_edge_rows(self):
        image = Image.new('RGB', (800, 600))
        draw = ImageDraw.Draw(image)
        draw.rectangle((656, 468, 678, 502), fill=pilot.LAND)
        draw.rectangle((697, 477, 710, 498), fill=pilot.WATER)
        draw.line((651, 497, 656, 497), fill=pilot.LAND)
        draw.line((652, 496, 656, 496), fill=pilot.LAND)
        draw.line((709, 489, 714, 489), fill=pilot.WATER)
        draw.line((710, 490, 713, 490), fill=pilot.WATER)
        result = pilot.edge_witnesses(image)
        self.assertEqual(result['terrain_paint_bounds'], [651, 468, 715, 503])
        self.assertEqual(result['edge_witnesses'], {
            'west': {'point': [651, 497], 'rgb': list(pilot.LAND), 'inward_x_direction': 1,
                     'inward_stroke_points': [[651, 497], [652, 497], [653, 497]],
                     'adjacent_stroke_points': [[652, 496], [653, 496]]},
            'east': {'point': [714, 489], 'rgb': list(pilot.WATER), 'inward_x_direction': -1,
                     'inward_stroke_points': [[714, 489], [713, 489], [712, 489]],
                     'adjacent_stroke_points': [[713, 490], [712, 490]]},
        })

    def test_empty_or_isolated_edge_cannot_qualify(self):
        image = Image.new('RGB', (800, 600))
        with self.assertRaises(VisionError):
            pilot.edge_witnesses(image)
        draw = ImageDraw.Draw(image)
        draw.rectangle((651, 495, 657, 500), fill=pilot.LAND)
        draw.rectangle((688, 480, 700, 500), fill=pilot.WATER)
        with self.assertRaisesRegex(VisionError, 'east edge'):
            pilot.edge_witnesses(image)
        draw.line((712, 489, 714, 489), fill=pilot.WATER)
        with self.assertRaisesRegex(VisionError, 'east edge'):
            pilot.edge_witnesses(image)

    def test_white_runs_preserve_split_geometry(self):
        image = Image.new('RGB', (800, 600))
        draw = ImageDraw.Draw(image)
        draw.line((609, 480, 638, 480), fill=pilot.WHITE)
        draw.line((701, 480, 730, 480), fill=pilot.WHITE)
        draw.line((609, 480, 609, 500), fill=pilot.WHITE)
        draw.line((674, 544, 740, 544), fill=pilot.WHITE)  # toolbar tooltip band
        self.assertEqual(pilot.white_strokes(image), {
            'horizontal': [[609, 480, 639, 481], [701, 480, 731, 481]],
            'vertical': [[609, 480, 610, 501]],
        })

    def test_signed_native_camera_and_transition_boundaries(self):
        class Memory:
            def image(self, address, size):
                assert (address, size) == (pilot.camera.CAMERA, 44)
                return struct.pack('<11i', 0, 2, 20, -7, 11, -9, 0, 96, 48, 48, 24)

        west = pilot.camera.read_camera(Memory())
        self.assertEqual(west['top_left_tile_xy'], [-7, 11])
        self.assertEqual(west['pixel_origin_xy'], [-9, 0])
        east = {**west, 'target_tile_xy': [46, 20]}
        self.assertEqual(pilot.transition(west, east, 48), {
            'branch': 'opposite-edge-targets-with-shorter-wrapped-x-distance',
            'normalized_x_endpoints': [2, 46], 'direct_x_delta_tiles': 44,
            'short_wrapped_x_delta_tiles': -4,
        })
        self.assertEqual(pilot.transition(west, west, 48)['branch'], 'no-native-camera-change')
        origin_shift = {**west, 'pixel_origin_xy': [-8, 0]}
        self.assertEqual(pilot.transition(west, origin_shift, 48)['branch'],
                         'native-camera-change-with-same-target')
        interior = {**west, 'target_tile_xy': [26, 20]}
        result = pilot.transition(west, interior, 48)
        self.assertEqual(result['branch'], 'target-changed-without-opposite-edge-evidence')
        self.assertIsNone(result['short_wrapped_x_delta_tiles'])
