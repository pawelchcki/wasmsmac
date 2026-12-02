"""Focused original T1290 checks using only authorized typed fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1290_extract as trace
from state_trace.original_route_locations import (
    RECOVERED_BIO_ENGINEERING_SOURCE,
    recovered_save_campaign_locations,
)
from test_post_retirement_t1220 import assert_civil_disorder_regions


class T1290Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1290_TYPED_FACTS', 'T1290_RECOVERY_FACTS', 'T1290_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior = (Path(os.environ[key]) for key in keys)
        cls.output = trace.serialize(cls.source, cls.prior)
        cls.doc = json.loads(cls.output)

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5150225, '44dde9e3148fd926a4d6b6c2e7855f4cd766b5444294ed3a50a74344a18cf1d5'))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3391.json'
            path.write_bytes(self.output)
            stored = path.read_bytes()
            self.assertEqual(stored, self.output)
            trace.validate(json.loads(stored))

    def test_exact_seam_and_separate_notice_phases(self):
        prior = trace.pinned_json(self.prior, trace.PRIOR_SHA)
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(620, 705)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        restored, panel, award, cards, directed, chosen, auth, project, hercules = self.doc['audit']['episodes']
        self.assertEqual(restored['measurement']['elapsed_between_actual_notice_years'], 11)
        self.assertEqual(restored['acknowledgment']['index'], 654)
        self.assertIsNone(restored['input'])
        self.assertIsNone(hercules['input'])
        self.assertEqual((panel['input']['index'], cards['input']['index']), (689, 691))
        self.assertEqual(len(cards['measurement']['first_card_row']), 3)
        self.assertEqual(award['measurement']['original_labs_at_award'], 319)
        self.assertEqual((auth['year'], auth['input']['index'], journal[695 - 620]['native_year']),
                         (3391, 695, 3390))
        self.assertEqual(project['measurement']['project_location_slot'], -1)
        bad = deepcopy(self.doc)
        bad['audit']['episodes'][7]['measurement']['project_location_slot'] = 0
        with self.assertRaises(ValueError):
            trace.validate(bad)

    def test_final_state_and_save(self):
        final = self.doc['route'][-1]
        world = self.doc['worlds'][final['world']]
        gaia = world['native']['players'][0]
        self.assertEqual((trace.oak_queue(world)['minerals'], gaia['research_target'],
                          gaia['research_accumulated']), (9, 41, 11))
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['number_of_preexisting_native_saves']), (704, [437, 512], 134))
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


class T1290PublishedTests(unittest.TestCase):
    def test_exact_published_original_locations(self):
        root = Path(__file__).parent
        source = RECOVERED_BIO_ENGINEERING_SOURCE
        raw = (root / source).read_bytes()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (5_150_225, '44dde9e3148fd926a4d6b6c2e7855f4cd766b5444294ed3a50a74344a18cf1d5'))
        document = json.loads(raw)
        trace.validate(document)
        sidecar = source.with_name('citizen-gaian-my3391-geometry.json')
        geometry = (root / sidecar).read_bytes()
        self.assertEqual(sha256(geometry).hexdigest(),
                         '59030bd504ec1fe795ba2cef8dc1e0b1ad1aaadb552e7fa0ec3fca1ebf37e7b7')
        rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))
        clicks = {row['original_action_index']: row for row in rows if row['pointer'].startswith('/original_inputs/')}
        regions = {(row['source'], row['pointer']): row for row in rows if row['kind'] == 'rectangle'}
        assert_civil_disorder_regions(self, rows, document, json.loads(geometry), source)
        self.assertEqual((len(clicks), len(regions), sum(bool(row.get('actor')) for row in rows)), (47, 347, 22_959))
        self.assertEqual(sum(name == sidecar.as_posix() for name, _ in regions), 269)
        self.assertEqual(sum('related_control' in row for row in clicks.values()), 34)
        for action_no, point in ((654, [511, 432]), (682, [511, 432]), (684, [511, 432]),
                                 (689, [512, 658]), (691, [510, 200]), (695, [511, 432])):
            click = clicks[action_no]
            link = click['related_control']
            target = regions[link['source'], link['pointer']]
            self.assertEqual(click['point'], point)
            self.assertEqual(click['viewport_sha256'], target['viewport_sha256'])
            x, y = point
            x0, y0, x1, y1 = target['bounds']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)
        phases = json.loads(geometry)['original_episode_phases']
        for phase in phases:
            click = clicks[phase['actual_input_index']]
            self.assertEqual(click['control_viewport_sha256'], phase['named_frame_sha256'])
            self.assertNotEqual(click['viewport_sha256'], click['control_viewport_sha256'])
            self.assertEqual(click['control_region_rgb_sha256'], phase['matched_rgb_regions']['ok'])
        self.assertEqual(clicks[691]['label'], 'MIND/MACHINE INTERFACE')
        self.assertEqual(clicks[704]['transport_receipt_sha256'], document['audit']['save_game']['original_transport']['sha256'])
        vaccine = [row for row in rows if row['label'] == 'The Hive Longevity Vaccine queue']
        self.assertEqual([(r['point'], r['production_project'], r['production_minerals']) for r in vaccine],
                         [([1, 3], 162, 11222), ([1, 3], -84, 11262)])
