"""Focused original T1330 checks using only authorized typed fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1330_extract as trace
from state_trace.original_route_locations import RECOVERED_HAIL_SOURCE, recovered_save_campaign_locations
from test_post_retirement_t1220 import assert_civil_disorder_regions


class T1330Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1330_TYPED_FACTS', 'T1330_RECOVERY_FACTS', 'T1330_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior = (Path(os.environ[key]) for key in keys)
        cls.output = trace.serialize(cls.source, cls.prior)
        cls.doc = json.loads(cls.output)

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5150764, '024644754d127408ad2da38e85b426363efee9f4fbb8cd0ed71aa2e0614a5d70'))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3431.json'
            path.write_bytes(self.output)
            stored = path.read_bytes()
            self.assertEqual(stored, self.output)
            trace.validate(json.loads(stored))

    def test_exact_seam_and_separate_notice_phases(self):
        prior = trace.pinned_json(self.prior, trace.PRIOR_SHA)
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(948, 1031)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        hail, city, nutrient, paired, *orbitals = self.doc['audit']['episodes']
        self.assertEqual(hail['measurement']['sampled_world_solar_totals'], [7, 7, 7, 5])
        self.assertEqual([r['tile'] for r in hail['measurement']['lost_solar']], [[3, 3], [4, 2]])
        self.assertEqual([e['acknowledgment']['index'] for e in (hail, nutrient)], [1007, 1016])
        self.assertTrue(all(e['input'] is None for e in (hail, nutrient)))
        self.assertEqual(paired['measurement']['oak_resource_items']['after'], 537956355)
        self.assertEqual([e['input']['index'] for e in orbitals], [985, 994, 1003])
        bad = deepcopy(self.doc)
        bad['audit']['episodes'][0]['measurement']['lost_solar'][0]['tile'] = [5, 3]
        with self.assertRaises(ValueError):
            trace.validate(bad)

    def test_final_state_and_save(self):
        final = self.doc['route'][-1]
        world = self.doc['worlds'][final['world']]
        gaia = world['native']['players'][0]
        self.assertEqual((trace.oak_queue(world)['minerals'], gaia['research_target'],
                          gaia['research_accumulated']), (9, 41, 264))
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['number_of_preexisting_native_saves']), (1030, [437, 512], 138))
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


class T1330PublishedTests(unittest.TestCase):
    def test_exact_published_original_hail_nutrient_and_orbital_locations(self):
        root = Path(__file__).parent
        source = RECOVERED_HAIL_SOURCE
        raw = (root / source).read_bytes()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (5_150_764, '024644754d127408ad2da38e85b426363efee9f4fbb8cd0ed71aa2e0614a5d70'))
        document = json.loads(raw)
        trace.validate(document)
        sidecar = source.with_name('citizen-gaian-my3431-geometry.json')
        raw_geometry = (root / sidecar).read_bytes()
        self.assertEqual(sha256(raw_geometry).hexdigest(),
                         '0c20a6184babdc8be69e25becac7de942698dcfb38e4616922d6f175aade1054')
        rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))
        clicks = {row['original_action_index']: row for row in rows if row['pointer'].startswith('/original_inputs/')}
        regions = {(row['source'], row['pointer']): row for row in rows if row['kind'] == 'rectangle'}
        assert_civil_disorder_regions(self, rows, document, json.loads(raw_geometry), source)
        native = [r for r in rows if r['space'] == 'original-map-tile']
        self.assertEqual((len(clicks), len(regions), len(native)), (46, 335, 22_964))
        self.assertEqual(sum(name == sidecar.as_posix() for name, _ in regions), 269)
        for phase in json.loads(raw_geometry)['original_episode_phases']:
            index = phase['actual_input_index']
            click = clicks[index]
            control = click['related_control']
            element = regions[control['source'], control['pointer']]
            self.assertEqual(click['point'], [511, 432])
            self.assertEqual(click['viewport_sha256'], element['viewport_sha256'])
            self.assertNotEqual(click['viewport_sha256'], phase['named_frame_sha256'])
            self.assertEqual(click['control_region_rgb_sha256'], phase['matched_rgb_regions']['ok'])
        self.assertEqual(clicks[1030]['transport_receipt_sha256'], document['audit']['save_game']['original_transport']['sha256'])
        changed = [(r['point'], r['changed_item_mask']) for r in native if 'changed_item_mask' in r]
        self.assertEqual(changed, [([3, 3], 64), ([4, 2], 64), ([4, 38], 1024)])
        city, = [r for r in native if r['label'] == 'Socialism Tunnels']
        self.assertEqual((city['point'], city['actor']['native_slot']), ([5, 3], 18))
        self.assertEqual([r['production_project'] for r in native if r['label'] == 'Morgan Collections'], [-65, -66, -67])
