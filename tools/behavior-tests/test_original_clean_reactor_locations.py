"""Check the real Clean Reactor preview and its separate original controls."""

from hashlib import sha256
import json
from pathlib import Path
import unittest

from state_trace.original_clean_reactor_locations import SOURCE, clean_reactor_workshop_locations


ROOT = Path(__file__).parent


class OriginalCleanReactorLocationTests(unittest.TestCase):
    def test_exact_published_original_locations_and_focus(self):
        raw = (ROOT / SOURCE).read_bytes()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (28_147, '76562d9a913ca2d8e24837ebb58e1cbddce1b9dd320e798e923d18c45a069084'))
        record = json.loads(raw)
        rows = list(clean_reactor_workshop_locations(ROOT, ('point', 'rectangle')))
        controls = {r['pointer']: r for r in rows if r['kind'] == 'rectangle'}
        clicks = {r['original_action_index']: r for r in rows if r['kind'] == 'point'}
        self.assertEqual((len(controls), list(clicks)), (86, [781, 782, 783, 784]))
        self.assertEqual([i for i, click in clicks.items() if click['viewport_sha256'] != click['control_viewport_sha256']], [781])
        for click, stage in zip(clicks.values(), record['same_year_clean_reactor']['original_views'], strict=True):
            target = controls[click['control_pointer']]
            self.assertEqual(click['control_viewport_sha256'], target['viewport_sha256'])
            self.assertEqual(click['viewport_sha256'], click['control_measurement_frame_sha256'])
            self.assertEqual(click['control_region_rgb_sha256'], stage['control_crop_rgb_sha256'])
            x, y = click['point']
            x0, y0, x1, y1 = target['bounds']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)
        clean = [r for r in controls.values() if r['label'] == 'CLEAN REACTOR: REQUIRES NO SUPPORT COST: 2'
                 and r.get('role') == 'option']
        self.assertEqual([r['element_state']['selected'] for r in clean], [False, True])
        self.assertEqual(controls[clicks[782]['control_pointer']]['bounds'], [201, 460, 801, 476])
        self.assertEqual(clicks[784]['point'], [727, 525])

    def test_original_draft_matches_the_continuation_receipt(self):
        document = json.loads((ROOT / SOURCE).read_bytes())
        continuation = json.loads((ROOT / SOURCE.with_name('citizen-gaian-my3411.json')).read_bytes())
        episode, = [e for e in continuation['audit']['episodes'] if e['source']['sha256'] == document['receipt_sha256']]
        observed = episode['measurement']
        self.assertEqual(document['original_actions'], observed['original_actions'])
        self.assertEqual(document['draft_before'], observed['initial_workshop'])
        self.assertEqual(document['draft_after'], observed['preview_workshop'])
        self.assertEqual({k for k in document['draft_before'] if document['draft_before'][k] != document['draft_after'][k]},
                         {'ability_flags'})
        self.assertEqual((document['draft_before']['ability_flags'], document['draft_after']['ability_flags']), (0, 65536))
        quotes = [tuple(q['original_quotes'][k]['value'] for k in ('base_cost', 'prototype_cost'))
                  for q in document['paint_quotes']]
        self.assertEqual(quotes, [(48, 48), (72, 72)])
        self.assertEqual(document['same_year_clean_reactor']['terminal_original_world_sha256'],
                         observed['terminal_original_world_sha256'])
