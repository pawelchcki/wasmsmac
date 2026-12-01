"""Asset-free source-boundary checks for the original T730 continuation."""

from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.post_retirement_t730_extract import (
    ACTIONS, AWARD, CHOOSER, HERCULES, INTAKES, NAMED, ORDER, SECRETS, SUPER, VERIFIED,
    chooser_paint, cropped_ok, validate, validate_project,
)

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2831.json')


class PostRetirementT730Test(unittest.TestCase):
    def test_native_boundaries_and_action_years(self):
        self.assertEqual(len(ORDER), 20)
        self.assertEqual(ORDER[ORDER.index(SECRETS):ORDER.index(SECRETS) + 2], (SECRETS, HERCULES))
        self.assertEqual(NAMED[SUPER], (727, 1, 102))
        self.assertEqual(NAMED[SECRETS], (729, 1, 107))
        self.assertEqual(NAMED[HERCULES], (730, 1, 115))
        self.assertEqual(ACTIONS[2][:3], (2169, 2828, [511, 432]))
        self.assertEqual(ACTIONS[3][:3], (2175, 2830, [511, 352]))
        self.assertEqual(ACTIONS[4][:3], (2177, 2830, [511, 432]))
        self.assertEqual([(key, INTAKES[key]) for key in ('MY2825', AWARD, 'MY2826')],
                         [('MY2825', 9), (AWARD, 3), ('MY2826', 3)])

    def test_chooser_retains_imperfect_and_missing_glyph_rows(self):
        cards = [{'column': i, 'card_bounds': [3 + 20 * i, 54, 21 + 20 * i, 395],
                  'title_rows': [{'painted_label': str(i), 'bounds': [5 + 20 * i, 60, 16 + 20 * i, 70]}]}
                 for i in range(5)]
        cards[3]['title_rows'].extend([{'painted_label': 'ENAINEERINA', 'bounds': [65, 80, 76, 90]},
                                       {'painted_label': None, 'bounds': [65, 90, 76, 95]}])
        receipt = {'viewport': [1024, 768], 'caption': {'painted_label': 'goal', 'bounds': [408, 183, 616, 197]},
                   'first_card_row': cards}
        paint = {p['id']: p for p in chooser_paint(receipt)}
        self.assertEqual(paint['card-3']['label'], '3 ENAINEERINA')
        self.assertIsNone(paint['card-3-title-2']['label'])
        self.assertEqual(ACTIONS[1][3:], (CHOOSER, 'card-3', [606, 206, 785, 587]))
        with self.assertRaisesRegex(ValueError, 'five-card chooser'):
            chooser_paint(receipt | {'first_card_row': cards[:-1]})

    def test_project_stock_does_not_imply_installation(self):
        q = {'base_slot': 9, 'owner': 2, 'tile': [31, 1], 'project': -82, 'waiting': [], 'minerals': 64}
        witness = {'project_name': 'The Supercollider', 'project_location_slot': -1,
                   'raw_location_slots': [-1] * 64, 'project_city_queues': [q]}
        validate_project(witness, {'queues': [q]}, 64)
        broken = deepcopy(witness)
        broken['raw_location_slots'][12] = 9
        with self.assertRaisesRegex(ValueError, 'Direct Supercollider registry differs'):
            validate_project(broken, {'queues': [q]}, 64)

    def test_rgb_control_binding_is_regional(self):
        try:
            from PIL import Image
        except ModuleNotFoundError:
            self.skipTest('Owner extraction uses Pillow for RGB crop comparison')
        with Image.new('RGB', (1024, 768), (2, 4, 6)) as frame:
            def png():
                output = BytesIO()
                frame.save(output, format='PNG')
                return output.getvalue()

            original = png()
            bounds = [182, 422, 840, 442]
            frame.putpixel((0, 0), (0, 0, 0))
            self.assertEqual(len(cropped_ok(original, png(), bounds)), 64)
            frame.putpixel((182, 422), (0, 0, 0))
            with self.assertRaisesRegex(ValueError, 'RGB crop differs'):
                cropped_ok(original, png(), bounds)

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), 'b3920b25ca35a9a189b3b3a8e8d653739841f5b0ec547b4f4a3192d87e144611')
        doc = json.loads(data)
        validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())
        self.assertEqual(doc['route'][-1]['id'], VERIFIED)

    def test_locations_retain_market_hq_research_input_and_unbuilt_project_city(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(campaign_locations(root, ('rectangle', 'point')))
        choice, = [r for r in rows if r['label'] == 'Advanced Ecological Engineering' and r['kind'] == 'point']
        self.assertEqual((choice['space'], choice['point']), (VIEWPORT_SPACE, [696, 275]))
        hq, = [r for r in rows if r['checkpoint'] == 'MY2827' and r['label'] == 'The Hive Headquarters']
        self.assertEqual((hq['space'], hq['point'], hq['actor']['native_slot']), (MAP_TILE, [1, 3], 0))
        site, = [r for r in rows if r['checkpoint'] == 'MY2831' and r['label'] == 'The Supercollider production']
        self.assertEqual((site['space'], site['point'], site['project_location_slot'], site['production_minerals']),
                         (MAP_TILE, [31, 1], -1, 64))
