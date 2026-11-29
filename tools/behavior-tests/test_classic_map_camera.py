"""Check the original Classic camera fields, painted cursor and map tile detail."""

from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import CAMERA_PIXEL, MAP_TILE, ORIGINALS, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).parent / 'ui'
CASE = UI / 'cases/classic-map-camera.json'
OBSERVATION = UI / 'observations/smac-gog-2.0-classic-map-camera.json'


class OriginalClassicMapCameraTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASE)
        cls.case, = suite['cases']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[cls.case['id']]
        cls.trace = {point['id']: point for point in cls.output['trace']}

    def test_two_classic_sessions_keep_the_native_saved_world(self):
        ref = self.record['reference']
        self.assertEqual(ORIGINALS[ref['executable_sha256']], 'classic')
        self.assertEqual((ref['engine_version'], ref['contract']), ('wine-11.20', self.case['algorithm']))
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((self.output['space'], self.output['size']), (VIEWPORT_SPACE, [800, 600]))
        self.assertEqual(list(self.trace), [step['id'] for step in self.case['input']['steps']])
        self.assertEqual(len(self.trace), 6)
        self.assertTrue(self.output['source']['bytes_preserved'])
        world = self.trace['map']['world']
        self.assertEqual(tuple(len(world[key]) for key in ('players', 'bases', 'units')), (7, 6, 9))
        for checkpoint in self.trace.values():
            self.assertEqual(checkpoint['world'], world)

    def test_original_zoom_keeps_the_target_and_restores_native_pitch(self):
        expected = (
            ('map', [19, 13], 0, [96, 48], [48, 24]),
            ('zoom-in', [20, 14], 2, [112, 56], [56, 28]),
            ('zoom-restored', [19, 13], 0, [96, 48], [48, 24]),
        )
        for name, top_left, factor, pitch, half_pitch in expected:
            self.assertEqual(self.trace[name]['camera'], {
                'zoom_factor': factor, 'target_tile_xy': [28, 22], 'top_left_tile_xy': top_left,
                'pixel_origin_xy': [0, 0], 'pixels_per_tile_xy': pitch, 'pixels_per_half_tile_xy': half_pitch,
            })
        first, restored = ({item['id']: item for item in self.trace[name]['paint']['elements']}
                           for name in ('map', 'zoom-restored'))
        self.assertEqual(first.keys(), restored.keys())
        self.assertEqual([name for name in first if first[name] != restored[name]], ['minimap-water'])
        self.assertEqual(first['minimap-water']['bounds'], [655, 472, 715, 503])
        self.assertEqual(restored['minimap-water']['bounds'], [656, 472, 715, 502])
        self.assertEqual(self.trace['map']['camera'], self.trace['east-menu']['camera'])

    def test_cursor_target_and_bunker_positions_are_independently_measured(self):
        self.assertEqual(self.trace['east-menu']['input_viewport_point'], [600, 164])
        shifted, centered = self.trace['east-cursor'], self.trace['center-key']
        self.assertEqual(shifted['input_viewport_point'], [500, 173])
        self.assertEqual(shifted['camera'], centered['camera'])
        self.assertEqual(shifted['paint'], centered['paint'])
        self.assertEqual(shifted['camera']['target_tile_xy'], [32, 20])
        self.assertEqual(shifted['camera']['top_left_tile_xy'], [23, 11])
        paint = shifted['paint']
        self.assertEqual(paint['view_cursor'], {'bounds': [388, 194, 479, 239],
                                              'label': 'View cursor', 'tile_xy': [32, 20]})
        self.assertEqual(paint['base_name'], {'bounds': [306, 231, 367, 240],
                                            'label': 'BUNKER 118', 'tile_xy': [30, 20]})
        self.assertEqual(paint['minimap_viewport']['bounds'], [671, 467, 743, 500])
        self.assertFalse(paint['unit_detail_visible'])
        tile = paint['tile_hud']
        self.assertEqual(tile['coordinates'], {'bounds': [194, 516, 232, 525], 'label': '(32, 20)'})
        self.assertEqual(tile['terrain']['label'], 'OCEAN SHELF')
        self.assertEqual(tile['depth']['label'], 'DEPTH: 844M')
        self.assertEqual(tile['bonus']['label'], 'MINERALS BONUS')

    def test_index_reports_both_tile_and_pixel_camera_locations(self):
        entries = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertIn(('point', ('trace', 4, 'camera', 'pixel_origin_xy'), 'east-cursor',
                       'east-cursor', CAMERA_PIXEL, [0, 0]), entries)
        self.assertIn(('point', ('trace', 4, 'paint', 'view_cursor', 'tile_xy'), 'View cursor',
                       'east-cursor', MAP_TILE, [32, 20]), entries)
        self.assertIn(('rectangle', ('trace', 4, 'paint', 'view_cursor', 'bounds'), 'View cursor',
                       'east-cursor', VIEWPORT_SPACE, [388, 194, 479, 239]), entries)


if __name__ == '__main__':
    unittest.main()
