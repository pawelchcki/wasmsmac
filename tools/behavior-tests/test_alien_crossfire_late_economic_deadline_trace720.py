"""Check the exact original TRACE720 replay scope through native turn 727."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations


ROOT = Path(__file__).parent / 'state_trace'
CASE = ROOT / 'cases/alien-crossfire-late-economic-terminal-pilot.json'
ARCHIVE = ROOT / 'observations/smacx-gog-2.0-economic-deadline-trace720.json'


class OriginalEconomicDeadlineTrace720Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(ARCHIVE)
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()

    def test_exact_archive_and_load_receipt(self):
        self.assertEqual(sha256(ARCHIVE.read_bytes()).hexdigest(),
                         '39fe92a3adccdc1224a36f41df14b6c5ddb4148d007e47c79789e57fd02ea64b')
        self.assertEqual(self.record['reference']['adapter_sha256'],
                         'fb915735aad0c828d2f7aeabd468fbc1f38ada0d1ea23b85f8a97d0f8974c306')
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.output['size'], [1024, 768])
        self.assertEqual(self.output['space'], 'viewport-pixels-top-left')
        self.assertTrue(self.output['input_bytes_preserved'])
        self.assertTrue(self.output['opening_guard_verified'])
        self.assertEqual(self.output['load'], {
            'selected_save': 'TRACE720.SAV', 'filename_bounds': [393, 243, 479, 252],
            'selector_input': {'control': 'ok', 'click_viewport_point': [442, 521],
                               'control_bounds': [373, 511, 511, 531]},
            'summary': {'label': 'MISSION YEAR 2821', 'bounds': [517, 322, 640, 334],
                        'input': {'control': 'ok', 'click_viewport_point': [357, 478],
                                  'control_bounds': [206, 468, 508, 488]}},
        })

    def test_original_award_and_directed_research_choice(self):
        award, choice = self.output['research_events']
        self.assertEqual(award['stage'], 'applied-relativity-award')
        self.assertEqual(award['paint']['title'],
                         {'painted_label': 'APPLIED RELATIVITY', 'bounds': [379, 136, 645, 174]})
        self.assertEqual(award['input'], {'control': 'award-ok', 'click_viewport_point': [512, 658],
                                         'control_bounds': [252, 649, 772, 669]})
        self.assertEqual(choice['stage'], 'advanced-ecological-engineering-chooser')
        self.assertEqual(choice['paint']['caption']['painted_label'], 'SELECT RESEARCH GOAL')
        self.assertEqual(choice['input'], {'control': 'adv-ecological-engineering-card',
                                          'click_viewport_point': [696, 275],
                                          'control_bounds': [606, 206, 785, 587]})
        card, = [card for card in choice['paint']['cards']
                 if card['card_bounds'] == choice['input']['control_bounds']]
        self.assertEqual(card['title']['lines'], [
            {'painted_label': 'ADV. ECOLOGICAL', 'bounds': [627, 216, 752, 235]},
            {'painted_label': 'ENGINEERING', 'bounds': [646, 240, 740, 258]},
        ])
        for event in (award, choice):
            self.assertEqual(event['modal_context'],
                             {'turn': 726, 'modal_flag': 1, 'alive_mask': 7, 'human_mask': 2})
            self.assertTrue(event['guard']['gaian_has_tech_9'])
            self.assertEqual(event['guard']['gaian_research_target'], -1)
        result = self.output['trace'][-2]['research_result']
        self.assertEqual(result, {'gaian_has_tech_9': True, 'gaian_research_target': 62, 'gaian_labs': 0,
                                  'headquarters': choice['guard']['headquarters']})

    def test_normalized_ready_route_ends_at_727_with_pending_market(self):
        trace = self.output['trace']
        self.assertEqual([sample['native_turn'] for sample in trace], list(range(721, 728)))
        for sample in trace:
            turn = sample['native_turn']
            self.assertEqual(sample['modal_context'],
                             {'turn': turn, 'modal_flag': 0, 'alive_mask': 7, 'human_mask': 2})
            slots = sample['faction_slots']
            self.assertEqual([slot['id'] for slot in slots], list(range(1, 8)))
            self.assertEqual([slot['id'] for slot in slots if slot['alive']], [1, 2])
            self.assertEqual([slot['id'] for slot in slots if slot['is_human']], [1])
            active = {slot: row for slot, row in sample['markets'].items()
                      if row['deadline_turn'] > 0 and row['stake'] > 0}
            self.assertEqual(active, {'player:2': {'deadline_turn': 726, 'stake': 1000}})
            self.assertNotIn('actors', sample)
            self.assertNotIn('base_projects', sample)
            if turn < 727:
                self.assertEqual(sample['input'], {'control': 'turn-complete',
                                                   'click_viewport_point': [890, 584],
                                                   'control_glyph_bounds': [839, 579, 957, 589],
                                                   'from_native_turn': turn})
        self.assertNotIn('input', trace[-1])
        self.assertIsNone(self.output['boundary'])
        self.assertEqual(self.output['stop'], 'native-turn-limit-reached')

    def test_locations_retain_both_load_controls_and_original_deadline_path(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            directory = root / 'state_trace' / 'observations'
            directory.mkdir(parents=True)
            (directory / ARCHIVE.name).symlink_to(ARCHIVE.resolve())
            rows = list(locations(root, ('rectangle', 'point')))
        clicks = [(r['checkpoint'], r['label'], r['point'], r['viewport_size']) for r in rows
                  if r['kind'] == 'point' and r['space'] == VIEWPORT_SPACE]
        self.assertEqual(len(clicks), 10)
        self.assertEqual(clicks[:2], [
            ('load-selector', 'OK', [442, 521], [1024, 768]),
            ('load-summary', 'OK', [357, 478], [1024, 768]),
        ])
        self.assertIn(('MY2826', 'Turn Complete', [890, 584], [1024, 768]), clicks)
        self.assertIn(('advanced-ecological-engineering-chooser', 'Advanced Ecological Engineering',
                       [696, 275], [1024, 768]), clicks)
        self.assertFalse(any(stage == 'MY2827' for stage, *_ in clicks))
