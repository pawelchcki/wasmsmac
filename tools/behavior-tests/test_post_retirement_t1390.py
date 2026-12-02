"""Focused original T1390 checks using only authorized typed fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1390_extract as trace
from state_trace.original_route_locations import MAP_TILE, RECOVERED_HERCULES_RECESSION_SOURCE, recovered_save_campaign_locations


class T1390Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1390_TYPED_FACTS', 'T1390_RECOVERY_FACTS', 'T1390_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior = (Path(os.environ[key]) for key in keys)
        cls.output = trace.serialize(cls.source, cls.prior)
        cls.doc = json.loads(cls.output)

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5143486, '4c0fae3ef1551238bbd45f9921872ca31f201782652485e933c9804023310d56'))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3491.json'
            path.write_bytes(self.output)
            stored = path.read_bytes()
            self.assertEqual(stored, self.output)
            trace.validate(json.loads(stored))

    def test_exact_seam_and_separate_notice_phases(self):
        prior = trace.pinned_json(self.prior, trace.PRIOR_SHA)
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(1447, 1528)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        hydroponics, receded, mining, power, approach = self.doc['audit']['episodes']
        self.assertEqual([e['input']['index'] for e in (hydroponics, mining, power)], [1498, 1507, 1518])
        self.assertEqual((approach['year'], receded['year']), (3470, 3490))
        self.assertEqual(receded['measurement']['elapsed_actual_notice_years'], 20)
        self.assertEqual(receded['measurement']['prior_original_approach_sha256'], approach['source']['sha256'])
        self.assertEqual(receded['acknowledgment']['index'], 1511)
        self.assertIsNone(receded['input'])
        self.assertEqual([s['year'] for s in self.doc['route'] if s['native']['unit_count'] == 2047], [3487])
        stage = self.doc['route'][6]
        self.assertEqual(len(self.doc['worlds'][stage['world']]['native']['units']), 2047)
        bad = deepcopy(self.doc)
        bad['route'][6]['native']['unit_count'] = 2048
        with self.assertRaises(ValueError):
            trace.validate(bad)

    def test_final_state_and_save(self):
        final = self.doc['route'][-1]
        world = self.doc['worlds'][final['world']]
        gaia = world['native']['players'][0]
        self.assertEqual((trace.oak_queue(world)['minerals'], gaia['research_target'],
                          gaia['research_accumulated']), (12, 21, 275))
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['number_of_preexisting_native_saves']), (1527, [437, 512], 144))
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


class T1390PublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        source = RECOVERED_HERCULES_RECESSION_SOURCE
        cls.raw = (root / source).read_bytes()
        cls.geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
        cls.locations = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))

    def test_published_trace_and_independent_geometry(self):
        self.assertEqual((len(self.raw), sha256(self.raw).hexdigest()),
                         (5_143_486, '4c0fae3ef1551238bbd45f9921872ca31f201782652485e933c9804023310d56'))
        self.assertEqual((len(self.geometry), sha256(self.geometry).hexdigest()),
                         (78_363, '1b4b43a515bbf80a51a04c14cb9143a8939324b03e93a0105c1ed84ef018620c'))
        trace.validate(json.loads(self.raw))

    def test_economist_and_planetologist_use_different_original_inputs(self):
        indices = (1498, 1507, 1509, 1511, 1518)
        phases = {r['original_action_index']: r for r in self.locations if r.get('original_action_index') in indices
                  and r['kind'] == 'point'}
        self.assertEqual([phases[i]['point'] for i in indices], [[511, 432]] * len(indices))
        self.assertTrue(phases[1509]['related_control']['pointer'].startswith('/audit/ui_measurements/'))
        self.assertTrue(phases[1511]['related_control']['pointer'].startswith('/original_episode_phases/'))
        self.assertNotEqual(phases[1509]['viewport_sha256'], phases[1511]['viewport_sha256'])
        self.assertNotEqual(phases[1511]['viewport_sha256'], phases[1511]['control_viewport_sha256'])
        self.assertEqual(len(phases[1511]['control_region_rgb_sha256']), 64)
        native = [r for r in self.locations if r['space'] == MAP_TILE and '-orbital-build-' in r['checkpoint']]
        self.assertEqual([(r['point'], r['production_project']) for r in native],
                         [([1, 53], -65), ([1, 53], -66), ([1, 53], -67)])
