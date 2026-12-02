"""Focused original T1270 checks using only authorized typed fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1270_extract as trace
from state_trace.original_route_locations import (
    RECOVERED_ARMOR_CANCEL_SOURCE,
    recovered_save_campaign_locations,
)
from test_post_retirement_t1220 import assert_civil_disorder_regions


class T1270Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1270_TYPED_FACTS', 'T1270_RECOVERY_FACTS', 'T1270_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior = (Path(os.environ[key]) for key in keys)
        cls.output = trace.serialize(cls.source, cls.prior)
        cls.doc = json.loads(cls.output)

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5138310, '762794f6ae0b062714687d8721dda08e42f9b892149b56d610b59397427fef00'))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3371.json'
            path.write_bytes(self.output)
            stored = path.read_bytes()
            self.assertEqual(stored, self.output)
            trace.validate(json.loads(stored))

    def test_exact_seam_and_separate_workshop(self):
        prior = trace.pinned_json(self.prior, trace.PRIOR_SHA)
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(468, 541)))
        armor = self.doc['audit']['same_year_armor_extension']['trace']['measurement']
        self.assertEqual([r['index'] for r in armor['actual_original_actions']], list(range(458, 468)))
        self.assertEqual((armor['actual_original_armor_id'], armor['original_cancel_point']), (11, [727, 525]))
        bad = deepcopy(self.doc['audit']['same_year_armor_extension'])
        bad['trace']['measurement']['same_world_after_cancel'] = False
        with self.assertRaises(ValueError):
            trace.checked_armor(bad, self.doc['worlds'][self.doc['route'][0]['world']])

    def test_final_state_and_save(self):
        final = self.doc['route'][-1]
        world = self.doc['worlds'][final['world']]
        gaia = world['native']['players'][0]
        self.assertEqual((trace.oak_queue(world)['minerals'], gaia['research_target'],
                          gaia['research_accumulated']), (1, 50, 110))
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['number_of_preexisting_native_saves']), (540, [437, 512], 132))
        self.assertEqual(save['actual_before_frame'], self.doc['original_journal'][-1]['actual_frame'])
        self.assertNotEqual(save['observed_named_frame'], save['actual_before_frame'])

    def test_only_exact_notice_frames_link(self):
        journal = {row['index']: row for row in self.doc['original_journal']}
        notices = self.doc['audit']['ui_measurements']
        self.assertEqual(len(notices), 20)
        for notice in notices[::2]:
            measured = notice['measurement']['measured_paint']['sha256']
            actual = journal[notice['measurement']['original_pending_action'] + 1]
            link = notice['input']
            self.assertEqual(link is not None, measured == actual['actual_frame']['sha256'])
            if link:
                self.assertEqual(link['before_frame'], actual['actual_frame'])


class T1270PublishedTests(unittest.TestCase):
    def test_exact_published_original_locations(self):
        root = Path(__file__).parent
        source = RECOVERED_ARMOR_CANCEL_SOURCE
        raw = (root / source).read_bytes()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (5_138_310, '762794f6ae0b062714687d8721dda08e42f9b892149b56d610b59397427fef00'))
        document = json.loads(raw)
        trace.validate(document)
        sidecar = source.with_name('citizen-gaian-my3371-geometry.json')
        measured = (root / sidecar).read_bytes()
        self.assertEqual(sha256(measured).hexdigest(),
                         '6d3afacd3939a9cde0933fdefd3ccbde3a639c912bccdcfa1f87219bf1102702')
        rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))
        clicks = {row['original_action_index']: row for row in rows if row['pointer'].startswith('/original_inputs/')}
        regions = {(row['source'], row['pointer']): row for row in rows if row['kind'] == 'rectangle'}
        assert_civil_disorder_regions(self, rows, document, json.loads(measured), source)
        self.assertEqual((len(clicks), len(regions), sum(bool(row.get('actor')) for row in rows)), (41, 317, 22_957))
        self.assertEqual(sum(name == sidecar.as_posix() for name, _ in regions), 260)
        self.assertTrue(all(468 <= action <= 540 for action in clicks))
        linked = [row for row in clicks.values() if 'related_control' in row]
        self.assertEqual(len(linked), 29)
        for click in linked:
            link = click['related_control']
            target = regions[link['source'], link['pointer']]
            self.assertEqual(target['viewport_sha256'], click['viewport_sha256'])
            x, y = click['point']
            x0, y0, x1, y1 = target['bounds']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)
        save = clicks[540]
        self.assertEqual((save['point'], save['viewport_sha256']), ([437, 512], save['control_measurement_frame_sha256']))
        self.assertNotEqual(save['viewport_sha256'], save['control_viewport_sha256'])
        self.assertEqual(save['transport_receipt_sha256'], document['audit']['save_game']['original_transport']['sha256'])
