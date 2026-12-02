"""Asset-free exact-input and process-boundary tests for T1210."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest

from state_trace import post_retirement_t1210_extract as trace
from state_trace.original_route_locations import (RECOVERED_CAMPAIGN_GEOMETRY, RECOVERED_CAMPAIGN_SOURCE,
                                                  recovered_campaign_locations)

NORMALIZED_SHA = '6452936e3589bd24029b043cf4ab8193f077edc26ef9fa04e9cb9904f8594ef0'


class T1210Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1210_TYPED_FACTS', 'T1210_RECOVERY_FACTS', 'T1210_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed evidence, recovery copy and prior archive paths for the rehearsal')
        cls.typed_path, cls.recovery_path, cls.prior_path = (Path(os.environ[key]) for key in keys)
        cls.typed = trace.pinned_json(cls.typed_path, trace.TYPED_SHA, trace.TYPED_BYTES)
        cls.prior = trace.pinned_json(cls.prior_path, trace.PRIOR_SHA)
        cls.result = trace.serialize(cls.typed_path, cls.prior_path)
        cls.doc = json.loads(cls.result)

    def test_pins_and_identical_independent_output(self):
        self.assertEqual(self.result, trace.serialize(self.recovery_path, self.prior_path))
        self.assertEqual(sha256(self.result).hexdigest(), NORMALIZED_SHA)
        self.assertEqual(len(self.result), 5081251)
        with self.assertRaises(ValueError):
            trace.pinned_json(self.typed_path, '0' * 64, trace.TYPED_BYTES)

    def test_epoch_seam_and_negative_contradiction(self):
        left, right = self.doc['route'][6:8]
        self.assertEqual([x['id'] for x in (left, right)], ['first:MY3307', 'recovery:MY3307'])
        self.assertEqual(left['world'], right['world'])
        self.assertNotEqual(left['source_receipt'], right['source_receipt'])
        loads = self.doc['audit']['seam']['loads']
        self.assertEqual([r['epoch'] for r in loads], ['validation-only', 'recovery'])
        self.assertEqual([r['receipt']['sha256'] for r in loads], list(trace.LOAD_SHA))
        self.assertNotEqual(loads[0]['original_load_summary'], loads[1]['original_load_summary'])
        bad = deepcopy(self.typed['recovery_epoch']['worlds'][0])
        bad['diplomacy']['session'] = 1
        with self.assertRaises(ValueError):
            trace.check_seam(self.typed['first_epoch']['worlds'][-1], bad, self.typed['authenticated_overlap'])

    def test_transport_save_and_journal(self):
        journal = self.doc['original_journal']
        self.assertEqual(len(journal), 85)
        self.assertEqual([sum(e['epoch'] == epoch and e['action'] == 'turn-complete' for e in journal)
                          for epoch in ('first', 'recovery')], [6, 4])
        save = self.doc['audit']['save_game']
        self.assertEqual((save['epoch'], save['actual_original_confirm_action_index']), ('recovery', 37))
        self.assertEqual(save['save_transport']['sha256'], trace.SAVE_TRANSPORT_SHA)
        self.assertEqual(save['actual_before_frame'], journal[-1]['before_frame'])
        self.assertNotEqual(save['original_named_frame'], save['actual_before_frame'])
        bad = deepcopy(journal)
        bad[-1]['point'] = [-437, 512]
        with self.assertRaises(ValueError):
            trace.checked_save(self.typed['scheduled_save'], self.typed['recovery_epoch']['worlds'][-1], bad)

    def test_events_and_native_locations(self):
        audit = self.doc['audit']
        quantum = audit['quantum_research']
        self.assertEqual([p['gaia']['research_target'] for p in quantum], [-1, -1, 52])
        self.assertEqual([p['input']['index'] for p in quantum[:2]], [5569, 5570])
        nessus, hercules = audit['recovery_notices']
        self.assertEqual((nessus['actual_original_native_turn'], nessus['original_tile']), (1207, [1, 53]))
        self.assertEqual(hercules['observed_native_turn'], 1210)
        self.assertNotIn('input', nessus)
        self.assertNotIn('input', hercules)
        self.assertEqual(len(self.doc['route']), 12)
        self.assertEqual(len(self.doc['worlds']), 11)
        world = self.doc['worlds'][self.doc['route'][-1]['world']]
        self.assertEqual([len(world['entity_locations'][key]) for key in ('bases', 'units')], [37, 2048])
        self.assertNotIn('tile_visibility_mask', world['entity_locations']['units'][0])
        damaged = deepcopy(self.doc)
        damaged['audit']['quantum_research'][0]['input']['epoch'] = 'recovery'
        with self.assertRaises(ValueError):
            trace.validate(damaged)


class T1210PublishedTests(unittest.TestCase):
    def test_exact_published_archive_and_locations_across_two_original_epochs(self):
        root = Path(__file__).parent
        raw = (root / RECOVERED_CAMPAIGN_SOURCE).read_bytes()
        self.assertEqual(len(raw), 5_081_251)
        self.assertEqual(sha256(raw).hexdigest(), NORMALIZED_SHA)
        trace.validate(json.loads(raw))
        measured = (root / RECOVERED_CAMPAIGN_GEOMETRY).read_bytes()
        self.assertEqual(sha256(measured).hexdigest(),
                         '12d7a324fdc888458f7d4278dd876632ba893857183a25d55b6fd1cc31dae8f4')
        rows = list(recovered_campaign_locations(root, ('point', 'rectangle')))
        mouse = {(row['original_epoch'], row['original_action_index']): row
                 for row in rows if row['pointer'].startswith('/original_inputs/')}
        self.assertEqual(len(mouse), 47)
        self.assertEqual(len([row for row in rows if row.get('actor')]), 25_021)
        self.assertEqual(len([row for row in rows if row['kind'] == 'rectangle']), 53)
        for epoch in ('first', 'recovery'):
            actors = [row for row in rows if row['checkpoint'] == f'{epoch}:MY3307' and row.get('actor')]
            self.assertEqual(len(actors), 2_085)
            self.assertEqual({row['original_epoch'] for row in actors}, {epoch})
        controls = {(row['source'], row['pointer']): row for row in rows if row['kind'] == 'rectangle'}
        for index, label in ((5569, 'OK'), (5570, 'NEURAL GRAFTING')):
            clicked = mouse['first', index]
            link = clicked['related_control']
            measured_control = controls[link['source'], link['pointer']]
            self.assertEqual((clicked['label'], measured_control['label']), (label, label))
            self.assertEqual(measured_control['viewport_sha256'], clicked['viewport_sha256'])
            x, y = clicked['point']
            x0, y0, x1, y1 = measured_control['bounds']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)
        for index in (23, 37):
            clicked = mouse['recovery', index]
            box = controls[clicked['source'], clicked['control_pointer']]
            self.assertEqual(box['viewport_sha256'], clicked['control_viewport_sha256'])
            self.assertNotEqual(clicked['control_viewport_sha256'], clicked['control_measurement_frame_sha256'])
            self.assertEqual(clicked['viewport_sha256'], clicked['control_measurement_frame_sha256'])
            self.assertRegex(clicked['control_region_rgb_sha256'], r'^[0-9a-f]{64}$')
        self.assertNotIn('control_pointer', mouse['recovery', 12])


if __name__ == '__main__':
    unittest.main()
