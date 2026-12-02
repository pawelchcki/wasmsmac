"""Focused original T1350 checks using only authorized typed fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1350_extract as trace
from state_trace.original_route_locations import (
    MAP_TILE, RECOVERED_BOOM_EXPIRY_SOURCE, VIEWPORT_SPACE, recovered_save_campaign_locations,
)


class T1350Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1350_TYPED_FACTS', 'T1350_RECOVERY_FACTS', 'T1350_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior = (Path(os.environ[key]) for key in keys)
        cls.output = trace.serialize(cls.source, cls.prior)
        cls.doc = json.loads(cls.output)

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5166805, '80e0f7a9d0b2772dc62f61b8485c0256a270af7a438f7ba3d0a9ce8a251130b8'))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3451.json'
            path.write_bytes(self.output)
            stored = path.read_bytes()
            self.assertEqual(stored, self.output)
            trace.validate(json.loads(stored))

    def test_exact_seam_and_separate_notice_phases(self):
        prior = trace.pinned_json(self.prior, trace.PRIOR_SHA)
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(1130, 1209)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        workshop, title, story, interlude, transport, fungus, boom = self.doc['audit']['episodes']
        self.assertEqual([a['index'] for a in self.doc['audit']['same_year_workshop_actions']],
                         list(range(1121, 1130)))
        self.assertTrue(workshop['measurement']['same_world_after_cancel'])
        self.assertEqual(title['input']['index'], 1172)
        self.assertEqual(story['measurement']['verified_story_body_bounds'], [25, 194, 630, 569])
        self.assertEqual(transport['measurement']['original_game_action'], [314, 326])
        self.assertEqual(transport['measurement']['transport_exit_code'], 0)
        self.assertTrue(transport['separate_input_scope'])
        self.assertEqual(fungus['input']['index'], 1174)
        self.assertEqual(fungus['measurement']['observed_terrain_tile'], [5, 33])
        self.assertEqual([s['nearby_oak']['row_byte_292'] for s in boom['measurement']['settled_city_samples']],
                         [0, *range(10, -1, -1)])
        bad = deepcopy(self.doc)
        bad['audit']['episodes'][4]['measurement']['transport_exit_code'] = 1
        with self.assertRaises(ValueError):
            trace.validate(bad)

    def test_final_state_and_save(self):
        final = self.doc['route'][-1]
        world = self.doc['worlds'][final['world']]
        gaia = world['native']['players'][0]
        self.assertEqual((trace.oak_queue(world)['minerals'], gaia['research_target'],
                          gaia['research_accumulated']), (12, 33, 160))
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['number_of_preexisting_native_saves']), (1208, [437, 512], 140))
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


class T1350PublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        source = RECOVERED_BOOM_EXPIRY_SOURCE
        cls.raw = (root / source).read_bytes()
        cls.geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
        cls.locations = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))

    def test_published_trace_and_independent_geometry(self):
        self.assertEqual((len(self.raw), sha256(self.raw).hexdigest()),
                         (5_166_805, '80e0f7a9d0b2772dc62f61b8485c0256a270af7a438f7ba3d0a9ce8a251130b8'))
        self.assertEqual((len(self.geometry), sha256(self.geometry).hexdigest()),
                         (124_921, 'b7bf75d9e603dd62cb4f2e7d467dbfb3e7b77a43b7d3ce6c1aa89eafd9894994'))
        trace.validate(json.loads(self.raw))

    def test_drop_pods_and_copter_original_controls(self):
        workshop = [r for r in self.locations if r['case'].endswith('-same-year-workshop')]
        rectangles = {r['pointer']: r for r in workshop if r['kind'] == 'rectangle'}
        actions = {r['original_action_index']: r for r in workshop if r['kind'] == 'point'}
        self.assertEqual((len(rectangles), list(actions)), (172, list(range(1122, 1130))))
        for ordinal, action in actions.items():
            target = rectangles[action['control_pointer']]
            self.assertEqual(action['control_viewport_sha256'], target['viewport_sha256'])
            self.assertEqual(action['viewport_sha256'], action['control_measurement_frame_sha256'])
            self.assertEqual(action['viewport_sha256'] != target['viewport_sha256'], ordinal == 1122)
            x, y = action['point']
            x0, y0, x1, y1 = target['bounds']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)
        self.assertEqual(rectangles[actions[1123]['control_pointer']]['element_state'], {'selected': False})
        selected = [r for r in rectangles.values() if r.get('role') == 'option'
                    and 'DROP PODS' in r['label'] and r['original_action_index'] == 1124]
        self.assertEqual([r['element_state'] for r in selected], [{'selected': True}])
        self.assertEqual(rectangles[actions[1126]['control_pointer']]['label'], 'COPTER')
        self.assertEqual(actions[1129]['point'], [727, 525])

    def test_original_story_click_and_native_fungus_site(self):
        story, = (r for r in self.locations if r['label'] == 'Original story dismissal')
        body, = (r for r in self.locations if r['label'] == 'Measured story body')
        self.assertEqual((story['space'], story['point'], body['bounds']),
                         (VIEWPORT_SPACE, [314, 326], [25, 194, 630, 569]))
        self.assertEqual(story['viewport_sha256'], body['viewport_sha256'])
        self.assertNotIn('original_action_index', story)
        self.assertEqual(len(story['transport_receipt_sha256']), 64)
        terrain, = (r for r in self.locations if r['label'] == 'Observed farm-to-fungus tile')
        self.assertEqual((terrain['space'], terrain['point'], terrain['removed_item_mask'], terrain['added_item_mask']),
                         (MAP_TILE, [5, 33], 32768, 32))
        observed = {r['original_action_index']: r for r in self.locations if r['kind'] == 'point'
                    and r.get('original_action_index') in (1172, 1174)}
        self.assertEqual([observed[i]['point'] for i in (1172, 1174)], [[511, 492], [511, 432]])
        self.assertTrue(all(r['viewport_sha256'] == r['related_control']['viewport_sha256']
                            for r in observed.values()))
