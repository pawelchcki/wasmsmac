"""Focused original T1360 checks using only authorized typed fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1360_extract as trace
from state_trace.original_route_locations import MAP_TILE, RECOVERED_OAK_STOCK_SOURCE, recovered_save_campaign_locations


class T1360Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1360_TYPED_FACTS', 'T1360_RECOVERY_FACTS', 'T1360_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior = (Path(os.environ[key]) for key in keys)
        cls.output = trace.serialize(cls.source, cls.prior)
        cls.doc = json.loads(cls.output)

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5139566, '1aa748d524e949dec71be5168bc4bc975c9d98d41918dd6b2ee39026042c696c'))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3461.json'
            path.write_bytes(self.output)
            stored = path.read_bytes()
            self.assertEqual(stored, self.output)
            trace.validate(json.loads(stored))

    def test_exact_seam_and_separate_notice_phases(self):
        prior = trace.pinned_json(self.prior, trace.PRIOR_SHA)
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(1209, 1286)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        nessus, power = self.doc['audit']['episodes']
        self.assertEqual([e['measurement']['pending_queue']['project'] for e in (nessus, power)], [-66, -67])
        self.assertEqual(nessus['acknowledgment']['index'], 1211)
        self.assertIsNone(nessus['input'])
        self.assertEqual(power['input']['index'], 1220)
        boundaries = self.doc['audit']['oak_stock_clearance']['boundaries']
        self.assertEqual([b['after']['year'] for b in boundaries], [3453, 3461])
        for before, after in ((b['before'], b['after']) for b in boundaries):
            self.assertEqual([s['queue']['minerals'] for s in (before, after)], [14, 0])
            self.assertEqual([s['observed_gaian_design74_actor_count'] for s in (before, after)], [0, 0])
        bad = deepcopy(self.doc)
        bad['audit']['oak_stock_clearance']['boundaries'][0]['after']['observed_gaian_design74_actor_count'] = 1
        with self.assertRaises(ValueError):
            trace.validate(bad)

    def test_final_state_and_save(self):
        final = self.doc['route'][-1]
        world = self.doc['worlds'][final['world']]
        gaia = world['native']['players'][0]
        self.assertEqual((trace.oak_queue(world)['minerals'], gaia['research_target'],
                          gaia['research_accumulated']), (0, 33, 270))
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['number_of_preexisting_native_saves']), (1285, [437, 512], 141))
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


class T1360PublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        source = RECOVERED_OAK_STOCK_SOURCE
        cls.raw = (root / source).read_bytes()
        cls.geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
        cls.locations = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))

    def test_published_trace_and_independent_geometry(self):
        self.assertEqual((len(self.raw), sha256(self.raw).hexdigest()),
                         (5_139_566, '1aa748d524e949dec71be5168bc4bc975c9d98d41918dd6b2ee39026042c696c'))
        self.assertEqual((len(self.geometry), sha256(self.geometry).hexdigest()),
                         (78_066, '7eb980116ae7c67e4cf0fe95cc0ee03df795148e9d4e1e81a1450b849acc8216'))
        trace.validate(json.loads(self.raw))

    def test_orbital_native_sites_and_source_frame_boundaries(self):
        moon = [r for r in self.locations if r.get('production_project') in (-66, -67)
                and r['space'] == MAP_TILE and '-orbital-build-' in r['checkpoint']]
        self.assertEqual([(r['point'], r['production_project']) for r in moon],
                         [([1, 53], -66), ([1, 53], -67)])
        self.assertEqual([r['actor'] for r in moon], [{'kind': 'base', 'owner_slot': 2, 'native_slot': 8}] * 2)
        phases = {r['original_action_index']: r for r in self.locations if r['kind'] == 'point'
                  and r.get('original_action_index') in (1211, 1220)}
        self.assertEqual([phases[i]['point'] for i in (1211, 1220)], [[511, 432]] * 2)
        first, second = phases[1211], phases[1220]
        self.assertNotEqual(first['control_viewport_sha256'], first['viewport_sha256'])
        self.assertEqual(first['control_measurement_frame_sha256'], first['viewport_sha256'])
        self.assertEqual(len(first['control_region_rgb_sha256']), 64)
        self.assertEqual(second['related_control']['viewport_sha256'], second['viewport_sha256'])
        self.assertNotIn('control_region_rgb_sha256', second)
