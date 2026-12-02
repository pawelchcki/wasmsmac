"""Focused original T1380 checks using only authorized typed fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1380_extract as trace
from state_trace.original_route_locations import MAP_TILE, RECOVERED_CYBERNETIC_SOURCE, recovered_save_campaign_locations


class T1380Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1380_TYPED_FACTS', 'T1380_RECOVERY_FACTS', 'T1380_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior = (Path(os.environ[key]) for key in keys)
        cls.output = trace.serialize(cls.source, cls.prior)
        cls.doc = json.loads(cls.output)

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5148719, '48ca71229ebea08173d38e808a93e7f144ec1020b10360b09d9a379daec1a182'))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3481.json'
            path.write_bytes(self.output)
            stored = path.read_bytes()
            self.assertEqual(stored, self.output)
            trace.validate(json.loads(stored))

    def test_exact_seam_and_separate_notice_phases(self):
        prior = trace.pinned_json(self.prior, trace.PRIOR_SHA)
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(1374, 1447)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        focused, opened, summary = self.doc['audit']['episodes']
        actions = self.doc['audit']['same_year_social_engineering_actions']
        self.assertEqual([a['index'] for a in actions], [1371, 1372, 1373])
        self.assertEqual([a['point'] for a in actions[1:]], [[361, 459], [676, 525]])
        self.assertTrue(summary['measurement']['same_world_after_cancel'])
        self.assertEqual(summary['painted_model_focus'], [[2, 0, 0, 0], [2, 0, 0, 1]])
        for view, expected in ((opened, ['+4', '-1', '+1', '0']), (focused, ['+6', '-4', '+3', '+2'])):
            paint = {r['id']: r['label'] for r in view['paint']}
            self.assertEqual([paint[f'{name}-value'] for name in ('EFFIC', 'POLICE', 'PLANET', 'RESEARCH')],
                             expected)
            self.assertEqual(paint['net_income'], 'NET INCOME: -6')
        bad = deepcopy(self.doc)
        bad['audit']['same_year_social_engineering_actions'][2]['point'] = [345, 525]
        with self.assertRaises(ValueError):
            trace.validate(bad)

    def test_final_state_and_save(self):
        final = self.doc['route'][-1]
        world = self.doc['worlds'][final['world']]
        gaia = world['native']['players'][0]
        self.assertEqual((trace.oak_queue(world)['minerals'], gaia['research_target'],
                          gaia['research_accumulated']), (8, 21, 165))
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['number_of_preexisting_native_saves']), (1446, [437, 512], 143))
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


class T1380PublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        source = RECOVERED_CYBERNETIC_SOURCE
        cls.raw = (root / source).read_bytes()
        cls.geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
        cls.locations = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))

    def test_published_trace_and_independent_geometry(self):
        self.assertEqual((len(self.raw), sha256(self.raw).hexdigest()),
                         (5_148_719, '48ca71229ebea08173d38e808a93e7f144ec1020b10360b09d9a379daec1a182'))
        self.assertEqual((len(self.geometry), sha256(self.geometry).hexdigest()),
                         (107_541, '7aaaba448ba8588b78a329735e6877ceb5fb1ae7eb50442bb032fa66bc38eae1'))
        trace.validate(json.loads(self.raw))

    def test_two_whole_frame_cybernetic_physical_inputs(self):
        fields = [r for r in self.locations if r['case'].endswith('-same-year-cybernetic')]
        rectangles = {r['pointer']: r for r in fields if r['kind'] == 'rectangle'}
        clicks = {r['original_action_index']: r for r in fields if r.get('original_action_index') and r['kind'] == 'point'}
        self.assertEqual((len(rectangles), list(clicks)), (80, [1372, 1373]))
        self.assertEqual([r['point'] for r in clicks.values()], [[361, 459], [676, 525]])
        targets = [rectangles[r['control_pointer']] for r in clicks.values()]
        self.assertEqual([r['bounds'] for r in targets], [[288, 449, 434, 469], [595, 515, 757, 535]])
        self.assertTrue(all(r['viewport_sha256'] == r['control_viewport_sha256'] for r in clicks.values()))
        focus = [r for r in rectangles.values() if r['label'] == 'CYBERNETIC' and r.get('role') == 'option']
        self.assertEqual([r['element_state']['selected'] for r in focus], [False, True])

    def test_all_faction_native_policy_and_both_city_lab_readbacks(self):
        social = json.loads(self.geometry)['same_year_cybernetic_preview']
        stable = social['constant_native_readbacks']
        self.assertEqual(list(stable['all_original_policies']), list(map(str, range(1, 8))))
        self.assertEqual(list(stable['all_original_allocations']), list(map(str, range(1, 8))))
        reads = social['native_readback_phases']
        self.assertEqual([reads[s]['original_draft']['models'] for s in ('open', 'focused')], [[2, 0, 0, 0], [2, 0, 0, 1]])
        self.assertIsNone(reads['cancel-map']['original_draft'])
        self.assertEqual(reads['cancel-map']['original_native_world']['sha256'], social['terminal'])
        native = [r for r in self.locations if r['space'] == MAP_TILE and r.get('checkpoint') == 'cybernetic-native-city-readbacks']
        self.assertEqual([(r['point'], r['labs']) for r in native], [([0, 38], 5), ([4, 38], 6)])
