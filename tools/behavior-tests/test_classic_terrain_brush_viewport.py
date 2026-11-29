"""Verify the original Classic compact Road brush evidence without game assets."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry

UI = Path(__file__).with_name('ui')
CASE = 'classic-conquer-cross-brush-road-and-removal-at-800-by-600'
CASES = UI / 'cases/classic-terrain-brush-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-terrain-brush-viewport.json'
EDITOR = UI / 'observations/smac-gog-classic-scenario-editor.json'
ADAPTER = UI / 'classic_terrain_brush_viewport_original.py'
ADAPTER_SHA256 = '4d61429f8ff32e31a5d81312e00fe4f98265825b108ab15a6b996b910d1685a6'
FINGERPRINT = '2a6d6b072c59262294fb63a493fdef5193801ad22341a8cc6deab8492d3fd9d1'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
FOOTPRINT = {(26, 18), (28, 18), (27, 19), (26, 20), (28, 20)}


class ClassicTerrainBrushViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.phases = {step['id']: step for step in cls.output['trace']}

    def layout(self, phase):
        return self.phases[phase]['locations']

    def elements(self, phase):
        return {entry['id']: entry for entry in self.layout(phase)['elements']}

    def tiles(self, phase):
        return {(record['x'], record['y']): record for record in self.phases[phase]['tiles']}

    def test_source_provenance_and_bounded_census(self):
        reference = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(reference['kind'], 'original-executable')
        self.assertEqual(reference['executable_sha256'], CLASSIC)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['contract'], self.cases['cases'][0]['algorithm'])
        self.assertEqual(reference['adapter_sha256'], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA256)
        self.assertEqual(self.output['wide_editor_sha256'], sha256(EDITOR.read_bytes()).hexdigest())
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'bytes_preserved': True, 'executable_sha256': CLASSIC,
        })
        self.assertEqual(self.output['terrain_census'], {'size': [48, 48], 'tile_count': 1152,
                                                         'bytes_per_tile': 44, 'primary_road_mask': 4})
        self.assertEqual(self.output['paint_comparison'], {
            'viewport_bounds': [139, 0, 800, 348], 'cursor_excluded_bounds': [335, 120, 432, 169],
        })
        self.assertEqual(list(self.phases), [
            'map-loaded', 'main-menu', 'scenario-disabled', 'enable-warning', 'enable-yes', 'editor-activated',
            'edit-map-tool-menu', 'features-open', 'road-focused', 'road-tool', 'brush-open', 'cross-focused',
            'target-before', 'place-root', 'place-menu', 'roads-painted-hud-stale', 'placed-east-outside-brush',
            'roads-painted-hud-refreshed', 'remove-root', 'remove-menu', 'roads-removed-hud-stale',
            'removed-east-outside-brush', 'roads-removed-hud-refreshed', 'cross-reopened', 'single-square-focused',
            'brush-reset', 'single-square-reopened', 'brush-reset-canceled', 'disable-root', 'scenario-enabled',
            'editor-deactivated',
        ])

    def test_actual_compact_editor_exposes_road_tool_and_full_cross_style_controls(self):
        old, new = (self.elements(phase) for phase in ('features-open', 'road-focused'))
        options = [entry for entry in new.values() if entry['role'] == 'option']
        self.assertEqual(len(options), 15)
        self.assertEqual([entry['label'] for entry in old.values() if entry.get('selected')], ['FARM/KELP FARM'])
        self.assertEqual([entry['label'] for entry in options if entry['selected']], ['ROAD'])
        self.assertEqual(new['feature-5-179']['bounds'], [180, 323, 397, 342])
        self.assertEqual(self.elements('road-tool')['selected-tool']['label'], 'Road')
        for step, chosen in (('brush-open', 'SINGLE SQUARE'), ('cross-focused', 'CROSS'), ('cross-reopened', 'CROSS'),
                             ('single-square-focused', 'SINGLE SQUARE'), ('single-square-reopened', 'SINGLE SQUARE')):
            controls = self.elements(step)
            choices = [entry for entry in controls.values() if entry['role'] == 'option']
            self.assertEqual([entry['label'] for entry in choices],
                             ['SINGLE SQUARE', 'CROSS', *(f'RADIUS {i}' for i in range(1, 9))])
            self.assertEqual([entry['label'] for entry in choices if entry['selected']], [chosen])
            self.assertIn('ok', controls)
            self.assertIn('cancel', controls)
        self.assertTrue(self.layout('brush-reset-canceled')['editor_active'])
        self.assertFalse(self.layout('editor-deactivated')['editor_active'])
        self.assertEqual(self.elements('place-menu')['edit-map-row-15']['label'], 'PLACE AT CURSOR')
        self.assertEqual(self.elements('remove-menu')['edit-map-row-16']['label'], 'REMOVE AT CURSOR')

    def test_native_cross_footprint_and_secondary_words_after_removal(self):
        before, painted, removed = (self.tiles(phase) for phase in
                                     ('target-before', 'roads-painted-hud-stale', 'roads-removed-hud-stale'))
        self.assertEqual(len(before), 9)
        self.assertEqual({xy for xy, row in painted.items() if row['road']}, FOOTPRINT)
        self.assertTrue(all(not row['road'] for row in before.values()))
        self.assertTrue(all(not row['road'] for row in removed.values()))
        self.assertEqual({xy for xy in before if before[xy] != removed[xy]}, FOOTPRINT)
        for xy, original in before.items():
            x, y = xy
            self.assertEqual(original['address_offset_bytes'], (24 * y + x // 2) * 44)
            if xy in FOOTPRINT:
                self.assertEqual(painted[xy]['items'], original['items'] | 4, xy)
                self.assertEqual(painted[xy]['secondary_item_words'], [painted[xy]['items']] * 7, xy)
                self.assertEqual(removed[xy]['items'], original['items'], xy)
                self.assertEqual(removed[xy]['secondary_item_words'], [original['items']] * 7, xy)
            else:
                self.assertEqual(painted[xy], original, xy)
                self.assertEqual(removed[xy], original, xy)
        for phase, step in self.phases.items():
            expected = {'before': before, 'placed': painted, 'removed': removed}[step['terrain_phase']]
            self.assertEqual(self.tiles(phase), expected, phase)

    def test_original_map_paint_precedes_hud_change_for_both_actions(self):
        for phase, map_road, hud_road in (
            ('roads-painted-hud-stale', True, False), ('roads-painted-hud-refreshed', True, True),
            ('roads-removed-hud-stale', False, True), ('roads-removed-hud-refreshed', False, False),
        ):
            entries = self.elements(phase)
            self.assertEqual(self.layout(phase)['tile_xy'], [27, 19])
            self.assertEqual('painted-road' in entries, map_road)
            self.assertEqual('thumbnail-road' in entries, hud_road)
            self.assertEqual('tile-road' in entries, hud_road)
            if map_road:
                self.assertEqual(entries['painted-road']['bounds'], [241, 117, 519, 173])
            if hud_road:
                self.assertEqual(entries['thumbnail-road']['bounds'], [164, 419, 212, 442])
        for phase in ('placed-east-outside-brush', 'removed-east-outside-brush'):
            self.assertEqual(self.layout(phase)['tile_xy'], [29, 19])
            self.assertNotIn('tile-road', self.elements(phase))

    def test_full_world_and_distinct_coordinate_spaces(self):
        original = self.phases['map-loaded']['world']
        self.assertEqual((len(original['players']), len(original['bases']), len(original['units'])), (7, 6, 9))
        rover, = (unit for unit in original['units'] if (unit['x'], unit['y']) == (26, 20))
        self.assertEqual((rover['prototype_name'], rover['owner']), ('Unity Rover', 5))
        self.assertTrue(all(row['world'] == original for row in self.phases.values()))
        elements = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual(sum(row[0] == 'rectangle' and row[4] == VIEWPORT_SPACE for row in elements), 1392)
        self.assertEqual(sum(row[0] == 'point' and row[4] == MAP_TILE for row in elements), 847)
        self.assertIn(('roads-painted-hud-stale', VIEWPORT_SPACE, [241, 117, 519, 173]),
                      [(phase, space, bounds) for kind, _, label, phase, space, bounds in elements
                       if kind == 'rectangle' and label == 'Original Road map marks'])
        self.assertIn(('roads-painted-hud-stale', MAP_TILE, [26, 20]),
                      [(phase, space, bounds) for kind, _, label, phase, space, bounds in elements
                       if kind == 'point' and label == 'Tile (26,20)'])
        for kind, _, _, phase, space, bounds in elements:
            if kind == 'rectangle':
                left, top, right, bottom = bounds
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, bounds))


if __name__ == '__main__':
    unittest.main()
