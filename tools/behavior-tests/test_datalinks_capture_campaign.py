"""Asset-free checks for the original MY2746 Datalinks and capture episode."""

from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest

from original_locations import MAP_TILE, VIEWPORT_SPACE, campaign_locations
from state_trace.datalinks_capture_campaign_extract import ARCHIVE_SHA, modal_paint, validate

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'datalinks-capture-campaign-observations'
           / 'citizen-gaian-my2746-datalinks-and-capture.json')


class DatalinksCaptureCampaignTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ARCHIVE.read_bytes()
        cls.doc = json.loads(cls.data)
        cls.route = cls.doc['route']

    def test_exact_bytes_and_measured_scope(self):
        self.assertEqual(sha256(self.data).hexdigest(), ARCHIVE_SHA)
        self.assertEqual((json.dumps(self.doc, indent=2) + '\n').encode(), self.data)
        validate(self.doc)
        self.assertEqual([(s['native']['turn'], s['native']['modal'], s['native']['base_count'],
                           s['native']['unit_count']) for s in self.route],
                         [(645, 0, 45, 148), (645, 1, 46, 147), (645, 1, 46, 150), (646, 0, 46, 149)])
        self.assertEqual(sum(len(s['paint']) for s in self.route), 6)

    def test_exact_notice_regions_and_actual_clicks(self):
        datalinks, capture = self.route[1:3]
        self.assertEqual([(p['label'], p['bounds'], p['crop_rgb_sha256']) for p in datalinks['paint']], [
            ('THE HIVE (HIVE) BUILDS THE PLANETARY DATALINKS.', [380, 432, 850, 483],
             '5b692ea3f1c376b06d0d52cc2684a9cc01d554f7fd551ef32d50d4956bf91589'),
            ('OK', [182, 488, 840, 508], '3829b29dd7580f147a74bd272c7a7bd34658bbeba6a29f7c602764700e1d440b'),
        ])
        self.assertEqual([(p['label'], p['bounds'], p['crop_rgb_sha256']) for p in capture['paint']], [
            ('NETFLASH |THE HIVE ANNOUNCES THE SEIZURE OF MORGAN INDUSTRIES.', [380, 266, 850, 417],
             '47cf084d9ab7c1183b39fb07d64747b5a5a41335e951d220960ca85a2aa176fa'),
            ('OK', [182, 422, 840, 442], '3829b29dd7580f147a74bd272c7a7bd34658bbeba6a29f7c602764700e1d440b'),
        ])
        for stage in (datalinks, capture):
            self.assertNotEqual(stage['source']['frame_sha256'], stage['source']['paint_frame_sha256'])
            x0, y0, x1, y1 = stage['paint'][-1]['bounds']
            x, y = stage['original_acknowledgment']['point']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)

    def test_direct_registry_scope_and_queue_progression(self):
        self.assertEqual([s['project_witness'] is not None for s in self.route], [False, True, False, True])
        queues = []
        cities = []
        for stage in self.route:
            world = self.doc['worlds'][stage['world']]
            hive, = [q for q in world['queues'] if q['base_slot'] == 0]
            morgan, = [q for q in world['queues'] if q['base_slot'] == 1]
            queues.append((hive['project'], hive['minerals'], morgan['project']))
            city, = [b for b in world['native']['bases'] if b['runtime_id'] == 1]
            cities.append((city['owner'], city['population']))
        self.assertEqual(queues, [(-81, 293, 449), (-81, 1, 449), (145, 2, 148), (145, 2, 148)])
        self.assertEqual(cities, [(7, 15), (7, 15), (2, 14), (2, 14)])
        doc = deepcopy(self.doc)
        doc['route'][2]['project_witness'] = doc['route'][1]['project_witness']
        with self.assertRaisesRegex(ValueError, 'Unmeasured Datalinks registry'):
            validate(doc)

    def test_locations_index_measured_confirmation_and_city_ownership(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            indexed = list(campaign_locations(root, ('rectangle', 'point')))
        for stage, bounds, hit, owner in (
            (self.route[1], [182, 488, 840, 508], [511, 498], 7),
            (self.route[2], [182, 422, 840, 442], [511, 432], 2),
        ):
            with self.subTest(stage=stage['id']):
                rows = [row for row in indexed if row['checkpoint'] == stage['id']]
                control, = [row for row in rows if row['label'] == 'OK' and row['kind'] == 'rectangle']
                click, = [row for row in rows if row['label'] == 'OK' and row['kind'] == 'point']
                self.assertEqual((control['space'], control['bounds'], click['space'], click['point']),
                                 (VIEWPORT_SPACE, bounds, VIEWPORT_SPACE, hit))
                self.assertEqual(control['measurement_frame_sha256'], stage['source']['paint_frame_sha256'])
                self.assertEqual(control['crop_rgb_sha256'], stage['paint'][-1]['crop_rgb_sha256'])
                tile, = [row for row in rows if '/scoped_tiles/' in row['pointer'] and row['point'] == [37, 53]]
                self.assertEqual((tile['space'], tile['territory_owner_slot']), (MAP_TILE, owner))

    def test_rgb_regions_allow_outside_changes_and_reject_inside_changes(self):
        try:
            from PIL import Image
        except ModuleNotFoundError:
            self.skipTest('Owner extraction uses Pillow for RGB crop comparison')
        with Image.new('RGB', (1024, 768), (3, 5, 7)) as frame:
            def png():
                output = BytesIO()
                frame.save(output, format='PNG')
                return output.getvalue()

            original = png()
            frame.putpixel((0, 0), (0, 0, 0))
            outside = png()
            self.assertNotEqual(original, outside)
            receipt = {'blocks': [([1, 1, 2, 2], 'notice')],
                       'measured_controls': [([2, 2, 3, 3], 'OK')]}
            proof = modal_paint(original, outside, receipt)
            self.assertEqual([p['crop_rgb_sha256'] for p in proof], [sha256(bytes([3, 5, 7])).hexdigest()] * 2)
            frame.putpixel((2, 2), (0, 0, 0))
            with self.assertRaisesRegex(ValueError, 'measured crop differs'):
                modal_paint(original, png(), receipt)
