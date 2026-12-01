"""Asset-free checks for the original T910–T920 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace import post_retirement_t920_extract as trace


ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my3021.json')
ARCHIVE_SHA = '8d6f3357bd5874227d6dcc25391c0bc37af54189ad1a3d06a610123482421d0e'


class OriginalT920Tests(unittest.TestCase):
    def test_move_preserves_original_actor_home_and_order(self):
        born = {'runtime_id': 283, 'owner': 1, 'prototype_id': 71, 'home_base_id': 39, 'x': 0, 'y': 38,
                'order_code': 0, 'movement_spent': 0}
        moved = born | {'x': 2, 'movement_spent': 3}
        trace.validate_first_move(born, moved)
        for changes in ({'runtime_id': 284}, {'home_base_id': 40}, {'order_code': 2}, {'movement_spent': 0}, {'y': 36}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                trace.validate_first_move(born, moved | changes)
        key, = [a for a in trace.INPUTS if a['index'] == trace.MOVE['index']]
        self.assertEqual(key, {'index': 2798, 'action': 'key', 'key': 'KP_Right', 'native_year': 3012})
        self.assertNotIn(trace.MOVE['index'], [index for index, _, _ in trace.LINKS])

    def test_nested_orbital_audits_whitelist_counters(self):
        counter = {'column': trace.SKY_COLUMN, 'ocr': '5', 'bounds': [368, 175, 373, 184],
                   'ink_rgb': [[116, 156, 56]], 'glyph_pixels': ['##'], 'unmeasured': 'discard'}
        hive = {key: None for key in ('scope', 'native_tile_space', 'paint_space', 'third_launch',
                                      'later_observed_launch', 'locust_projection', 'sources')}
        hive['satellite_ui'] = [{'frame': 'frame.png', 'frame_sha256': 'x', 'glyph': counter}]
        persist = {key: None for key in ('scope', 'points', 'hive_fifth_launch', 'actor_identity_scope')}
        persist['observed_hive_satellite_summary'] = [{'source': 'survey.json', 'sha256': 'x', 'counter': counter}]
        result = trace.clean_audits({}, hive, persist)
        expected = {key: counter[key] for key in ('column', 'ocr', 'bounds', 'ink_rgb')}
        self.assertEqual(result['hive']['satellite_ui'][0]['glyph'], expected)
        self.assertEqual(result['persistence']['observed_hive_satellite_summary'][0]['counter'], expected)
        trace.reject_glyph_matrices(result)

    def test_builder_match_preserves_all_observed_fields(self):
        native = {'runtime_id': 3, 'owner': 2, 'x': 14, 'y': 60, 'raw_minerals': 53, 'doctor_codes': [6]}
        original = native | {'doctor_codes': None}
        self.assertTrue(trace.native_builder_match(original, native))
        self.assertFalse(trace.native_builder_match(original | {'raw_minerals': 54}, native))
        self.assertFalse(trace.native_builder_match(original | {'doctor_codes': [6]}, native))

    def test_click_links_only_cover_measured_controls(self):
        stages = {}
        for index, stage, element in trace.LINKS:
            x, y = next(a['point'] for a in trace.INPUTS if a['index'] == index)
            stages.setdefault(stage, {'paint': []})['paint'].append(trace.row(element, element, [x, y, x + 1, y + 1]))
        links = trace.action_links(stages, trace.INPUTS)
        self.assertEqual(len(links), 21)
        wrong = deepcopy(trace.INPUTS)
        next(a for a in wrong if a['index'] == 2790)['point'] = [308, 120]
        with self.assertRaises(ValueError):
            trace.action_links(stages, wrong)

    def test_rejects_shared_and_symlink_roots_before_reading(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            root = Path(tmp)
            shared = root / 'shared'
            shared.mkdir()
            shared.chmod(0o755)
            alias = root / 'alias'
            alias.symlink_to(shared, target_is_directory=True)
            for path in (shared, alias):
                with self.subTest(path=path.name), self.assertRaisesRegex(ValueError, 'owner-only'):
                    trace.project(path)

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), ARCHIVE_SHA)
        document = json.loads(data)
        trace.validate(document)
        self.assertEqual(data, (json.dumps(document, indent=2) + '\n').encode())
        self.assertNotIn(b'"glyph_pixels"', data)
        self.assertNotIn(b'"numeral_matrix"', data)

    def test_locations_keep_homes_tank_movement_and_all_hive_builders(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        tank = [r for r in rows if r['pointer'].endswith('/recon_tank')]
        self.assertEqual([(r['point'], r['home_base_id'], r['actor']['native_slot']) for r in tank],
                         [([0, 38], 39, 283), ([2, 38], 39, 283)])
        self.assertTrue(all(r['space'] == MAP_TILE and r['label'] == 'Recon Tank' for r in tank))
        move = [r for r in rows if r['pointer'].startswith('/movement_inputs/')]
        self.assertEqual([(r['point'], r['movement_spent'], r['original_key']) for r in move],
                         [([0, 38], 0, 'KP_Right'), ([2, 38], 3, 'KP_Right')])
        builders = [r for r in rows if '/original_builders/' in r['pointer']]
        self.assertEqual([(r['label'], r['point'], r['production_minerals']) for r in builders],
                         [('U.N. Headquarters', [14, 60], 5), ('Society Grid', [17, 13], 35),
                          ('Society Grid', [17, 13], 41)])
        self.assertTrue(all(r['space'] == MAP_TILE and r['actor']['owner_slot'] == 2 for r in builders))
        hive_lab = [r for r in rows if (r['label'] or '').startswith('Hive Sky Hydroponics Lab:')]
        self.assertEqual([r['label'][-1] for r in hive_lab], ['2', '3', '4', '5'])
        self.assertTrue(all(r['space'] == VIEWPORT_SPACE for r in hive_lab))
        locust = [r for r in rows if r['checkpoint'] == 'MY3016' and r.get('actor', {}).get('native_slot') == 282
                  and r['label'] == 'Locusts of Chiron']
        self.assertEqual([(r['point'], r['actor']['owner_slot']) for r in locust], [([14, 60], 2)])
        inputs = [r for r in rows if r['pointer'].startswith('/original_inputs/')]
        self.assertEqual(len(inputs), 42)
        self.assertEqual(sum('control_pointer' in r for r in inputs), 21)


if __name__ == '__main__':
    unittest.main()
