"""Asset-free checks for the exact T1260 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest

from state_trace import post_retirement_t1260_extract as trace
from state_trace.original_route_locations import (
    RECOVERED_FIELD_MODULATION_SOURCE,
    recovered_save_campaign_locations,
)
from test_post_retirement_t1220 import assert_civil_disorder_regions


class T1260Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1260_TYPED_FACTS', 'T1260_RECOVERY_FACTS', 'T1260_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior_path = (Path(os.environ[k]) for k in keys)
        cls.typed = trace.pinned_json(cls.source, trace.TYPED_SHA, trace.TYPED_BYTES)
        cls.prior = trace.pinned_json(cls.prior_path, trace.PRIOR_SHA)
        cls.output = trace.serialize(cls.source, cls.prior_path)
        cls.doc = json.loads(cls.output)

    def test_exact_pins_output_and_reread(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior_path))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5149315, '111190f1db2896d30f2da4353ec9a812b099137ce909fc7f48b5d85715e8ce38'))
        trace.validate(self.doc)
        self.assertEqual([len(self.doc[k]) for k in ('route', 'worlds', 'original_journal', 'original_inputs')],
                         [11, 11, 83, 47])

    def test_seam_journal_and_save(self):
        self.assertEqual(self.doc['route'][0], self.prior['route'][-1])
        self.assertEqual(self.doc['audit']['seam']['prior_save_action'], {'epoch': 'recovery', 'index': 374})
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(375, 458)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        save = self.doc['audit']['save_game']
        self.assertEqual((save['original_actual_point'], save['actual_original_confirm_action_index'],
                          save['number_of_preexisting_native_saves']), ([437, 512], 457, 131))
        self.assertEqual(save['actual_before_frame'], journal[-1]['actual_frame'])
        self.assertNotEqual(save['actual_before_frame'], save['observed_named_frame'])

    def test_oak_and_pending_reserve_sources(self):
        audit = self.doc['audit']
        oak, reserve = audit['episodes'][:2]
        phases = oak['measurement']['later_native_trace']['stages']
        self.assertEqual([p['observed_queue']['minerals'] for p in phases], [15, 15, 15, 15, 1])
        self.assertTrue(all(p['observed_gaian_slot74_actors'] == 0 for p in phases))
        bracket = reserve['measurement']['observed_brackets'][1]
        self.assertEqual((bracket['reserves'], bracket['native_turns']), ([77143, 81378, 20344], [1257, 1257, 1258]))
        bad = deepcopy(self.doc)
        bad['audit']['episodes'][0]['measurement']['later_native_trace']['stages'][2]['observed_gaian_slot74_actors'] = 1
        with self.assertRaises(ValueError):
            trace.validate(bad)

    def test_award_choice_and_unlinked_market_frame(self):
        audit = self.doc['audit']
        panel, award, choice = audit['episodes'][2:]
        self.assertEqual((panel['input']['index'], choice['input']['index']), (451, 453))
        self.assertEqual((award['measurement']['gaian_labs_before'], award['measurement']['original_labs_at_award']),
                         (297, 308))
        self.assertEqual((choice['measurement']['original_native_target_after'],
                          choice['measurement']['actual_labs_after_choice']), (50, 0))
        self.assertNotIn('paint', choice)
        mismatch = deepcopy(self.typed['market_notice_measurements'])
        pin = '0' * 64
        mismatch[0]['measurement']['measured_paint']['sha256'] = pin
        event = trace.project_measurements(mismatch, self.typed['riot_notice_measurements'], self.doc['original_journal'])[0]
        self.assertIsNone(event['input'])
        self.assertEqual(event['measurement']['measured_paint']['sha256'], pin)


class T1260PublishedTests(unittest.TestCase):
    def test_exact_published_original_locations(self):
        root = Path(__file__).parent
        source = RECOVERED_FIELD_MODULATION_SOURCE
        raw = (root / source).read_bytes()
        self.assertEqual((len(raw), sha256(raw).hexdigest()),
                         (5_149_315, '111190f1db2896d30f2da4353ec9a812b099137ce909fc7f48b5d85715e8ce38'))
        document = json.loads(raw)
        trace.validate(document)
        sidecar = source.with_name('citizen-gaian-my3361-geometry.json')
        geometry = (root / sidecar).read_bytes()
        self.assertEqual(sha256(geometry).hexdigest(),
                         'b04be7697ef04f3925a841dec6bcc5b57510b729c66fef444331e8f24156839a')
        rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))
        clicks = {row['original_action_index']: row for row in rows if row['pointer'].startswith('/original_inputs/')}
        regions = {(row['source'], row['pointer']): row for row in rows if row['kind'] == 'rectangle'}
        assert_civil_disorder_regions(self, rows, document, json.loads(geometry), source)
        self.assertEqual((len(clicks), len(regions), sum(bool(row.get('actor')) for row in rows)), (46, 332, 22_962))
        self.assertEqual(sum(name == sidecar.as_posix() for name, _ in regions), 267)
        self.assertEqual(sum('related_control' in row for row in clicks.values()), 31)
        for action, expected in ((451, [252, 649, 772, 669]), (453, [352, 158, 668, 636])):
            click = clicks[action]
            link = click['related_control']
            target = regions[link['source'], link['pointer']]
            self.assertEqual(click['viewport_sha256'], target['viewport_sha256'])
            self.assertEqual(target['bounds'], expected)
            x, y = click['point']
            x0, y0, x1, y1 = expected
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)
        options = [row for row in regions.values() if row.get('role') == 'option'
                   and row['pointer'].startswith('/original_research_chooser/')]
        self.assertEqual([(row['label'], row['technology']) for row in options],
                         [('CENTAURI EMPATHY', 58), ('BIO-ENGINEERING', 50), ('MIND/MACHINE INTERFACE', 41)])
        self.assertEqual(clicks[453]['point'], [510, 200])
        self.assertEqual(clicks[457]['point'], [437, 512])
        self.assertEqual(clicks[457]['transport_receipt_sha256'], document['audit']['save_game']['original_transport']['sha256'])

    def test_oak_rollover_source_points_and_native_clocks(self):
        root = Path(__file__).parent
        rows = recovered_save_campaign_locations(root, ('point',), source=RECOVERED_FIELD_MODULATION_SOURCE)
        oak = [row for row in rows if row['label'] == 'Oak Workshop design production']
        self.assertEqual([(r['native_turn'], r['modal'], r['production_minerals']) for r in oak],
                         [(1254, 0, 15), (1254, 1, 15), (1255, 1, 15), (1255, 1, 15), (1255, 0, 1)])
        self.assertTrue(all(r['point'] == [4, 38] and r['production_project'] == 74 for r in oak))
        source_doc = json.loads((root / RECOVERED_FIELD_MODULATION_SOURCE).read_bytes())
        stages = source_doc['audit']['episodes'][0]['measurement']['later_native_trace']['stages']
        self.assertEqual([r['source_receipt_sha256'] for r in oak], [stage['original_world']['sha256'] for stage in stages])
        self.assertEqual([r['viewport_sha256'] for r in oak], [stage['original_frame']['sha256'] for stage in stages])


if __name__ == '__main__':
    unittest.main()
