"""Check real original Workshop coordinates and the matched Armor option."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import unittest

from state_trace.original_resonance_locations import SOURCE, VIEWPORT_SPACE, resonance_workshop_locations


ROOT = Path(__file__).parent


class OriginalResonanceLocationTests(unittest.TestCase):
    def test_exact_published_case_and_original_physical_inputs(self):
        raw = (ROOT / SOURCE).read_bytes()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (100_627, 'bb5564fe9630f36158b2954449b12ff54071429d40f29b5996aba7883746a28c'))
        document = json.loads(raw)
        rows = list(resonance_workshop_locations(ROOT, ('point', 'rectangle')))
        self.assertEqual(Counter((r['kind'], r['space']) for r in rows),
                         {('rectangle', VIEWPORT_SPACE): 273, ('rectangle', 'original-element-local'): 70,
                          ('point', VIEWPORT_SPACE): 8, ('point', 'original-map-tile'): 1})
        clicks = {r['original_action_index']: r for r in rows if r.get('control_pointer')}
        regions = {r['pointer']: r for r in rows if r['kind'] == 'rectangle'}
        self.assertEqual(list(clicks), [459, 461, 462, 463, 464, 465, 466, 467])
        same = [i for i, click in clicks.items() if click['viewport_sha256'] == click['control_viewport_sha256']]
        self.assertEqual(same, [462, 464, 466])
        actions = {a['index']: a for a in document['original_actions']}
        for i, click in clicks.items():
            target = regions[click['control_pointer']]
            self.assertEqual(target['viewport_sha256'], click['control_viewport_sha256'])
            self.assertEqual(click['viewport_sha256'], click['control_measurement_frame_sha256'])
            self.assertEqual(click['control_region_rgb_sha256'], actions[i]['control_crop_rgb_sha256'])
            x, y = click['point']
            x0, y0, x1, y1 = target['bounds']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)
        armor = regions[clicks[466]['control_pointer']]
        self.assertEqual((armor['native_armor'], armor['original_shielding'], armor['bounds'], clicks[466]['point']),
                         (11, 3, [351, 360, 456, 451], [403, 405]))
        self.assertEqual(regions[clicks[467]['control_pointer']]['bounds'], [675, 515, 780, 535])

    def test_same_draft_earlier_picker_and_returned_oak(self):
        document = json.loads((ROOT / SOURCE).read_bytes())
        actions = {a['index']: a for a in document['original_actions']}
        earlier = document['earlier_picker']
        self.assertEqual(earlier['draft'], {key: actions[466]['measured_draft'][key] for key in earlier['draft']})
        def layout(paint):
            return [r['bounds'] for r in paint if r['id'].startswith('cell-') and not r['id'].endswith('-label')]

        self.assertEqual(len(layout(earlier['paint'])), 14)
        self.assertEqual(layout(earlier['paint']), layout(actions[466]['paint']))
        self.assertEqual(actions[467]['measured_draft']['armor_id'], 11)
        self.assertEqual(actions[467]['original_render']['cost_minerals'], 40)
        terminal = document['terminal']
        self.assertTrue(terminal['same_world_after_cancel'])
        route = ROOT / SOURCE.with_name('citizen-gaian-my3371.json')
        continuation = json.loads(route.read_bytes())
        self.assertEqual(document['source_original_receipt_sha256'],
                         continuation['audit']['same_year_armor_extension']['trace']['source']['sha256'])
        oak, = [r for r in resonance_workshop_locations(ROOT, ('point',)) if r['space'] == 'original-map-tile']
        self.assertEqual((oak['point'], oak['production_project'], oak['production_minerals']), ([4, 38], 74, 13))
