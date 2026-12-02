"""Focused original T1300 checks using only authorized typed fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1300_extract as trace
from state_trace.original_route_locations import RECOVERED_VACCINE_SOURCE, recovered_save_campaign_locations
from test_post_retirement_t1220 import assert_civil_disorder_regions


class T1300Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1300_TYPED_FACTS', 'T1300_RECOVERY_FACTS', 'T1300_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior = (Path(os.environ[key]) for key in keys)
        cls.output = trace.serialize(cls.source, cls.prior)
        cls.doc = json.loads(cls.output)

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5145424, 'de726ebb441f5eb9306b105f24de9c0121518ae755a2be8954df9fe745a002a6'))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3401.json'
            path.write_bytes(self.output)
            stored = path.read_bytes()
            self.assertEqual(stored, self.output)
            trace.validate(json.loads(stored))

    def test_exact_seam_and_separate_notice_phases(self):
        prior = trace.pinned_json(self.prior, trace.PRIOR_SHA)
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(705, 780)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        auth, completion, native, chronology, settled = self.doc['audit']['episodes']
        self.assertTrue(auth['historical'])
        self.assertEqual(chronology['measurement']['original_actions'][0]['index'], 695)
        self.assertEqual(completion['acknowledgment']['index'], 707)
        self.assertIsNone(completion['input'])
        self.assertEqual(completion['measurement']['original_ok_bounds'], [182, 482, 840, 502])
        self.assertEqual([e['project_location_slot'] for e in completion['measurement']['registries']], [-1, 0])
        self.assertEqual([(e['measurement']['project_city_queues'][0]['project'],
                           e['measurement']['project_city_queues'][0]['minerals']) for e in (native, settled)],
                         [(-84, 11142), (131, 11142)])
        bad = deepcopy(self.doc)
        bad['audit']['episodes'][2]['measurement']['project_location_slot'] = -1
        with self.assertRaises(ValueError):
            trace.validate(bad)

    def test_final_state_and_save(self):
        final = self.doc['route'][-1]
        world = self.doc['worlds'][final['world']]
        gaia = world['native']['players'][0]
        self.assertEqual((trace.oak_queue(world)['minerals'], gaia['research_target'],
                          gaia['research_accumulated']), (13, 41, 121))
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['number_of_preexisting_native_saves']), (779, [437, 512], 135))
        self.assertEqual(save['actual_before_frame'], self.doc['original_journal'][-1]['actual_frame'])
        self.assertNotEqual(save['observed_named_frame'], save['actual_before_frame'])

    def test_only_exact_notice_frames_link(self):
        journal = {row['index']: row for row in self.doc['original_journal']}
        notices = self.doc['audit']['ui_measurements']
        markets = [n for n in notices if n['id'].endswith(':market')]
        self.assertEqual((len(markets), len(notices) - len(markets)), (10, 10))
        self.assertEqual([n['year'] for n in markets if n['input'] is None], [3392])
        for notice in markets:
            measured = notice['measurement']['measured_paint']['sha256']
            actual = journal[notice['measurement']['original_pending_action'] + 1]
            link = notice['input']
            self.assertEqual(link is not None, measured == actual['actual_frame']['sha256'])
            if link:
                self.assertEqual(link['before_frame'], actual['actual_frame'])


class T1300PublishedTests(unittest.TestCase):
    def test_exact_published_original_vaccine_and_market_locations(self):
        root = Path(__file__).parent
        source = RECOVERED_VACCINE_SOURCE
        raw = (root / source).read_bytes()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (5_145_424, 'de726ebb441f5eb9306b105f24de9c0121518ae755a2be8954df9fe745a002a6'))
        document = json.loads(raw)
        trace.validate(document)
        sidecar = source.with_name('citizen-gaian-my3401-geometry.json')
        geometry = (root / sidecar).read_bytes()
        self.assertEqual(sha256(geometry).hexdigest(),
                         'de019ab4a89b75faeb68f6f519d0c64ce6f3924f9cfb5a1c8d0bfeb08cec43f6')
        rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))
        clicks = {row['original_action_index']: row for row in rows if row['pointer'].startswith('/original_inputs/')}
        regions = {(row['source'], row['pointer']): row for row in rows if row['kind'] == 'rectangle'}
        assert_civil_disorder_regions(self, rows, document, json.loads(geometry), source)
        self.assertEqual((len(clicks), len(regions), sum(bool(row.get('actor')) for row in rows)), (42, 327, 22_960))
        self.assertEqual(sum(name == sidecar.as_posix() for name, _ in regions), 270)
        self.assertEqual(sum('related_control' in row for row in clicks.values()), 31)
        for phase in json.loads(geometry)['original_episode_phases']:
            index = phase['actual_input_index']
            click = clicks[index]
            link = click['related_control']
            target = regions[link['source'], link['pointer']]
            self.assertEqual(click['viewport_sha256'], target['viewport_sha256'])
            self.assertEqual(click['control_viewport_sha256'], phase['named_frame_sha256'])
            self.assertNotEqual(click['viewport_sha256'], click['control_viewport_sha256'])
            self.assertEqual(click['control_region_rgb_sha256'], phase['matched_rgb_regions']['ok'])
        self.assertEqual(clicks[707]['point'], [511, 492])
        self.assertEqual(clicks[709]['point'], [511, 432])
        self.assertEqual(clicks[779]['transport_receipt_sha256'], document['audit']['save_game']['original_transport']['sha256'])
        vaccine = [row for row in rows if row.get('installed_project') == 84]
        self.assertEqual([(r['point'], r['production_project'], r['production_minerals']) for r in vaccine],
                         [([1, 3], -84, 11142), ([1, 3], 131, 11142)])
        preinstall, installed = document['audit']['episodes'][1]['measurement']['registries']
        self.assertEqual(installed, document['audit']['episodes'][2]['measurement'])
        registry, = [row for row in rows if row['pointer'].startswith('/audit/episodes/1/measurement/registries/')]
        self.assertEqual(registry['pointer'], '/audit/episodes/1/measurement/registries/0/project_city_queues/0/tile')
        self.assertEqual((registry['point'], registry['project_location_slot'], registry['production_minerals']),
                         ([1, 3], -1, 11262))
        self.assertEqual(registry['source_receipt_sha256'], preinstall['checkpoint_sha256'])
        self.assertEqual(vaccine[0]['viewport_sha256'], installed['frame_sha256'])
        self.assertEqual(vaccine[0]['native_world_sha256'], installed['checkpoint_sha256'])
        self.assertEqual(vaccine[0]['project_location_slot'], installed['project_location_slot'])
