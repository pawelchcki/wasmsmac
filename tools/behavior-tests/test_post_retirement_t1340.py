"""Focused original T1340 checks using only authorized typed fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1340_extract as trace
from state_trace.original_route_locations import RECOVERED_MMI_SOURCE, recovered_save_campaign_locations
from test_post_retirement_t1220 import assert_civil_disorder_regions


class T1340Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1340_TYPED_FACTS', 'T1340_RECOVERY_FACTS', 'T1340_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior = (Path(os.environ[key]) for key in keys)
        cls.output = trace.serialize(cls.source, cls.prior)
        cls.doc = json.loads(cls.output)

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5181336, '4eea22bbbed9a4a4d8c01967a3b936485e6149d4c696c2baa4e7a28f7f9f824b'))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3441.json'
            path.write_bytes(self.output)
            stored = path.read_bytes()
            self.assertEqual(stored, self.output)
            trace.validate(json.loads(stored))

    def test_exact_seam_and_separate_notice_phases(self):
        prior = trace.pinned_json(self.prior, trace.PRIOR_SHA)
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(1035, 1121)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        nav, report, panel, award, chooser, directed, selected, *tail = self.doc['audit']['episodes']
        self.assertEqual([a['index'] for a in self.doc['audit']['same_year_satellite_actions']],
                         [1031, 1032, 1033, 1034])
        self.assertTrue(nav['measurement']['same_world_after_return'])
        cells = [c for r in report['measurement']['rows'] for c in r['cells']]
        self.assertEqual(len(cells), 35)
        self.assertTrue(all('mask' not in c for c in cells))
        self.assertEqual([panel['input']['index'], chooser['input']['index']], [1077, 1078])
        self.assertEqual(selected['measurement']['native_labs'], [324, 6])
        self.assertEqual([e['input']['index'] for e in tail[:4]], [1089, 1091, 1100, 1109])
        boom, closure = tail[-2:]
        self.assertEqual(boom['acknowledgment']['index'], 1113)
        self.assertIsNone(boom['input'])
        self.assertTrue(all('raw_native_row_hex' not in city
                            for city in boom['measurement']['observed_gaian_native_cities']))
        self.assertEqual([r['project_location_slot'] for r in closure['measurement']['settled_after_both']], [0, 1])
        bad = deepcopy(self.doc)
        bad['audit']['episodes'][6]['measurement']['native_labs'][1] = 0
        with self.assertRaises(ValueError):
            trace.validate(bad)

    def test_final_state_and_save(self):
        final = self.doc['route'][-1]
        world = self.doc['worlds'][final['world']]
        gaia = world['native']['players'][0]
        self.assertEqual((trace.oak_queue(world)['minerals'], gaia['research_target'],
                          gaia['research_accumulated']), (10, 33, 50))
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['number_of_preexisting_native_saves']), (1120, [437, 512], 139))
        self.assertEqual(save['actual_before_frame'], self.doc['original_journal'][-1]['actual_frame'])
        self.assertNotEqual(save['observed_named_frame'], save['actual_before_frame'])

    def test_only_exact_notice_frames_link(self):
        journal = {row['index']: row for row in self.doc['original_journal']}
        notices = self.doc['audit']['ui_measurements']
        markets = [n for n in notices if n['id'].endswith(':market')]
        self.assertEqual((len(markets), len(notices) - len(markets)), (10, 10))
        for notice in markets:
            measured = notice['measurement']['measured_paint']['sha256']
            actual = journal[notice['measurement']['original_pending_action'] + 1]
            link = notice['input']
            self.assertEqual(link is not None, measured == actual['actual_frame']['sha256'])
            if link:
                self.assertEqual(link['before_frame'], actual['actual_frame'])


class T1340PublishedTests(unittest.TestCase):
    def test_exact_published_original_locations(self):
        root = Path(__file__).parent
        source = RECOVERED_MMI_SOURCE
        raw = (root / source).read_bytes()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (5_181_336, '4eea22bbbed9a4a4d8c01967a3b936485e6149d4c696c2baa4e7a28f7f9f824b'))
        document = json.loads(raw)
        trace.validate(document)
        sidecar = source.with_name('citizen-gaian-my3441-geometry.json')
        raw_geometry = (root / sidecar).read_bytes()
        self.assertEqual(sha256(raw_geometry).hexdigest(),
                         '09307a4b130029974a8e6354face0ac7b1117b4f2e5d175e5313da820e2cf39e')
        indexed = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))
        rows = [r for r in indexed if r['case'] == source.stem]
        clicks = {row['original_action_index']: row for row in rows if row['pointer'].startswith('/original_inputs/')}
        regions = {(row['source'], row['pointer']): row for row in rows if row['kind'] == 'rectangle'}
        assert_civil_disorder_regions(self, rows, document, json.loads(raw_geometry), source)
        native = [r for r in rows if r['space'] == 'original-map-tile']
        self.assertEqual((len(clicks), len(regions), len(native)), (48, 370, 22_967))
        self.assertEqual(sum(name == sidecar.as_posix() for name, _ in regions), 264)
        self.assertEqual(sum('related_control' in r for r in clicks.values()), 37)
        choice = clicks[1078]
        link = choice['related_control']
        target = regions[link['source'], link['pointer']]
        self.assertEqual((choice['label'], choice['point'], target['bounds']),
                         ('DIGITAL SENTIENCE', [624, 253], [513, 206, 744, 587]))
        self.assertEqual(choice['viewport_sha256'], target['viewport_sha256'])
        for action_no, original_point in ((1089, [511, 432]), (1091, [511, 432]),
                                          (1100, [511, 492]), (1109, [511, 498])):
            click = clicks[action_no]
            self.assertEqual(click['point'], original_point)
            self.assertEqual(click['viewport_sha256'], click['related_control']['viewport_sha256'])
        settled = [r for r in native if '/settled_after_both/' in r['pointer']]
        self.assertEqual([(r['project'], r['point'], r['project_location_slot']) for r in settled],
                         [(105, [1, 3], 0), (87, [32, 20], 1)])
        self.assertEqual(clicks[1120]['transport_receipt_sha256'], document['audit']['save_game']['original_transport']['sha256'])

    def test_original_satellite_report_and_menu_points(self):
        root = Path(__file__).parent
        rows = [r for r in recovered_save_campaign_locations(root, ('point', 'rectangle'), source=RECOVERED_MMI_SOURCE)
                if r['case'].endswith('-same-year-satellite')]
        regions = {r['pointer']: r for r in rows if r['kind'] == 'rectangle'}
        clicks = [r for r in rows if r['kind'] == 'point']
        self.assertEqual((len(regions), len(clicks)), (79, 4))
        self.assertEqual([r['point'] for r in clicks], [[60, 539], [27, 375], [260, 231], [636, 520]])
        self.assertEqual([r['original_action_index'] for r in clicks if r['viewport_sha256'] == r['control_viewport_sha256']], [1034])
        for click in clicks:
            target = regions[click['control_pointer']]
            self.assertEqual(target['viewport_sha256'], click['control_viewport_sha256'])
            x, y = click['point']
            x0, y0, x1, y1 = target['bounds']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)
