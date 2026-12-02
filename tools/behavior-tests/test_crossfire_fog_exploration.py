"""Validate the recorded original exploration and retreat without game assets."""

from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations


with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': str(Path(__file__).parent)}):
    from ui import crossfire_fog_exploration_original as original


REFERENCE = original.CASES.parents[1] / 'observations/smacx-gog-2.0-crossfire-fog-exploration.json'
# The full adapter fingerprint includes the capture's Windows Python runtime.
CAPTURE_ADAPTER = 'aeeb42bdf90f677ee46a72f1c9a1de6b89468c056c168fe085b6cb0d1dcba275'
RECORDER_SOURCE = 'f2512f7363377c0efda3130fcc25f2ab4255938aedcc0638140174c8a05c23c9'
MAP_STAGES = ('initial', 'applied-on', 'first-east', 'second-east', 'first-west', 'returned', 'restored-off')
MOVEMENT_STAGES = ('initial', 'first-east', 'second-east', 'first-west', 'returned')
FIRST_TILE = (23, 67)
FRONTIER = {(23, 65), (24, 66), (25, 67), (24, 68), (23, 69)}


class CrossfireFogExplorationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(original.CASES)
        cls.archive = read_json(REFERENCE)
        cls.output, = validate_observations(cls.archive, suite).values()
        cls.case, = suite['cases']
        cls.trace = {point['id']: point for point in cls.output['trace']}

    def test_exact_record_retains_the_physical_scope_and_seed(self):
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['adapter_sha256'], CAPTURE_ADAPTER)
        self.assertEqual(sha256(Path(original.__file__).read_bytes()).hexdigest(), RECORDER_SOURCE)
        self.assertEqual(self.archive['reference']['contract'], self.case['algorithm'])
        self.assertEqual(self.case['input']['seed'], 1)
        self.assertEqual((self.output['size'], self.output['space'], self.output['native_tiles_observed']),
                         ([800, 600], 'viewport-pixels-top-left', 1600))
        self.assertEqual(list(self.trace), [step['id'] for step in self.case['input']['steps']])
        self.assertEqual([key for key, point in self.trace.items() if 'paint' in point], list(MAP_STAGES))
        first = self.trace['initial']
        for point in self.trace.values():
            self.assertEqual(point['camera'], first['camera'])
            self.assertEqual(point['terrain_sha256'], first['terrain_sha256'])
        self.assertEqual(first['camera']['pixels_per_tile_xy'], [96, 48])

    def test_same_scout_retraces_four_normal_years_with_all_factions_observed(self):
        goals = ([19, 67], [21, 67], [23, 67], [21, 67], [19, 67])
        keys = (None, 'KP_Right', 'KP_Right', 'KP_Left', 'KP_Left')
        counts = ([21, 21, 21, 21, 21, 21, 21], [22, 23, 22, 22, 25, 22, 22],
                  [27, 26, 25, 25, 31, 25, 25], [27, 29, 28, 28, 37, 28, 28],
                  [27, 32, 31, 31, 43, 31, 31])
        previous = None
        for year, (name, goal, key, expected_counts) in enumerate(zip(MOVEMENT_STAGES, goals, keys, counts, strict=True), 1):
            with self.subTest(stage=name):
                point = self.trace[name]
                native = point['native']
                world = native['world']
                self.assertEqual(world['turn'], year)
                self.assertEqual(world['map'], {'width': 40, 'height': 80})
                self.assertEqual([player['id'] for player in world['players']], list(range(1, 8)))
                self.assertEqual(sorted(row['owner'] for row in world['bases']), list(range(1, 8)))
                self.assertEqual(sorted(row['owner'] for row in world['units']), list(range(1, 8)))
                self.assertEqual(len(native['cities']), 7)
                self.assertEqual(sorted(native['energy']), list('1234567'))
                scout, = [unit for unit in world['units'] if unit['owner'] == 1]
                self.assertEqual([scout['x'], scout['y']], goal)
                self.assertEqual((scout['runtime_id'], scout['prototype_id'], scout['movement_spent']), (0, 2, 0))
                self.assertEqual(native['map_selection'], {'mode': 1, 'unit_runtime_id': 0})
                self.assertEqual(point['paint']['labels']['year']['label'], f'MISSION YEAR {2100 + year}')
                self.assertEqual(point['paint']['labels']['tile']['tile_xy'], goal)
                self.assertEqual(point.get('action', {}).get('key'), key)
                explored = {owner: {tuple(tile) for tile in sites} for owner, sites in point['explored_by_faction'].items()}
                self.assertEqual(sorted(explored), list('1234567'))
                self.assertEqual([len(sites) for sites in explored.values()], expected_counts)
                for sites in explored.values():
                    self.assertTrue(all(0 <= x < 40 and 0 <= y < 80 and (x + y) % 2 == 0 for x, y in sites))
                if previous is not None:
                    additions = [{FIRST_TILE}, FRONTIER, set(), set()][year - 2]
                    self.assertEqual(explored['1'] - previous['1'], additions)
                    self.assertTrue(all(previous[slot] <= explored[slot] for slot in explored))
                previous = explored

    def test_fog_darkens_remembered_tiles_and_restores_paint_without_forgetting(self):
        samples = {stage: {tuple(row['tile_xy']): row for row in self.trace[stage]['paint']['tile_samples']}
                   for stage in MAP_STAGES}
        for x, y in FRONTIER | {FIRST_TILE}:
            with self.subTest(tile=(x, y)):
                initial = samples['initial'][(x, y)]
                self.assertEqual(initial['projected_center'], [(x - 10) * 48, (y - 58) * 24])
                self.assertEqual(initial['pixel_count'], 221)
                self.assertEqual((initial['black_pixels'], initial['center_rgb'], initial['bounds']), (221, [0, 0, 0], None))
                self.assertEqual(samples['applied-on'][(x, y)], initial)
                revealed = samples['first-east' if (x, y) == FIRST_TILE else 'second-east'][(x, y)]
                self.assertEqual((revealed['black_pixels'], revealed['center_rgb']), (0, [79, 41, 41]))
                returned = samples['returned'][(x, y)]
                self.assertEqual(samples['first-west'][(x, y)], returned)
                self.assertEqual(returned['black_pixels'], 0 if (x, y) == FIRST_TILE else 119)
                self.assertEqual(returned['center_rgb'], [79, 41, 41] if (x, y) == FIRST_TILE else [0, 0, 0])
                self.assertIsNotNone(returned['bounds'])
                self.assertEqual(samples['restored-off'][(x, y)], revealed)
                self.assertEqual(returned['rgb_sha256'] == revealed['rgb_sha256'], (x, y) == FIRST_TILE)
        self.assertFalse(samples['second-east'][FIRST_TILE]['sampled'])
        self.assertEqual(self.trace['returned']['explored_by_faction'], self.trace['restored-off']['explored_by_faction'])

    def test_native_landmark_bit_changes_alongside_measured_fog_paint(self):
        counts = (0, 146, 115, 98, 115, 127, 5)
        reported = [self.trace[name]['landmark_bit_21']['set_tile_count'] for name in MAP_STAGES]
        self.assertEqual(reported, list(counts))
        for stage, sites in (('initial', set()), ('applied-on', FRONTIER), ('first-east', FRONTIER),
                             ('second-east', set()), ('first-west', FRONTIER), ('returned', FRONTIER),
                             ('restored-off', set())):
            observed = self.trace[stage]['landmark_bit_21']['sample_tiles']
            self.assertEqual({tuple(row['tile_xy']) for row in observed if row['set']}, sites)

    def test_measured_fog_drafts_preserve_native_state_until_ok(self):
        for start, opened, draft, applied, checked in (
            ('initial', 'open-off', 'draft-on', 'applied-on', True),
            ('returned', 'open-on', 'draft-off', 'restored-off', False),
        ):
            with self.subTest(applied=applied):
                prior = self.trace[start]
                open_step, draft_step, committed = (self.trace[name] for name in (opened, draft, applied))
                self.assertEqual(prior['preferences'], open_step['preferences'])
                self.assertEqual(prior['preferences'], draft_step['preferences'])
                self.assertIs(committed['preferences']['show_fog'], checked)
                self.assertEqual(prior['preferences']['more_word'] ^ committed['preferences']['more_word'], 1)
                for point in (open_step, draft_step):
                    self.assertEqual(point['tile_state_sha256'], prior['tile_state_sha256'])
                self.assertNotEqual(committed['tile_state_sha256'], prior['tile_state_sha256'])
                for point in (open_step, draft_step, committed):
                    key = 'tiles_without_landmark_bit_21_sha256'
                    self.assertEqual(point[key], prior[key])
                    self.assertEqual(original.map_context.native.map_state(point['native']),
                                     original.map_context.native.map_state(prior['native']))
                initial_control, final_control = (
                    next(row for row in point['panel']['rows'] if row['label'] == original.FOG_LABEL)
                    for point in (open_step, draft_step))
                self.assertIs(initial_control['checked'], not checked)
                self.assertIs(final_control['checked'], checked)
                self.assertEqual(draft_step['action']['input_target_bounds'], initial_control['checkbox_paint'])
                self.assertEqual(draft_step['action']['input_viewport_point'], [315, 22])
                self.assertEqual(committed['action']['input_target_bounds'], [83, 287, 297, 307])
                self.assertEqual(committed['action']['input_viewport_point'], [190, 297])

    def test_index_preserves_painted_inputs_and_sample_positions(self):
        with TemporaryDirectory() as scratch:
            path = Path(scratch) / 'ui' / 'observations' / REFERENCE.name
            path.parent.mkdir(parents=True)
            path.symlink_to(REFERENCE.resolve())
            indexed = list(locations(Path(scratch), ('point', 'rectangle')))
        rows = {row['pointer']: row for row in indexed}
        clicks = [row for row in indexed if row['pointer'].endswith('/action/input_viewport_point')]
        self.assertEqual([(row['checkpoint'], row['control_id'], row['point']) for row in clicks], [
            ('open-off', 'show-fog', [315, 22]), ('draft-on', 'ok', [190, 297]),
            ('open-on', 'show-fog', [315, 22]), ('draft-off', 'ok', [190, 297]),
        ])
        for row in clicks:
            control = rows[row['control_pointer']]
            self.assertEqual((control['checkpoint'], control['space']), (row['checkpoint'], VIEWPORT_SPACE))
            self.assertEqual(row['viewport_size'], [800, 600])
            x, y = row['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        centers = [row for row in indexed if row['pointer'].endswith('/projected_center')]
        self.assertEqual(len(centers), 41)
        for center in centers:
            crop = rows[center['pointer'].removesuffix('/projected_center') + '/sample_bounds']
            self.assertEqual((center['space'], center['viewport_size']), (VIEWPORT_SPACE, [800, 600]))
            left, top, right, bottom = crop['bounds']
            x, y = center['point']
            self.assertTrue(left <= x < right and top <= y < bottom)


if __name__ == '__main__':
    unittest.main()
