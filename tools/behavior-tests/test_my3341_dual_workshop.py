"""Asset-free checks for the exact original MY3341 Workshop operation."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest

from state_trace import my3341_dual_workshop_extract as trace
from state_trace.original_route_locations import DUAL_WORKSHOP_SOURCE, dual_workshop_campaign_locations


class DualWorkshopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('MY3341_TYPED_FACTS', 'MY3341_RECOVERY_FACTS', 'MY3341_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior_path = (Path(os.environ[k]) for k in keys)
        cls.typed = trace.pinned_json(cls.source, trace.TYPED_SHA, trace.TYPED_BYTES)
        cls.prior = trace.pinned_json(cls.prior_path, trace.PRIOR_SHA)
        cls.output = trace.serialize(cls.source, cls.prior_path)
        cls.doc = json.loads(cls.output)

    def test_exact_pins_output_and_counts(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior_path))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (1565782, 'fc885a45bad633337602fef0996494833b1c809c6c9b73c696de3203f8fa2c7c'))
        self.assertEqual([len(self.doc[k]) for k in ('route', 'worlds', 'original_inputs', 'input_control_links')],
                         [2, 2, 24, 17])
        stages = self.doc['audit']['measured_stages']
        self.assertEqual((len(stages), sum(len(s['paint']) for s in stages)), (18, 278))
        with self.assertRaises(ValueError):
            trace.pinned_json(self.source, trace.TYPED_SHA, trace.TYPED_BYTES - 1)

    def test_original_draft_apply_and_production(self):
        obs = self.doc['audit']['observations']
        self.assertEqual(obs['draft_price_sequence'], [8, 8, 16, 16])
        self.assertEqual(obs['pre_apply_painted_ability_order'], ['HYPNOTIC TRANCE', 'HIGH MORALE'])
        self.assertEqual(obs['post_apply_painted_ability_order'], ['HIGH MORALE', 'HYPNOTIC TRANCE'])
        self.assertEqual((obs['queue_before']['project'], obs['queue_after']['project'], obs['queue_after']['minerals']),
                         (72, 74, 5))
        self.assertEqual(obs['queue_after']['waiting'], [])
        self.assertFalse(obs['actor_birth_within_same_year_scope'])
        bad = deepcopy(obs)
        bad['draft_price_sequence'][2] = 8
        with self.assertRaises(ValueError):
            trace.check_workshop(bad, self.doc['audit']['measured_stages'])

    def test_native_terminal_delta_and_opening_anchor(self):
        left, right = self.doc['route']
        self.assertEqual(left, self.prior['route'][-1])
        a, b = [self.doc['worlds'][s['world']] for s in (left, right)]
        self.assertEqual(a['native']['units'], b['native']['units'])
        self.assertEqual(a['entity_locations'], b['entity_locations'])
        self.assertEqual([r for r in b['prototype_registry'] if r['slot'] == 74], [trace.DESIGN])
        self.assertNotEqual(right['frame_receipt'], self.doc['original_inputs'][-1]['after_frame'])
        bad = deepcopy(b)
        bad['native']['bases'][0]['raw_minerals'] += 1
        with self.assertRaises(ValueError):
            trace.check_changes(a, bad, trace.SAME_FIELDS, self.doc['audit']['observations'])

    def test_only_same_frame_pointer_geometry(self):
        actions = {a['index']: a for a in self.doc['original_inputs']}
        stages = {s['id']: s for s in self.doc['audit']['measured_stages']}
        self.assertEqual([a['key'] for a in actions.values() if a['action'] == 'key'], ['u', 'ctrl+b'])
        self.assertEqual(sum('transport' in a for a in actions.values()), 22)
        links = {link['index']: link for link in self.doc['input_control_links']}
        self.assertEqual((links[293]['element'], links[294]['element'], links[299]['element'], links[300]['element']),
                         ('input-apply', 'input-done', 'card', 'ok'))
        self.assertNotIn(301, links)
        for idx, link in links.items():
            self.assertEqual(stages[link['stage']]['source']['frame_sha256'], actions[idx]['before_frame']['sha256'])
        bad = deepcopy(actions[299])
        bad['before_frame']['sha256'] = '0' * 64
        self.assertIsNone(trace.same_frame_link(stages[links[299]['stage']], bad, 'card'))


class MY3341PublishedTests(unittest.TestCase):
    def test_exact_published_original_workshop_city_and_pointer_locations(self):
        root = Path(__file__).parent
        raw = (root / DUAL_WORKSHOP_SOURCE).read_bytes()
        self.assertEqual(len(raw), 1_565_782)
        self.assertEqual(sha256(raw).hexdigest(),
                         'fc885a45bad633337602fef0996494833b1c809c6c9b73c696de3203f8fa2c7c')
        trace.validate(json.loads(raw))
        sidecar = DUAL_WORKSHOP_SOURCE.with_name(f'{DUAL_WORKSHOP_SOURCE.stem}-geometry.json')
        self.assertEqual(sha256((root / sidecar).read_bytes()).hexdigest(),
                         'f6da866be00ca85c5a394001bf425f8834618a2caf89404b9647ee3ca56ae8fd')
        rows = list(dual_workshop_campaign_locations(root, ('point', 'rectangle')))
        clicks = {row['original_action_index']: row for row in rows if row['pointer'].startswith('/original_inputs/')}
        rects = {(row['source'], row['pointer']): row for row in rows if row['kind'] == 'rectangle'}
        self.assertEqual((len(clicks), len(rects), sum(bool(row.get('actor')) for row in rows)), (22, 291, 4_172))
        self.assertEqual([num for num, row in clicks.items() if 'control_region_rgb_sha256' in row],
                         [279, 296, 297, 298, 301])
        for original in clicks.values():
            link = original['related_control']
            target = rects[link['source'], link['pointer']]
            self.assertEqual(target['viewport_sha256'], link['viewport_sha256'])
            self.assertEqual(original['viewport_sha256'],
                             original.get('control_measurement_frame_sha256', target['viewport_sha256']))
            x, y = original['point']
            x0, y0, x1, y1 = target['bounds']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)
            self.assertRegex(original['transport_receipt_sha256'], r'^[0-9a-f]{64}$')
        queues = [row for row in rows if row['label'] == 'Resplendent Oak current project']
        self.assertEqual([(row['point'], row['production_project'], row['production_minerals']) for row in queues],
                         [([4, 38], 72, 5), ([4, 38], 74, 5)])


if __name__ == '__main__':
    unittest.main()
