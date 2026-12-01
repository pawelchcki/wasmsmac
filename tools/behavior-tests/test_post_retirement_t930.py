"""Asset-free checks for the original T920–T930 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from state_trace import post_retirement_t930_extract as trace
from state_trace.original_route_locations import FOLLOW_ON_DIRECTORY, post_retirement_campaign_locations


ROOT = Path(__file__).parent
ARCHIVE = ROOT / FOLLOW_ON_DIRECTORY / 'citizen-gaian-my3031.json'
ARCHIVE_SHA256 = '8bb0f14ea03b79c5636eef76d6680cefe2dc90652814b41f885147cbae4fea41'


class OriginalT930Tests(unittest.TestCase):
    def test_quit_wait_preserves_one_queued_turn_and_separate_escape(self):
        phases = {identity: {'native': {'turn': turn, 'modal': modal}} for identity, turn, modal in (
            (trace.COMMLINK, 922, 0), (trace.QUIT, 922, 1), (trace.CANCELED, 922, 1),
            (trace.LAB2, 922, 1), ('MY3023', 923, 0), (trace.COMM_CLOSED, 923, 0))}
        trace.validate_transitions(phases, trace.INPUTS, [], list(trace.TRANSITIONS))
        with self.assertRaises(ValueError):
            trace.validate_transitions(phases, trace.INPUTS, [{'index': 2855}], list(trace.TRANSITIONS))
        duplicate = trace.INPUTS + [{'index': 2856, 'native_year': 3022, 'action': 'turn-complete'}]
        with self.assertRaises(ValueError):
            trace.validate_transitions(phases, duplicate, [], list(trace.TRANSITIONS))
        wrong = deepcopy(phases)
        wrong[trace.CANCELED]['native']['turn'] = 923
        with self.assertRaises(ValueError):
            trace.validate_transitions(wrong, trace.INPUTS, [], list(trace.TRANSITIONS))

    def test_native_target_selection_requires_visible_unique_controls(self):
        controls = [
            {'id': f'node-{i}', 'kind': 'flat-button', 'viewport_bounds': bounds, 'local_bounds': bounds,
             'selection_word': selection, 'subtree_visible': True}
            for i, (bounds, selection) in enumerate((
                ([13, 599, 236, 619], 1), ([788, 599, 1011, 619], 1), ([265, 477, 759, 497], 0)))]
        stage = {'native_widgets': {'map': controls[:1], 'lower-hud': controls[1:]}}
        trace.verify_registered_controls(stage)
        wrong = deepcopy(stage)
        wrong['native_widgets']['lower-hud'][0]['selection_word'] = 0
        with self.assertRaises(ValueError):
            trace.verify_registered_controls(wrong)
        wrong = deepcopy(stage)
        wrong['native_widgets']['map'][0]['viewport_bounds'] = [13, 599, 237, 619]
        with self.assertRaises(ValueError):
            trace.verify_registered_controls(wrong)

    def test_audit_counter_whitelist_applies_at_both_locations(self):
        counter = {'column': trace.SKY_COLUMN, 'ocr': '11', 'bounds': [361, 175, 380, 184],
                   'ink_rgb': [[116, 156, 56]], 'glyph_pixels': ['##'], 'numeral_matrix': ['##']}
        rows = [{'owner': 2, 'label': 'Hive', 'counters': [counter]}]
        orbit = {key: None for key in ('scope', 'viewport_space', 'native_turn', 'historical_start_save_sha256',
                                       'before_after_counters_receipts', 'original_actions', 'projection', 'checkpoints')}
        orbit['painted_satellite_rows'] = rows
        launches = {key: None for key in ('scope', 'recorded_completion_notices', 'original_save',
                                          'hive_lab_displayed_delta', 'painted_notice_count', 'comparison')}
        launches['report_endpoints'] = [{'report': {}, 'original_frame_sha256': 'x', 'hive_lab': counter,
                                         'other_rows': rows}]
        clean = trace.clean_audits(orbit, {}, launches, {})
        trace.reject_glyph_matrices(clean)
        expected = {key: counter[key] for key in ('column', 'ocr', 'bounds', 'ink_rgb')}
        self.assertEqual(clean['orbital']['painted_satellite_rows'][0]['counters'], [expected])
        self.assertEqual(clean['launches']['report_endpoints'][0]['hive_lab'], expected)

    def test_rejects_shared_and_symlink_roots_before_reading(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            root = Path(tmp)
            shared = root / 'shared'
            shared.mkdir()
            shared.chmod(0o755)
            alias = root / 'alias'
            alias.symlink_to(shared, target_is_directory=True)
            for path in (shared, alias):
                with self.subTest(path=path.name), self.assertRaisesRegex(ValueError, 'owner-only'):
                    trace.project(path)

    def test_owner_normalized_archive(self):
        encoded = ARCHIVE.read_bytes()
        self.assertEqual(sha256(encoded).hexdigest(), ARCHIVE_SHA256)
        document = json.loads(encoded)
        self.assertEqual(encoded, (json.dumps(document, indent=2) + '\n').encode())
        trace.validate(document)

    def test_locations_preserve_native_widget_spaces_and_distinct_paint_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            source = directory / FOLLOW_ON_DIRECTORY / ARCHIVE.name
            source.parent.mkdir(parents=True)
            source.symlink_to(ARCHIVE.resolve())
            locations = list(post_retirement_campaign_locations(directory, ('rectangle', 'point')))

        widgets = [row for row in locations if row.get('geometry_source') == 'original-native-widget']
        self.assertEqual(len(widgets), 2728)
        self.assertEqual(sum(row['space'] == 'original-element-local' for row in widgets), 1364)
        (selected,) = [row for row in widgets if row['checkpoint'] == trace.LAB_FOCUS
                       and row['pointer'].endswith('/viewport_bounds') and row['bounds'] == [788, 599, 1011, 619]
                       and row['element_state']['subtree_visible']]
        self.assertTrue(selected['element_state']['selected'])
        self.assertEqual(len(selected['source_receipt_sha256']), 64)
        (advance,) = [row for row in locations if row['checkpoint'] == 'MY3027' and row['label'] == trace.OAK_TEXT]
        self.assertEqual(advance['bounds'], [273, 623, 598, 635])
        self.assertIn('/paint_witnesses/', advance['pointer'])
        self.assertEqual(advance['viewport_sha256'], 'c9fd3238fe167d65fb5fd220755a8f206a82b7623e1974a6e09b477e364c2f4c')
        (theatre,) = [row for row in locations if row['checkpoint'] == trace.FINAL
                      and row['label'] == 'Hologram Theatre']
        self.assertEqual((theatre['point'], theatre['facility_id'], theatre['actor']['native_slot']), ([4, 38], 11, 40))
        builders = [row for row in locations if '/original_builders/' in row['pointer']]
        self.assertEqual([(row['point'], row['actor']['native_slot']) for row in builders],
                         [([14, 60], 3), ([17, 13], 26)] * 3)
        clicks = [row for row in locations if row['kind'] == 'point' and row['pointer'].startswith('/original_inputs/')]
        self.assertEqual(len(clicks), 37)
        self.assertEqual(sum('control_pointer' in row for row in clicks), 25)
        (queued,) = [row for row in clicks if row.get('transition_role') == 'turn-complete-queued-while-paused']
        self.assertEqual((queued['checkpoint'], queued['after_checkpoint'], queued['point']),
                         (trace.QUIT, trace.LAB2, [890, 584]))
        self.assertNotIn('control_pointer', queued)


if __name__ == '__main__':
    unittest.main()
