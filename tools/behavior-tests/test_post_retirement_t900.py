"""Asset-free checks for the original T890–T900 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace import post_retirement_t900_extract as trace


ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my3001.json')
ARCHIVE_SHA = 'cb732c008f8c8f3ccc7dca6a868cf367fd75af122d4a16cd54369495d74149bc'


class OriginalT900Tests(unittest.TestCase):
    def test_exact_road_and_tube_changes_preserve_other_tile_fields(self):
        farm = dict(zip(trace.TILE_COLUMNS, (28160, 0, 32, 98, 64, 1, 254, 1, 1, 0x20108402, 4194304),
                        strict=True))
        road, tube = farm | {'items': 0x20108406}, farm | {'items': 0x2010840E}
        trace.validate_tile_changes(farm, road, tube)
        for wrong in (tube | {'items': 0x2010040E}, tube | {'visibility_mask': 0},
                      tube | {'items': 0x2010840A}, tube | {'territory_owner_slot': 2}):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                trace.validate_tile_changes(farm, road, wrong)

    def test_click_links_only_use_measured_pre_input_stages(self):
        stages = {}
        for index, stage, element in trace.LINKS:
            x, y = next(a['point'] for a in trace.INPUTS if a['index'] == index)
            stages.setdefault(stage, {'paint': []})['paint'].append(trace.row(element, element, [x, y, x + 1, y + 1]))
        links = trace.action_links(stages, trace.INPUTS)
        self.assertEqual(len(links), 9)
        self.assertTrue({2696, 2703, 2705, 2707}.isdisjoint(link['index'] for link in links))
        self.assertEqual([link['stage'] for link in links if link['element'] == 'turn-complete'],
                         [f'MY{y}' for y in range(2995, 3001)])
        stages[trace.ROAD] = {'paint': [trace.row('turn-complete', 'TURN COMPLETE', [839, 579, 957, 589])]}
        self.assertIn({'index': 2696, 'stage': trace.ROAD, 'element': 'turn-complete'},
                      trace.action_links(stages, trace.INPUTS))
        wrong = deepcopy(trace.INPUTS)
        next(a for a in wrong if a['index'] == 2695)['point'] = [315, 151]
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

    def test_locations_keep_homes_work_site_and_original_button_sources(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        secondary, = [r for r in rows if '/secondary_mouse/' in r['pointer']]
        self.assertEqual((secondary['checkpoint'], secondary['space'], secondary['point']),
                         (trace.LOCATED, VIEWPORT_SPACE, [384, 144]))
        self.assertEqual(secondary['source_receipt_sha256'],
                         '7212b1b666dbfeb9b3b383050c090892fae6c2029823e48a4c68d3aaafc13f70')
        projected = [r for r in rows if r.get('geometry_source') == 'original-native-map-projection']
        self.assertEqual([r['point'] for r in projected], [[384, 144]] * 4 + [[528, 312]] * 4)
        self.assertTrue(all(r['space'] == VIEWPORT_SPACE and r['pointer'].endswith('/site_canvas_center')
                            for r in projected))
        final_formers = [r for r in rows if r['checkpoint'] == trace.FINAL and '/fungicidal_formers/' in r['pointer']]
        self.assertEqual([(r['actor']['native_slot'], r['home_base_id'], r['space'], r['point']) for r in final_formers],
                         [(90, 39, MAP_TILE, [0, 32]), (101, 39, MAP_TILE, [0, 38])])
        inputs = [r for r in rows if r['pointer'].startswith('/original_inputs/')]
        self.assertEqual(len(inputs), 24)
        bound = [r for r in inputs if 'control_pointer' in r]
        self.assertEqual(len(bound), 10)
        self.assertEqual([(r['checkpoint'], r['point'], r['native_year']) for r in bound
                          if r['checkpoint'] in (trace.NO_ROAD, trace.ROADED)],
                         [(trace.NO_ROAD, [315, 131], 2991), (trace.ROADED, [315, 151], 2992)])


if __name__ == '__main__':
    unittest.main()
