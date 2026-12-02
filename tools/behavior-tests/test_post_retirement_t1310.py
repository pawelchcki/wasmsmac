"""Focused original T1310 checks using only authorized typed fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1310_extract as trace
from state_trace.original_route_locations import RECOVERED_NETWORK_OVERLOAD_SOURCE, recovered_save_campaign_locations
from test_post_retirement_t1220 import assert_civil_disorder_regions


class T1310Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1310_TYPED_FACTS', 'T1310_RECOVERY_FACTS', 'T1310_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior = (Path(os.environ[key]) for key in keys)
        cls.output = trace.serialize(cls.source, cls.prior)
        cls.doc = json.loads(cls.output)

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5151839, '4e83c9f076226265fb4b3aa7f5d54542ffc9a7b76e468083d1039cd1265591aa'))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3411.json'
            path.write_bytes(self.output)
            stored = path.read_bytes()
            self.assertEqual(stored, self.output)
            trace.validate(json.loads(stored))

    def test_exact_seam_and_separate_notice_phases(self):
        prior = trace.pinned_json(self.prior, trace.PRIOR_SHA)
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(785, 868)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        workshop, overload, hydroponics, mining, power, receded = self.doc['audit']['episodes']
        draft = workshop['measurement']
        self.assertEqual([a['index'] for a in draft['original_actions']], list(range(780, 785)))
        self.assertTrue(draft['same_world_after_cancel'])
        self.assertEqual([m['original_quotes']['base_cost']['value'] for m in draft['paint_quotes']], [48, 72])
        self.assertEqual(overload['acknowledgment']['index'], 837)
        self.assertIsNone(overload['input'])
        self.assertEqual([s['labs'] for s in overload['measurement']['samples']], [187, 187, 187, 0])
        self.assertEqual([e['input']['index'] for e in (hydroponics, mining, power, receded)],
                         [815, 824, 833, 853])
        self.assertNotIn('raw_native_facility_bytes_hex', overload['measurement']['facility_native_pending'][0])
        bad = deepcopy(self.doc)
        bad['audit']['episodes'][1]['measurement']['facility_native_pending'][0]['network_node_installed'] = True
        with self.assertRaises(ValueError):
            trace.validate(bad)

    def test_final_state_and_save(self):
        final = self.doc['route'][-1]
        world = self.doc['worlds'][final['world']]
        gaia = world['native']['players'][0]
        self.assertEqual((trace.oak_queue(world)['minerals'], gaia['research_target'],
                          gaia['research_accumulated']), (1, 41, 44))
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['number_of_preexisting_native_saves']), (867, [437, 512], 136))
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


class T1310PublishedTests(unittest.TestCase):
    def test_exact_published_original_overload_and_workshop_quotes(self):
        root = Path(__file__).parent
        source = RECOVERED_NETWORK_OVERLOAD_SOURCE
        raw = (root / source).read_bytes()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (5_151_839, '4e83c9f076226265fb4b3aa7f5d54542ffc9a7b76e468083d1039cd1265591aa'))
        document = json.loads(raw)
        trace.validate(document)
        sidecar = source.with_name('citizen-gaian-my3411-geometry.json')
        geometry = (root / sidecar).read_bytes()
        self.assertEqual(sha256(geometry).hexdigest(),
                         'c967fb6a0214b3241ca1719ca85bc65a739b008ed93ad8a65f137464238c068a')
        rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))
        clicks = {row['original_action_index']: row for row in rows if row['pointer'].startswith('/original_inputs/')}
        regions = {(row['source'], row['pointer']): row for row in rows if row['kind'] == 'rectangle'}
        assert_civil_disorder_regions(self, rows, document, json.loads(geometry), source)
        self.assertEqual((len(clicks), len(regions), sum(bool(row.get('actor')) for row in rows)), (46, 343, 22_962))
        self.assertEqual(sum(name == sidecar.as_posix() for name, _ in regions), 265)
        self.assertEqual(sum('related_control' in row for row in clicks.values()), 35)
        overload = clicks[837]
        phase = json.loads(geometry)['original_episode_phases'][0]
        link = overload['related_control']
        button = regions[link['source'], link['pointer']]
        self.assertEqual((overload['point'], button['bounds']), ([511, 352], [181, 342, 841, 362]))
        self.assertEqual(overload['viewport_sha256'], button['viewport_sha256'])
        self.assertNotEqual(overload['viewport_sha256'], phase['named_frame_sha256'])
        self.assertEqual(overload['control_region_rgb_sha256'], phase['matched_rgb_regions']['ok'])
        self.assertEqual(clicks[867]['transport_receipt_sha256'], document['audit']['save_game']['original_transport']['sha256'])
        locations = [(r['point'], r['facility_installed']) for r in rows if r.get('facility') == 8]
        self.assertEqual(locations, [([0, 38], False), ([4, 38], False)])
        orbital = [(r['point'], r['production_project']) for r in rows if r['label'] == 'Morgan Collections']
        self.assertEqual(orbital, [([1, 53], -65), ([1, 53], -66), ([1, 53], -67)])
        quotes = [r for r in regions.values() if r.get('role') == 'quote-numeral']
        self.assertEqual([r['value'] for r in quotes], [48, 48, 72, 72])
        self.assertEqual(len({r['viewport_sha256'] for r in quotes}), 2)
