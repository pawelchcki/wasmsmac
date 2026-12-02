"""Focused original T1280 checks using only authorized typed fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1280_extract as trace
from state_trace.original_route_locations import (
    RECOVERED_SUNSPOT_SOURCE,
    recovered_save_campaign_locations,
)
from test_post_retirement_t1220 import assert_civil_disorder_regions


class T1280Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1280_TYPED_FACTS', 'T1280_RECOVERY_FACTS', 'T1280_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior = (Path(os.environ[key]) for key in keys)
        cls.output = trace.serialize(cls.source, cls.prior)
        cls.doc = json.loads(cls.output)

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5144078, 'c02bb7c9e867796277204848adb6eff7e7d9513dd00b190dcce04f62f5d36170'))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3381.json'
            path.write_bytes(self.output)
            stored = path.read_bytes()
            self.assertEqual(stored, self.output)
            trace.validate(json.loads(stored))

    def test_exact_seam_and_separate_notice_phases(self):
        prior = trace.pinned_json(self.prior, trace.PRIOR_SHA)
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(541, 620)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        sunspot, bracket, offer, selected = self.doc['audit']['episodes']
        self.assertIsNone(sunspot['input'])
        self.assertEqual([offer['input']['index'], selected['input']['index']], [568, 569])
        self.assertEqual([r['index'] for r in bracket['measurement']['actual_original_acknowledgment_inputs']],
                         [564, 566, 568, 569])
        self.assertEqual([r['actual_hive_reserve'] for r in bracket['measurement']['world_readbacks']],
                         [53089] + [57352] * 5)
        bad = deepcopy(self.doc)
        bad['audit']['episodes'][1]['measurement']['world_readbacks'][2]['actual_hive_reserve'] += 1
        with self.assertRaises(ValueError):
            trace.validate(bad)

    def test_final_state_and_save(self):
        final = self.doc['route'][-1]
        world = self.doc['worlds'][final['world']]
        gaia = world['native']['players'][0]
        self.assertEqual((trace.oak_queue(world)['minerals'], gaia['research_target'],
                          gaia['research_accumulated']), (5, 50, 220))
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['number_of_preexisting_native_saves']), (619, [437, 512], 133))
        self.assertEqual(save['actual_before_frame'], self.doc['original_journal'][-1]['actual_frame'])
        self.assertNotEqual(save['observed_named_frame'], save['actual_before_frame'])

    def test_only_exact_notice_frames_link(self):
        journal = {row['index']: row for row in self.doc['original_journal']}
        notices = self.doc['audit']['ui_measurements']
        markets = [n for n in notices if n['id'].endswith(':market')]
        self.assertEqual((len(markets), len(notices) - len(markets)), (10, 9))
        self.assertEqual([(n['year'], journal[n['input']['index']]['native_year']) for n in markets[-2:]],
                         [(3380, 3379), (3381, 3380)])
        for notice in markets:
            measured = notice['measurement']['measured_paint']['sha256']
            actual = journal[notice['measurement']['original_pending_action'] + 1]
            link = notice['input']
            self.assertEqual(link is not None, measured == actual['actual_frame']['sha256'])
            if link:
                self.assertEqual(link['before_frame'], actual['actual_frame'])


class T1280PublishedTests(unittest.TestCase):
    def test_exact_published_original_locations(self):
        root = Path(__file__).parent
        source = RECOVERED_SUNSPOT_SOURCE
        raw = (root / source).read_bytes()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (5_144_078, 'c02bb7c9e867796277204848adb6eff7e7d9513dd00b190dcce04f62f5d36170'))
        document = json.loads(raw)
        trace.validate(document)
        sidecar = source.with_name('citizen-gaian-my3381-geometry.json')
        geometry = (root / sidecar).read_bytes()
        self.assertEqual(sha256(geometry).hexdigest(),
                         '50b5d8f31891439bc748511ec9fad0d676ac22c88811a3d4a7a4da3dccee3595')
        rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))
        clicks = {row['original_action_index']: row for row in rows if row['pointer'].startswith('/original_inputs/')}
        regions = {(row['source'], row['pointer']): row for row in rows if row['kind'] == 'rectangle'}
        assert_civil_disorder_regions(self, rows, document, json.loads(geometry), source)
        self.assertEqual((len(clicks), len(regions), sum(bool(row.get('actor')) for row in rows)), (44, 322, 22_957))
        self.assertEqual(sum(name == sidecar.as_posix() for name, _ in regions), 265)
        self.assertEqual(sum('related_control' in row for row in clicks.values()), 30)
        for action_no, label, point in ((564, 'OK', [511, 432]), (566, 'OK', [511, 432]),
                                        (568, 'PROCEED', [511, 452]), (569, 'OK', [675, 482])):
            click = clicks[action_no]
            link = click['related_control']
            target = regions[link['source'], link['pointer']]
            self.assertEqual((click['label'], click['point']), (label, point))
            self.assertEqual(click['viewport_sha256'], target['viewport_sha256'])
            x, y = point
            x0, y0, x1, y1 = target['bounds']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)
        phase = json.loads(geometry)['original_episode_phases'][0]
        disruption = clicks[566]
        self.assertEqual(disruption['control_measurement_frame_sha256'], disruption['viewport_sha256'])
        self.assertEqual(disruption['control_viewport_sha256'], phase['named_frame_sha256'])
        self.assertNotEqual(disruption['viewport_sha256'], disruption['control_viewport_sha256'])
        self.assertEqual(disruption['control_region_rgb_sha256'], phase['matched_rgb_regions']['ok'])
        self.assertEqual(clicks[619]['transport_receipt_sha256'], document['audit']['save_game']['original_transport']['sha256'])
