"""Asset-free source-boundary checks for the original T780 continuation."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from original_locations import VIEWPORT_SPACE, campaign_locations
from state_trace.post_retirement_t780_extract import (
    ABILITY, APPLIED, AWARD, CANCELLED, CHOOSER, FOCUSED, HITS, ORDER, RETURNED, PREVIEW, QUEUED, QUOTE, SELECTED,
    VERIFIED, action_links, expected_inputs, validate,
)

ARCHIVE = (Path(__file__).parent / 'state_trace' / 'post-retirement-campaign-observations'
           / 'citizen-gaian-my2881.json')


class PostRetirementT780Test(unittest.TestCase):
    def test_scoped_stage_order_preserves_workshop_and_research_edges(self):
        self.assertEqual(len(ORDER), 33)
        start = ORDER.index(ABILITY)
        self.assertEqual(ORDER[start:start + 5], (ABILITY, FOCUSED, PREVIEW, APPLIED, RETURNED))
        start = ORDER.index(QUEUED)
        self.assertEqual(ORDER[start:start + 3], (QUEUED, QUOTE, CANCELLED))
        start = ORDER.index(AWARD)
        self.assertEqual(ORDER[start:start + 4], (AWARD, CHOOSER, SELECTED, 'MY2878'))

    def test_escape_is_actual_and_proposed_payment_centres_are_not_inputs(self):
        actions = expected_inputs()
        self.assertEqual(len(actions), 20)
        self.assertIn({'index': 2300, 'action': 'key', 'native_year': 2871, 'key': 'Escape'}, actions)
        self.assertFalse(any(action.get('point') in ([510, 408], [510, 460]) for action in actions))
        self.assertFalse(any(action['index'] == 2283 for action in actions))
        self.assertNotIn(2294, HITS)
        self.assertNotIn(2295, HITS)

    def test_measured_click_link_rejects_nonmatching_control(self):
        journal = [action for action in expected_inputs() if action['index'] in (2290, 2294)]
        stamps = {ABILITY: {'paint': [{'id': 'ability-2', 'bounds': [211, 422, 811, 438]}]}}
        self.assertEqual(action_links(stamps, journal), [{'index': 2290, 'stage': ABILITY, 'element': 'ability-2'}])
        stamps[ABILITY]['paint'][0]['bounds'] = [211, 435, 811, 438]
        with self.assertRaisesRegex(ValueError, 'misses measured pre-input control'):
            action_links(stamps, journal)

    def test_owner_normalized_archive(self):
        data = ARCHIVE.read_bytes()
        self.assertEqual(sha256(data).hexdigest(), '3928b0bee44e61de6f416ef9c412ec7af852792ecab8eb808f9b30542162c782')
        doc = json.loads(data)
        validate(doc)
        self.assertEqual(data, (json.dumps(doc, indent=2) + '\n').encode())
        self.assertEqual(doc['route'][-1]['id'], VERIFIED)

    def test_locations_follow_original_pre_input_control_receipts(self):
        doc = json.loads(ARCHIVE.read_bytes())
        with TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / ARCHIVE.parent.name
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            indexed = list(campaign_locations(root, ('rectangle', 'point')))
        point_rows = {row['pointer']: row for row in indexed if row['pointer'].startswith('/original_inputs/')}
        bound = {point['control_pointer']: point for point in point_rows.values() if 'control_pointer' in point}
        self.assertEqual((len(point_rows), len(bound)), (17, 15))
        for control_pointer, point in bound.items():
            control, = [row for row in indexed if row['pointer'] == control_pointer]
            self.assertEqual((point['checkpoint'], point['viewport_sha256'], point['label']),
                             (control['checkpoint'], control['viewport_sha256'], control['label']))
            x, y = point['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
            self.assertEqual((point['space'], point['viewport_size']), (VIEWPORT_SPACE, [1024, 768]))
        for index, action in enumerate(doc['original_inputs']):
            if action['index'] in (2294, 2295):
                self.assertNotIn('control_pointer', point_rows[f'/original_inputs/{index}/point'])
            if action['action'] == 'key':
                self.assertNotIn(f'/original_inputs/{index}/point', point_rows)
        choice, = [row for row in bound.values() if row['label'] == 'ORBITAL SPACEFLIGHT']
        self.assertEqual((choice['checkpoint'], choice['point']), (CHOOSER, [390, 278]))
