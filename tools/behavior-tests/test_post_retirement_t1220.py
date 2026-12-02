"""Asset-free tests for the pinned T1220 continuation and its Save fork."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest

from state_trace import post_retirement_t1220_extract as trace
from state_trace.original_route_locations import (RECOVERED_SAVE_GEOMETRY, RECOVERED_SAVE_SOURCE,
                                                  recovered_save_campaign_locations)

NORMALIZED_SHA = 'c6cef2c0fe57e23bbbe45cbf20e40d03eaa964a3f60de20e48be76e743b96c63'


def assert_civil_disorder_regions(test, indexed, document, geometry, source):
    measurements = document['audit']['ui_measurements']
    expected = {}
    for phase in geometry['original_notice_phases']:
        notice_id, phase_id = phase['notice_index'], phase['phase_index']
        notice = measurements[notice_id]
        observed = notice['phases'][phase_id]
        click = observed['input']
        for i, element in enumerate(observed['paint']):
            pointer = f'/audit/ui_measurements/{notice_id}/phases/{phase_id}/paint/{i}/bounds'
            expected[pointer] = (element['bounds'], element['label'], click['before_frame']['sha256'],
                                 notice['source']['sha256'], click['index'], f"{phase['stage']}:{phase['phase']}")
    rows = [row for row in indexed if row.get('role') == 'dialog-region']
    test.assertEqual(len(rows), len(expected))
    test.assertEqual({row['source'] for row in rows}, {source.as_posix()})
    test.assertEqual({row['pointer']: (row['bounds'], row['label'], row['viewport_sha256'],
                                      row['source_receipt_sha256'], row['original_action_index'], row['checkpoint'])
                      for row in rows}, expected)


class T1220Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1220_TYPED_FACTS', 'T1220_RECOVERY_FACTS', 'T1220_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, recovery copy and prior archive paths for the rehearsal')
        cls.typed_path, cls.recovery_path, cls.prior_path = (Path(os.environ[k]) for k in keys)
        cls.typed = trace.pinned_json(cls.typed_path, trace.TYPED_SHA, trace.TYPED_BYTES)
        cls.prior = trace.pinned_json(cls.prior_path, trace.PRIOR_SHA)
        cls.output = trace.serialize(cls.typed_path, cls.prior_path)
        cls.archive = json.loads(cls.output)

    def test_exact_pins_mirror_and_count(self):
        self.assertEqual(self.output, trace.serialize(self.recovery_path, self.prior_path))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()), (5094353, NORMALIZED_SHA))
        with self.assertRaises(ValueError):
            trace.pinned_json(self.typed_path, trace.TYPED_SHA, trace.TYPED_BYTES - 1)
        self.assertEqual([len(self.archive[k]) for k in ('route', 'worlds', 'original_journal', 'original_inputs')],
                         [11, 11, 78, 47])

    def test_exact_continuing_epoch_seam(self):
        self.assertEqual(self.archive['route'][0], self.prior['route'][-1])
        self.assertEqual(self.archive['audit']['seam']['prior_save_action'], {'epoch': 'recovery', 'index': 37})
        journal = self.archive['original_journal']
        self.assertEqual([a['index'] for a in journal], list(range(38, 116)))
        self.assertEqual(sum(a['action'] == 'turn-complete' for a in journal), 10)
        self.assertTrue(all(a['epoch'] == 'recovery' for a in journal))
        changed = deepcopy(self.typed)
        changed['worlds'][0]['diplomacy']['peer_slot'] = 0
        with self.assertRaises(ValueError):
            trace.project(changed, self.prior)

    def test_notice_frames_and_missing_match(self):
        journal = self.archive['original_journal']
        source = self.typed['original_ui_measurements']
        measurements = trace.project_measurements(source, journal)
        self.assertEqual(len(measurements), 20)
        bound = []
        for market, riot in zip(measurements[::2], measurements[1::2], strict=True):
            bound.append(market['input']['index'])
            bound.extend(s['input']['index'] for s in riot['phases'])
            self.assertEqual(market['paint'][1]['bounds'], trace.OK)
            self.assertEqual(riot['phases'][0]['paint'][0]['bounds'], [175, 255, 843, 497])
        self.assertEqual(len(set(bound)), 30)
        mismatch = deepcopy(source)
        mismatch[0]['measured_paint']['sha256'] = '0' * 64
        self.assertIsNone(trace.project_measurements(mismatch, journal)[0]['input'])

    def test_qualified_cancel_and_actual_fallback(self):
        audit = self.archive['audit']
        probe, save = audit['qualified_path_probe'], audit['save_game']
        self.assertEqual((probe['typed_length'], probe['qualified_save_submitted']), (48, False))
        self.assertEqual(probe['copy_readback'], {'before_copy_sequence': 2, 'after_copy_sequence': 2,
                                                'copied_text_exact': False})
        self.assertTrue(probe['return_guard']['full_world_equal'])
        self.assertEqual(probe['cancel']['point'], [586, 512])
        self.assertEqual((probe['cancel']['index'], save['confirmation']['index']), (113, 115))
        self.assertEqual(save['confirmation']['point'], [437, 512])
        self.assertEqual((save['sha256'], save['number_of_preexisting_native_saves']), (trace.SAVE_SHA, 127))
        for click in (probe['cancel'], save['confirmation']):
            self.assertNotEqual(click['reference_frame'], click['actual_frame'])
            self.assertEqual(set(click['matched_rgb_regions']), {'ok', 'ok-label', 'cancel', 'cancel-label'})
        changed = deepcopy(self.typed['qualified_path_probe'])
        changed['submitted_qualified_name'] = True
        with self.assertRaises(ValueError):
            trace.project_save(changed, self.typed['scheduled_save'], self.archive['original_journal'])


class T1220PublishedTests(unittest.TestCase):
    def test_exact_published_original_notice_and_save_geometry(self):
        root = Path(__file__).parent
        raw = (root / RECOVERED_SAVE_SOURCE).read_bytes()
        self.assertEqual(len(raw), 5_094_353)
        self.assertEqual(sha256(raw).hexdigest(), NORMALIZED_SHA)
        document = json.loads(raw)
        trace.validate(document)
        measured = (root / RECOVERED_SAVE_GEOMETRY).read_bytes()
        self.assertEqual(sha256(measured).hexdigest(),
                         '62e23d5cdd514e83426a5c01676a6835d557e94f25819679089de466fd09d72c')
        rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle')))
        actual = {row['original_action_index']: row for row in rows if row['pointer'].startswith('/original_inputs/')}
        self.assertEqual(len(actual), 42)
        self.assertEqual(len([row for row in rows if row.get('actor')]), 22_935)
        self.assertEqual({row['original_epoch'] for row in rows}, {'recovery'})
        rects = {(row['source'], row['pointer']): row for row in rows if row['kind'] == 'rectangle'}
        assert_civil_disorder_regions(self, rows, document, json.loads(measured), RECOVERED_SAVE_SOURCE)
        self.assertEqual(len(rects), 323)
        matched = [row for row in actual.values() if 'related_control' in row]
        self.assertEqual(len(matched), 30)
        for original in matched:
            link = original['related_control']
            target = rects[link['source'], link['pointer']]
            self.assertEqual(original['viewport_sha256'], target['viewport_sha256'])
            x, y = original['point']
            x0, y0, x1, y1 = target['bounds']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)
        for index, point, bounds in ((113, [586, 512], [513, 502, 660, 522]),
                                     (115, [437, 512], [364, 502, 510, 522])):
            original = actual[index]
            target = rects[original['source'], original['control_pointer']]
            self.assertEqual((original['point'], target['bounds']), (point, bounds))
            self.assertEqual(target['viewport_sha256'], original['control_viewport_sha256'])
            self.assertEqual(original['viewport_sha256'], original['control_measurement_frame_sha256'])
            self.assertNotEqual(original['control_viewport_sha256'], original['control_measurement_frame_sha256'])
            self.assertRegex(original['control_region_rgb_sha256'], r'^[0-9a-f]{64}$')
            self.assertRegex(original['transport_receipt_sha256'], r'^[0-9a-f]{64}$')


if __name__ == '__main__':
    unittest.main()
