"""Asset-free checks for the original T900–T910 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace import post_retirement_t910_extract as trace


ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my3011.json')
ARCHIVE_SHA = 'ff9958d3e6c9f5449a96b274262b8cab1bf8eacf89ad838d79cd0328d6c8f088'


class OriginalT910Tests(unittest.TestCase):
    def test_matched_move_keeps_every_other_projected_field(self):
        actor = {'runtime_id': 90, 'owner': 1, 'prototype_id': 70, 'x': 0, 'y': 34, 'movement_spent': 0}
        before = {
            'native': {'turn': 905, 'units': [actor]}, 'tile_grid_sha256': 'before',
            'entity_locations': {'units': [{'native_slot': 90, 'tile': [0, 34], 'tile_visibility_mask': 254}]},
            'queues': [{'project': -69}],
        }
        after = deepcopy(before)
        after['native']['units'][0]['y'] = 32
        after['entity_locations']['units'][0]['tile'] = [0, 32]
        after['tile_grid_sha256'] = 'after'
        self.assertEqual(trace.validate_actor_move(before, after, [0, 32], 0), [0, 34])
        for path, key, value in ((('native', 'units', 0), 'movement_spent', 1),
                                 (('queues', 0), 'project', 67),
                                 (('entity_locations', 'units', 0), 'tile_visibility_mask', 1)):
            wrong = deepcopy(after)
            row = wrong
            for part in path:
                row = row[part]
            row[key] = value
            with self.assertRaises(ValueError):
                trace.validate_actor_move(before, wrong, [0, 32], 0)

    def test_occupancy_change_cannot_alter_road_or_slot(self):
        old = {'x': 0, 'y': 32, 'items': 0x2010840E, 'occupant_slot': 1}
        new = old | {'items': 0x2010840C}
        trace.validate_occupancy_change(old, new, [0, 32], [0, 34])
        for wrong in (new | {'items': 0x20108408}, new | {'occupant_slot': 0}, new | {'x': 2}):
            with self.assertRaises(ValueError):
                trace.validate_occupancy_change(old, wrong, [0, 32], [0, 34])

    def test_survey_whitelist_omits_raw_matrices(self):
        counter = {'column': trace.SKY_COLUMN, 'ocr': '2', 'bounds': [368, 175, 373, 184],
                   'ink_rgb': [[116, 156, 56]], 'glyph_pixels': ['##'], 'numeral_matrix': ['##']}
        survey = {key: None for key in ('scope', 'caption', 'summary_selected', 'controls', 'visible_rule_lines')}
        survey['rows'] = [{'owner': 2, 'label': 'Hive', 'counters': [counter]}]
        clean = trace.clean_survey(survey)
        self.assertEqual(clean['rows'][0]['counters'][0],
                         {k: counter[k] for k in ('column', 'ocr', 'bounds', 'ink_rgb')})

    def test_keyboard_actions_have_native_boundaries_and_no_click_geometry(self):
        keys = {a['index']: a for a in trace.INPUTS if a['action'] == 'key'}
        self.assertEqual([keys[index]['key'] for index, _, _ in trace.MOTIONS],
                         ['KP_Down', 'KP_Up', 'KP_Down', 'KP_Up', 'KP_Down'])
        self.assertTrue(all('point' not in a for a in keys.values()))
        self.assertTrue(keys.keys().isdisjoint(index for index, _, _ in trace.LINKS))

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

    def test_locations_keep_keyboard_legs_hive_builders_and_measured_viewport(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        movement = [r for r in rows if r['pointer'].startswith('/movement_inputs/')]
        expected = [([0, 32], [0, 34], 0, 3), ([0, 34], [0, 32], 0, 1), ([0, 32], [0, 34], 1, 2),
                    ([0, 34], [0, 32], 0, 0), ([0, 32], [0, 34], 0, 0)]
        self.assertEqual(len(movement), 10)
        for (start, end), (origin, destination, before, after), key in zip(
                zip(movement[::2], movement[1::2], strict=True), expected,
                ('KP_Down', 'KP_Up', 'KP_Down', 'KP_Up', 'KP_Down'), strict=True):
            self.assertEqual((start['point'], end['point'], start['movement_spent'], end['movement_spent']),
                             (origin, destination, before, after))
            self.assertEqual((start['original_key'], end['original_key']), (key, key))
            self.assertEqual(start['input_pointer'], end['input_pointer'])
        self.assertTrue(all(r['space'] == MAP_TILE and r['actor']['native_slot'] == 90 for r in movement))
        projections = [r for r in rows if r.get('geometry_source') == 'original-native-map-projection']
        self.assertEqual(len(projections), 24)
        self.assertTrue(all(r['space'] == VIEWPORT_SPACE and r['native_tile'] in ([0, 32], [0, 34]) for r in projections))
        secondary, = [r for r in rows if '/secondary_mouse/' in r['pointer']]
        self.assertEqual((secondary['space'], secondary['point']), (VIEWPORT_SPACE, [384, 144]))
        self.assertIn('source_receipt_sha256', secondary)
        builders = [r for r in rows if '/original_builders/' in r['pointer']]
        self.assertEqual(len(builders), 5)
        self.assertTrue(all(r['space'] == MAP_TILE and r['label'] == 'U.N. Headquarters' and r['point'] == [14, 60]
                            and r['actor']['owner_slot'] == 2 for r in builders))
        hive_lab = [r for r in rows if (r['label'] or '').startswith('Hive Sky Hydroponics Lab:')]
        self.assertEqual([r['label'][-1] for r in hive_lab], ['0', '1', '2', '2'])
        self.assertTrue(all(r['space'] == VIEWPORT_SPACE for r in hive_lab))
        inputs = [r for r in rows if r['pointer'].startswith('/original_inputs/')]
        self.assertEqual(len(inputs), 31)
        self.assertEqual(sum('control_pointer' in r for r in inputs), 14)


if __name__ == '__main__':
    unittest.main()
