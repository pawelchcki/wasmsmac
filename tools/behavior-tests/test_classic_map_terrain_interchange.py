"""Verify repeated original compact map interchange without game assets."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/classic-map-terrain-interchange.json'
RECORD = UI / 'observations/smac-gog-classic-map-terrain-interchange.json'
ADAPTER = UI / 'classic_map_terrain_interchange_original.py'
PREFIX = UI / 'observations/smac-gog-classic-terrain-brush-viewport.json'
PREFIX_CASES = UI / 'cases/classic-terrain-brush-viewport.json'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = 'c429bb021c680826f474eb9fefe2cbcc4a6ef6cfdfa68f0939915520664f4871'
BUNDLE = '89f55a8252204f97e5c6f3f524f80f2c71afd2b2f922c09be22d224712863dd0'
PHASES = (
    'loaded-conquer', 'editor-root-menu', 'editor-scenario-menu', 'editor-warning', 'editor-warning-yes',
    'enabled-editor', 'first-save-menu', 'first-save-default', 'first-save-path', 'first-save-complete', 'terrain-tool-menu',
    'feature-picker', 'road-feature-focused', 'single-tile-before-road', 'road-root-menu', 'road-place-menu',
    'single-tile-road-painted', 'load-root-menu', 'load-first-menu', 'load-road-pending', 'load-canceled-road-retained',
    'load-second-menu', 'load-confirm-pending', 'original-reload-no-road', 'restored-resave-menu',
    'restored-resave-default', 'restored-resave-path', 'restored-resave-complete',
)
HASHES = {
    'baseline': '4c1bc734c44a3f35b9772ffcde1bd2995290c9d81ac46b4ef79b7d39d2b0cc39',
    'road': 'f7d86606f8cfadd99a7cd169f6abad203e4f1f4bca976207376bfbd2f4301ed3',
    'loaded': 'd5f521148812755abf58abfff260fa58ea5e5af021ddd630a448eaa2a687f4bf',
}


class ClassicMapTerrainInterchangeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, cls.cases).values()
        frozen, = validate_observations(read_json(PREFIX), read_json(PREFIX_CASES)).values()
        cls.world = frozen['trace'][0]['world']
        cls.steps = {step['id']: step for step in cls.output['trace']}
        cls.terrain = cls.output['terrain']

    def elements(self, phase):
        return {entry['id']: entry for entry in self.steps[phase]['locations']['elements']}

    def test_pinned_original_two_fresh_runs_and_source_world(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual((ref['contract'], ref['adapter_sha256']), (self.cases['cases'][0]['algorithm'], BUNDLE))
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'checkpoints': 5, 'launch_checkpoints': 7,
            'executable_sha256': CLASSIC, 'source_bytes_preserved': True,
            'terrain_fixture_sha256': sha256(PREFIX.read_bytes()).hexdigest(),
        })
        self.assertEqual(tuple(self.steps), PHASES)

    def test_original_windows_save_paths_and_clipped_compact_load_widgets(self):
        for phase, name in (('first-save', 'TRCLOC.MP'), ('restored-resave', 'TRCLOC2.MP')):
            default = self.elements(phase + '-default')
            self.assertEqual((default['filename']['bounds'], default['default-name']['label']),
                             ([98, 208, 322, 229], 'UNTITLED.MP'))
            self.assertEqual(len([v for v in default.values() if v['id'].startswith('shell-label-')]), 3)
            entered = self.elements(phase + '-path')['draft-path']
            self.assertEqual(entered['label'], rf'C:\TRCMAPS\{name}')
        for phase in ('load-road-pending', 'load-confirm-pending'):
            layout = self.steps[phase]['locations']
            self.assertEqual((layout['selected_file'], layout['title_visible']), ('TRCLOC.MP', False))
            elements = self.elements(phase)
            self.assertTrue(elements['load-window']['clipped'])
            self.assertEqual(elements['load-window']['bounds'], [242, 0, 558, 374])
            self.assertEqual(elements['filename']['bounds'], [254, 300, 323, 309])
            self.assertEqual(elements['filename-selection']['bounds'], [250, 295, 325, 313])
            self.assertEqual([e['label'] for e in elements.values() if e.get('selected') and e['role'] == 'option'],
                             ['TRCLOC.MP'])
            self.assertEqual((elements['ok']['bounds'], elements['cancel']['bounds']),
                             ([252, 320, 398, 340], [401, 320, 548, 340]))

    def test_full_native_terrain_and_original_exports(self):
        self.assertEqual((self.terrain['dimensions'], self.terrain['tile_count'], self.terrain['tile_record_bytes'],
                          self.terrain['file_tile_offset_bytes']), ([48, 48], 1152, 44, 2739))
        expected_files = {'version': 5, 'width': 48, 'height': 48, 'tiles': 1152, 'bytes': 53477}
        self.assertEqual(self.terrain['original_exports'], {'TRCLOC.MP': expected_files, 'TRCLOC2.MP': expected_files})
        self.assertEqual(self.terrain['native_tile_bytes_equal_export'], {'baseline': True, 'loaded': True})
        self.assertTrue(self.terrain['first_export_bytes_preserved'])
        self.assertFalse(self.terrain['full_exports_equal'])
        self.assertEqual((self.terrain['raw_byte_4_clear_count'], self.terrain['occupancy_clear_count']), (116, 11))
        changes = self.terrain['reload_deltas']
        self.assertEqual(len(changes), 116)
        self.assertEqual(sum(bool(row['removed_occupancy_bits'] & 1) for row in changes), 6)
        self.assertEqual(sum(bool(row['removed_occupancy_bits'] & 2) for row in changes), 9)
        for row in changes:
            x, y = row['tile_xy']
            self.assertTrue(0 <= x < 48 and 0 <= y < 48 and x % 2 == y % 2)
            self.assertEqual(row['tile_offset_bytes'], (y * 24 + x // 2) * 44)
        for step in self.steps.values():
            self.assertEqual(step['terrain_sha256'], HASHES[step['terrain_phase']], step['id'])

    def test_single_tile_edit_cancel_and_confirm_have_separate_native_outcomes(self):
        self.assertEqual((self.terrain['road_tile_xy'], self.terrain['road_tile_offset_bytes']), ([27, 19], 20636))
        baseline, edited, loaded = [self.terrain['target_and_neighbors'][phase] for phase in ('baseline', 'road', 'loaded')]
        differences = [(first, second) for first, second in zip(baseline, edited, strict=True) if first != second]
        self.assertEqual(len(differences), 1)
        first, second = differences[0]
        self.assertEqual((first['x'], first['y'], first['road'], second['road']), (27, 19, False, True))
        self.assertEqual(second['items'], first['items'] | 4)
        self.assertEqual(second['secondary_item_words'], [second['items']] * 7)
        self.assertEqual(next(row for row in loaded if (row['x'], row['y']) == (27, 19)), first)
        for phase, state, road in (
            ('single-tile-before-road', 'baseline', False), ('single-tile-road-painted', 'road', True),
            ('load-canceled-road-retained', 'road', True), ('original-reload-no-road', 'loaded', False),
        ):
            self.assertEqual(self.steps[phase]['terrain_phase'], state)
            self.assertEqual('tile-road' in self.elements(phase), road)
            self.assertEqual(self.steps[phase]['locations']['tile_xy'], [27, 19])

    def test_all_factions_actors_and_indexed_positions(self):
        for step in self.steps.values():
            world = step['world']
            self.assertEqual([p['slot'] for p in world['players']], list(range(1, 8)))
            if step['terrain_phase'] == 'loaded':
                self.assertEqual(world['bases'], [])
                self.assertEqual(world['units'], [])
                self.assertTrue(all(not p['base_slots'] and not p['unit_slots'] for p in world['players']))
            else:
                self.assertEqual(world, self.world, step['id'])
        self.assertTrue(self.steps['load-canceled-road-retained']['locations']['bunker_caption_visible'])
        self.assertFalse(self.steps['original-reload-no-road']['locations']['bunker_caption_visible'])
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        for kind, path, _, phase, space, bounds in rows:
            if kind == 'rectangle':
                self.assertEqual((space, element_metadata(self.output, path, space)['viewport_size']),
                                 (VIEWPORT_SPACE, [800, 600]), phase)
                left, top, right, bottom = bounds
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, bounds))
        self.assertTrue(any(kind == 'point' and name == 'Bunker 118' and stage == 'load-canceled-road-retained'
                            and space == MAP_TILE and bounds == [30, 20]
                            for kind, _, name, stage, space, bounds in rows))


if __name__ == '__main__':
    unittest.main()
