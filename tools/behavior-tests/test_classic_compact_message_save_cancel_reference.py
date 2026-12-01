"""Check the exact bounded v3 original Classic Save Cancel observation."""

from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from compare import read_json, validate_observations
from original_locations import VIEWPORT_SPACE, locations


UI = Path(__file__).resolve().parent / 'ui'
CASE = UI / 'cases/classic-compact-message-save-cancel-pilot.json'
RECORD = UI / 'observations/smac-gog-classic-compact-message-save-cancel.json'
VARIANTS = UI / 'observations/smac-gog-classic-compact-save-cancel-first-map-variants.json'


class ClassicCompactMessageSaveCancelReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, read_json(CASE)).values()
        cls.trace = {step['id']: step for step in cls.output['trace']}

    def test_measured_cancel_and_m_are_addressable_in_the_location_catalogue(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / 'ui' / 'observations'
            source.mkdir(parents=True)
            (source / RECORD.name).symlink_to(RECORD)
            index = {item['pointer']: item for item in locations(root, ('point', 'rectangle'))}
        prefix = '/observations/0/output/trace'
        cancel = index[f'{prefix}/4/input_viewport_point']
        messages = index[f'{prefix}/5/input_viewport_point']
        self.assertEqual([item['point'] for item in (cancel, messages)], [[474, 330], [521, 428]])
        self.assertEqual([item['checkpoint'] for item in (cancel, messages)], ['cancelled-map', 'cancel-after-M'])
        self.assertTrue(all(item['space'] == VIEWPORT_SPACE and item['viewport_size'] == [800, 600]
                            for item in (cancel, messages)))

    def test_exact_v3_bytes_and_repeat_provenance(self):
        self.assertEqual(sha256(RECORD.read_bytes()).hexdigest(),
                         '97c3a07b4a8175e32be1633e38e7540d7c1f07f15cbd93da0f3c909a1a1663b0')
        ref = self.record['reference']
        self.assertEqual(ref['kind'], 'original-executable')
        self.assertEqual(ref['contract'], 'ui.classic_compact_message_save_cancel_pilot.v3')
        self.assertEqual(ref['adapter_sha256'],
                         'e52a0ab29a4ba2e4a7863b2801594c536073499d8e19267220b05664653caa01')
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(self.output['size'], [800, 600])

    def test_original_selector_cancel_and_m_measurements(self):
        self.assertEqual(list(self.trace), ['before-buttons', 'after-I', 'intact-after-M',
                         'save-selector', 'cancelled-map', 'cancel-after-M'])
        selector = self.trace['save-selector']
        self.assertEqual(selector['input_key'], 'ctrl+s')
        cancel = selector['paint']['controls']['cancel']
        self.assertEqual(cancel['label'], 'CANCEL')
        self.assertEqual(cancel['bounds'], [401, 320, 548, 340])
        returned = self.trace['cancelled-map']
        self.assertEqual((returned['clicked_control'], returned['clicked_control_bounds'],
                          returned['input_viewport_point']), ('CANCEL', cancel['bounds'], [474, 330]))
        after = self.trace['cancel-after-M']
        self.assertEqual((after['clicked_control'], after['clicked_control_bounds'],
                          after['input_viewport_point']), ('M', [511, 418, 531, 438], [521, 428]))
        self.assertEqual(returned['paint']['m_control'], after['paint']['map']['controls']['M'])

    def test_qualified_first_map_and_exact_after_m_remain_separate_from_variants(self):
        returned = self.trace['cancelled-map']['paint']
        self.assertEqual(returned, {'save_selector_closed': True, 'build_lines': None,
                                    'm_control': {'bounds': [511, 418, 531, 438], 'frozen_glyph': 'M'}})
        after = self.trace['cancel-after-M']['paint']['map']
        self.assertEqual(after['build_lines'], self.trace['intact-after-M']['paint']['build_lines'])
        self.assertEqual(after['build_lines'], {
            'build-line1': {'label': 'GOVERNOR OF BUNKER 118 BUILDS SCOUT', 'bounds': [293, 420, 492, 429]},
            'build-line2': {'label': 'PATROL.', 'bounds': [293, 434, 326, 443]},
        })
        self.assertEqual(after['status_rows'], [])
        self.assertIsNone(after['tooltip'])
        self.assertEqual(set(self.output['caption_comparison']), {'cancel-after-M'})
        self.assertTrue(self.output['caption_comparison']['cancel-after-M']['matches_baseline_text_and_bounds'])
        self.assertIsNone(self.output['caption_comparison']['cancel-after-M']['matching_caption_band_paint'])
        variants = read_json(VARIANTS)['first_map_variants']
        self.assertEqual([len(sample['rows']) for sample in variants], [5, 4, 0])

    def test_native_guards_and_private_save_set_receipt(self):
        start = self.trace['before-buttons']
        self.assertEqual([slot['slot'] for slot in start['world']['players']], list(range(1, 8)))
        self.assertEqual((len(start['world']['bases']), len(start['world']['units'])), (6, 10))
        self.assertEqual(start['camera']['target_tile_xy'], [30, 20])
        for step in self.trace.values():
            for field in ('world', 'camera', 'tiles', 'waypoints', 'exploration_flags'):
                with self.subTest(checkpoint=step['id'], field=field):
                    self.assertEqual(step[field], start[field])
        self.assertEqual(self.output['terrain_census'], {
            'tile_count': 1152, 'fields_sha256': 'f21383a037a01ecf5683f6793d6b80b8b9d9f941a47912b97032122d95751f21',
        })
        self.assertEqual(self.output['private_save_set'], {
            'bytes_unchanged': True,
            'relative_files': ['TRACE.SAV', 'auto/Alpha Centauri Autosave 1.SAV', 'auto/Alpha Centauri Autosave 10.SAV'],
        })
        self.assertTrue(self.output['continued_save_process'])
