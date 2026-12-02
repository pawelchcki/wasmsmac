"""Check the recorded original compound Former order without installed assets."""

from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations


with patch.dict(os.environ, {'SMAC_UI_WINDOWS_PYTHON_ROOT': str(Path(__file__).parent)}):
    from state_trace import gaian_compound_former_original as original


OBSERVATION = original.CASES.parents[1] / 'observations/smacx-gog-2.0-gaian-compound-former.json'
VIEWPORT = [1024, 768]
COMPOUND = '(FARM+SOLAR+ROAD)'
CAPTURE_ADAPTER = '3e5ce12e362d9a7c06efeba44785ecf4622cd20183fd9599cbbde0e2ca1290c0'
RECORDER_SOURCE = '62157ffdbe7b3b82c552320fe3d8e0e90a6c68128486fab8d508b1b839693be4'


class OriginalCompoundFormerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(original.CASES)
        cls.archive = read_json(OBSERVATION)
        cls.output, = validate_observations(cls.archive, suite).values()
        cls.case, = suite['cases']
        cls.trace = {point['phase']: point for point in cls.output['trace']}

    def test_exact_record_replays_ordinary_original_terrain_route(self):
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['kind'], 'original-executable')
        self.assertEqual(self.archive['reference']['contract'], self.case['algorithm'])
        self.assertEqual(self.archive['reference']['adapter_sha256'], CAPTURE_ADAPTER)
        self.assertEqual(sha256(Path(original.__file__).read_bytes()).hexdigest(), RECORDER_SOURCE)
        self.assertEqual(self.output['locations'], {'size': VIEWPORT, 'space': 'viewport-pixels-top-left'})
        self.assertEqual(self.case['input']['fixture']['reference_rng_seed'], 1)
        self.assertEqual(len(self.trace), 16)
        self.assertEqual(list(self.trace)[-1], 'year-2110')
        for stage, point in self.trace.items():
            with self.subTest(stage=stage):
                world = point['world']
                self.assertEqual(world['map'], {'width': 40, 'height': 80})
                self.assertEqual([row['id'] for row in world['players']], list(range(1, 8)))
                self.assertEqual(sorted(point['energy']), list('1234567'))
                self.assertEqual({row['owner'] for row in world['bases']}, set(range(1, 8)))
                self.assertTrue(set(range(1, 8)).issubset({row['owner'] for row in world['units']}))
                self.assertEqual(point['editor'], {'active': False, 'used': True})
                self.assertEqual(point['camera']['pixels_per_tile_xy'], [96, 48])
                self.assertEqual([original.field_worker(point)[key] for key in ('x', 'y')],
                                 [19, 67] if stage == 'placed' else [20, 68])

    def test_exact_command_geometry_and_one_click(self):
        opened = self.trace['terraform']
        ready = self.trace['year-2102']
        self.assertEqual(ready['world'], opened['world'])
        self.assertEqual(ready['tile_census_sha256'], opened['tile_census_sha256'])
        self.assertEqual((self.trace['menu']['modal'], opened['modal']), (0, 1))
        self.assertEqual(len(opened['menu']['child']['rows']), 22)
        row = opened['compound_row']
        self.assertEqual((row['label'], row['shortcut'], row['tone']), ('FARM+SOLAR+ROAD', 'CTRL+SHIFT+S', 'light'))
        self.assertEqual(row['bounds'], [140, 250, 450, 270])
        self.assertEqual(row['caption_bounds'], [152, 254, 274, 266])
        self.assertEqual(row['right_glyph_bounds'], [356, 254, 435, 266])
        self.assertEqual(self.trace['compound-assigned']['action'],
                         {'control': 'FARM+SOLAR+ROAD', 'input_viewport_point': [295, 260],
                          'input_target_bounds': row['bounds']})
        self.assertEqual(sum(point.get('action', {}).get('control') == row['label'] for point in self.trace.values()), 1)
        for point in self.trace.values():
            action = point.get('action', {})
            if 'input_viewport_point' in action:
                x, y = action['input_viewport_point']
                left, top, right, bottom = action['input_target_bounds']
                self.assertTrue(0 <= left <= x < right <= VIEWPORT[0])
                self.assertTrue(0 <= top <= y < bottom <= VIEWPORT[1])

    def test_original_farm_then_solar_then_road_work_and_bits(self):
        stages = ['compound-assigned'] + [f'year-{year}' for year in range(2103, 2111)]
        expected = [(4, 2, 0x101002), (4, 4, 0x101002), (4, 6, 0x101002), (0, 0, 0x109002),
                    (7, 2, 0x109002), (7, 4, 0x109002), (7, 6, 0x109002), (0, 0, 0x109042), (0, 0, 0x109046)]
        for stage, (order, progress, items) in zip(stages, expected, strict=True):
            with self.subTest(stage=stage):
                point = self.trace[stage]
                worker = original.field_worker(point)
                self.assertEqual((worker['order_code'], worker['work'], worker['movement_spent']), (order, progress, 3))
                tile = original.work.work_site(point)
                self.assertEqual((tile['x'], tile['y'], tile['items']), (20, 68, items))
                self.assertEqual(point['improvements'], {name: bool(items & mask)
                                                        for name, mask in original.IMPROVEMENTS.items()})
        self.assertTrue(all(self.trace['year-2110']['improvements'].values()))
        self.assertEqual(self.trace['year-2110']['worker_state_word'], 0x200)
        for stage in ('compound-assigned', 'year-2105', 'year-2106', 'year-2109', 'year-2110'):
            locations = {row['id']: row for row in self.trace[stage]['locations']['elements']}
            self.assertEqual(locations['unit-status']['label'], COMPOUND)
            self.assertEqual(locations['unit-status']['bounds'], [15, 698, 123, 709])
        end_rows = [item['label'] for item in self.trace['year-2110']['locations']['elements']
                    if item['id'].startswith('tile-line-')]
        self.assertEqual(end_rows, ['FLAT & ARID', 'FARM, SOLAR', 'COLLECTOR,', 'ROAD'])

    def test_hold_applies_to_the_new_home_worker_only(self):
        before, held = (self.trace[name] for name in ('year-2108', 'new-former-held'))
        previous = self.trace['year-2107']['world']
        self.assertEqual(before['selection'], [1, 8])
        self.assertEqual(held['action'], {'key': 'h', 'actor_slot': 8})
        self.assertEqual(held['tile_census_sha256'], before['tile_census_sha256'])
        self.assertEqual(original.field_worker(held), original.field_worker(before))
        self.assertEqual(held['worker_state_word'], before['worker_state_word'])
        self.assertFalse(any(row['runtime_id'] == 8 for row in previous['units']))
        new, = [unit for unit in before['world']['units'] if unit['runtime_id'] == 8]
        self.assertEqual((new['owner'], new['prototype_id'], new['home_base_id'], new['x'], new['y']), (1, 1, 0, 19, 67))
        self.assertEqual(held['world'], dict(before['world'], units=[
            dict(unit, order_code=2) if unit is new else unit for unit in before['world']['units']]))


    def test_index_preserves_every_original_pointer_action(self):
        trace = self.output['trace']
        expected = [(trace[i - 1]['phase'], action['control'], action['input_viewport_point'], action['input_target_bounds'])
                    for i, point in enumerate(trace) if 'input_viewport_point' in (action := point.get('action', {}))]
        with TemporaryDirectory() as scratch:
            path = Path(scratch) / 'state_trace' / 'observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            path.symlink_to(OBSERVATION.resolve())
            indexed = list(locations(Path(scratch), ('point', 'rectangle')))
        rows = {row['pointer']: row for row in indexed}
        self.assertEqual({tuple(row['viewport_size']) for row in indexed if row['space'] == VIEWPORT_SPACE},
                         {tuple(VIEWPORT)})
        clicks = [row for row in indexed if row['pointer'].endswith('/action/input_viewport_point')]
        self.assertEqual(len(clicks), 12)
        for click, (phase, control, xy, bounds) in zip(clicks, expected, strict=True):
            self.assertEqual((click['checkpoint'], click['control_id'], click['point']), (phase, control, xy))
            self.assertEqual((click['space'], click['viewport_size']), (VIEWPORT_SPACE, VIEWPORT))
            measured = rows[click['control_pointer']]
            self.assertEqual((measured['checkpoint'], measured['space'], measured['bounds']),
                             (phase, VIEWPORT_SPACE, bounds))


if __name__ == '__main__':
    unittest.main()
