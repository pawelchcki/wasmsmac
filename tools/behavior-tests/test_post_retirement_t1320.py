"""Focused original T1320 checks using only authorized typed fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1320_extract as trace
from state_trace.original_route_locations import RECOVERED_NETWORK_NODE_SOURCE, recovered_save_campaign_locations
from test_post_retirement_t1220 import assert_civil_disorder_regions


class T1320Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1320_TYPED_FACTS', 'T1320_RECOVERY_FACTS', 'T1320_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior = (Path(os.environ[key]) for key in keys)
        cls.output = trace.serialize(cls.source, cls.prior)
        cls.doc = json.loads(cls.output)

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5171845, 'a7ce03e86fe8efb4fd3e5830bc21e458b2867cc656f2489430378a41024101dd'))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3421.json'
            path.write_bytes(self.output)
            stored = path.read_bytes()
            self.assertEqual(stored, self.output)
            trace.validate(json.loads(stored))

    def test_exact_seam_and_separate_notice_phases(self):
        prior = trace.pinned_json(self.prior, trace.PRIOR_SHA)
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(875, 948)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        picker, rollover = self.doc['audit']['episodes']
        actions = self.doc['audit']['same_year_network_node_actions']
        self.assertEqual([a['index'] for a in actions], list(range(868, 875)))
        self.assertEqual([a['point'] for a in actions[-3:]], [[647, 123], [665, 515], [649, 523]])
        self.assertEqual(picker['measurement']['focus_indices'], [27, 13])
        self.assertTrue(picker['measurement']['same_world_after_cancel'])
        audit = rollover['measurement']
        self.assertEqual((len(audit['checkpoints']), len(audit['observed_mineral_rollovers'])), (81, 10))
        bad = deepcopy(self.doc)
        bad['audit']['episodes'][1]['measurement']['checkpoints'][-1]['observed_gaian_q74_actor_count'] = 1
        with self.assertRaises(ValueError):
            trace.validate(bad)

    def test_final_state_and_save(self):
        final = self.doc['route'][-1]
        world = self.doc['worlds'][final['world']]
        gaia = world['native']['players'][0]
        self.assertEqual((trace.oak_queue(world)['minerals'], gaia['research_target'],
                          gaia['research_accumulated']), (5, 41, 154))
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['number_of_preexisting_native_saves']), (947, [437, 512], 137))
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


class T1320PublishedTests(unittest.TestCase):
    def test_exact_published_original_ordinary_and_same_year_locations(self):
        root = Path(__file__).parent
        source = RECOVERED_NETWORK_NODE_SOURCE
        raw = (root / source).read_bytes()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (5_171_845, 'a7ce03e86fe8efb4fd3e5830bc21e458b2867cc656f2489430378a41024101dd'))
        document = json.loads(raw)
        trace.validate(document)
        sidecar = source.with_name('citizen-gaian-my3421-geometry.json')
        geometry = (root / sidecar).read_bytes()
        self.assertEqual(sha256(geometry).hexdigest(),
                         '088d8f61df09398426f094510b81047598bf1e6864c720aac0b083db9195c744')
        indexed = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))
        ordinary = [r for r in indexed if r['case'] == source.stem]
        clicks = {r['original_action_index']: r for r in ordinary if r['pointer'].startswith('/original_inputs/')}
        regions = [r for r in ordinary if r['kind'] == 'rectangle']
        assert_civil_disorder_regions(self, ordinary, document, json.loads(geometry), source)
        self.assertEqual((len(clicks), len(regions), sum(bool(r.get('actor')) for r in ordinary)), (41, 317, 22_957))
        self.assertEqual(sum(r['source'] == sidecar.as_posix() for r in regions), 260)
        self.assertEqual(clicks[947]['transport_receipt_sha256'], document['audit']['save_game']['original_transport']['sha256'])
        same_year = [r for r in indexed if r['case'].endswith('-same-year-node')]
        bounds = {r['pointer']: r for r in same_year if r['kind'] == 'rectangle'}
        self.assertEqual(len(bounds), 35)
        physical = {r['original_action_index']: r for r in same_year if 'control_pointer' in r}
        self.assertEqual(list(physical), [869, 870, 871, 872, 873, 874])
        self.assertEqual([i for i, r in physical.items() if r['viewport_sha256'] != r['control_viewport_sha256']], [869, 870])
        for click in physical.values():
            target = bounds[click['control_pointer']]
            self.assertEqual(target['viewport_sha256'], click['control_viewport_sha256'])
            self.assertEqual(click['viewport_sha256'], click['control_measurement_frame_sha256'])
            x, y = click['point']
            x0, y0, x1, y1 = target['bounds']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)
        card = bounds[physical[872]['control_pointer']]
        self.assertEqual((card['bounds'], physical[872]['point']), ([581, 69, 713, 174], [647, 123]))
        city, = [r for r in same_year if r.get('actor')]
        self.assertEqual((city['point'], city['actor']['native_slot']), ([0, 38], 35))
