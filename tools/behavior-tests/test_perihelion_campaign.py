"""Asset-free checks for the original Hercules perihelion scope."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.original_campaign_extract import world_hash
from state_trace.perihelion_campaign_extract import ARCHIVE_SHA, validate

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'perihelion-campaign-observations'
           / 'citizen-gaian-hercules-perihelion.json')


class PerihelionCampaignTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ARCHIVE.read_bytes()
        cls.doc = json.loads(cls.data)
        cls.route = cls.doc['route']

    def test_exact_bytes_native_clocks_and_save_receipts(self):
        self.assertEqual(sha256(self.data).hexdigest(), ARCHIVE_SHA)
        self.assertEqual((json.dumps(self.doc, indent=2) + '\n').encode(), self.data)
        validate(self.doc)
        self.assertEqual([(s['native']['turn'], s['native']['modal'], s['native']['base_count'],
                           s['native']['unit_count']) for s in self.route],
                         [(569, 0, 42, 129), (570, 1, 42, 135), (570, 0, 42, 134),
                          (589, 0, 39, 121), (590, 1, 39, 124), (590, 0, 39, 124)])
        self.assertEqual(self.doc['save_receipts'], [
            {'completed_turns': 570, 'native_turn': 571, 'year': 2671, 'byte_count': 235284,
             'sha256': '5a1cd106b56f6fab862dd35f2049e519db0cab39f1f6c4f584d0c8be9917892e'},
            {'completed_turns': 590, 'native_turn': 591, 'year': 2691, 'byte_count': 233880,
             'sha256': '1be7e667bd53414932ca79e33682b9314421b3531faff9444c41ed08e0dc5c74'},
        ])

    def test_twenty_year_spacing_exact_ocr_and_physical_hits(self):
        approach, recede = self.route[1], self.route[4]
        self.assertEqual((approach['year'], recede['year'], recede['year'] - approach['year']),
                         (2670, 2690, 20))
        self.assertEqual([(p['label'], p['bounds']) for p in approach['paint']], [
            ('CHIEF PLANETOLOGIST', [430, 266, 590, 276]),
            ('HERCULES (ALPHA CENTAURI B} IS APPROACHING PERIHELION! FOR THE', [389, 293, 817, 308]),
            ('NEXT 20 YEARS, WE EXPECT NATIVE LIFE ACTIVITY TO INCREASE', [389, 313, 768, 328]),
            ('DRAMATICALLY.', [389, 333, 473, 348]),
            ('OK', [182, 422, 840, 442]),
        ])
        self.assertEqual([(p['label'], p['bounds']) for p in recede['paint']], [
            ('CHIEF PLANETOLOGIST', [430, 266, 590, 276]),
            ('HERCULES HAS RECEDED FROM PERIHELION. NATIVE LIFE ACTIVITY SHOULD', [389, 293, 832, 308]),
            ('RETURN TO NORMAL LEVELS.', [389, 313, 546, 325]),
            ('OK', [182, 422, 840, 442]),
        ])
        for stage in (approach, recede):
            x0, y0, x1, y1 = stage['paint'][-1]['bounds']
            x, y = stage['original_acknowledgment']['point']
            self.assertEqual((x, y), (511, 432))
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)

    def test_notice_locations_index_hits_and_all_original_city_positions(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            indexed = list(campaign_locations(root, ('rectangle', 'point')))
        for notice, city_count in ((self.route[1], 42), (self.route[4], 39)):
            with self.subTest(stage=notice['id']):
                rows = [row for row in indexed if row['checkpoint'] == notice['id']]
                control, = [row for row in rows if row['kind'] == 'rectangle' and row['label'] == 'OK']
                click, = [row for row in rows if row['kind'] == 'point' and row['label'] == 'OK']
                self.assertEqual((control['space'], control['bounds'], click['space'], click['point']),
                                 (VIEWPORT_SPACE, [182, 422, 840, 442], VIEWPORT_SPACE, [511, 432]))
                cities = [row for row in rows if row.get('actor', {}).get('kind') == 'base']
                self.assertEqual(len(cities), city_count)
                self.assertTrue(all(row['space'] == MAP_TILE for row in cities))

    def test_rejects_substituted_paint_receipt(self):
        doc = deepcopy(self.doc)
        doc['route'][1]['source']['paint_source_sha256'] = doc['route'][4]['source']['paint_source_sha256']
        with self.assertRaisesRegex(ValueError, 'source or native clock'):
            validate(doc)

    def test_rejects_rehashed_native_actor_tile_mismatch(self):
        doc = deepcopy(self.doc)
        stage = doc['route'][0]
        world = doc['worlds'].pop(stage['world'])
        world['entity_locations']['units'][0]['tile'][0] ^= 2
        stage['world'] = world_hash(world)
        doc['worlds'][stage['world']] = world
        with self.assertRaisesRegex(ValueError, 'Native actor location'):
            validate(doc)
