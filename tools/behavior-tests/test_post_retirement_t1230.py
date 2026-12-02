"""Asset-free checks for the exact T1230 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest

from state_trace import post_retirement_t1230_extract as trace
from state_trace.original_route_locations import RECOVERED_RESERVE_SOURCE, recovered_save_campaign_locations
from test_post_retirement_t1220 import assert_civil_disorder_regions

NORMALIZED_SHA = '0e7cd2a576fc58f872d7793184f5bcd9fe204e24ce2d5154252664a9269d69f1'


class T1230Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1230_TYPED_FACTS', 'T1230_RECOVERY_FACTS', 'T1230_PRIOR_ARCHIVE', 'T1230_HISTORICAL_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror, prior and historical archive paths')
        cls.source, cls.mirror, cls.prior_path, cls.historical_path = (Path(os.environ[k]) for k in keys)
        cls.typed = trace.pinned_json(cls.source, trace.TYPED_SHA, trace.TYPED_BYTES)
        cls.prior = trace.pinned_json(cls.prior_path, trace.PRIOR_SHA)
        cls.historical = trace.pinned_json(cls.historical_path, trace.HISTORICAL_SHA)
        cls.output = trace.serialize(cls.source, cls.prior_path, cls.historical_path)
        cls.doc = json.loads(cls.output)

    def test_exact_pins_output_and_counts(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior_path, self.historical_path))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()), (5131145, NORMALIZED_SHA))
        self.assertEqual([len(self.doc[k]) for k in ('route', 'worlds', 'original_journal', 'original_inputs')],
                         [11, 11, 81, 46])
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in self.doc['original_journal']), 10)
        with self.assertRaises(ValueError):
            trace.pinned_json(self.source, trace.TYPED_SHA, trace.TYPED_BYTES - 1)

    def test_exact_save_seam_and_fallback_save(self):
        first = self.doc['route'][0].copy()
        del first['market_witness']
        self.assertEqual(first, self.prior['route'][-1])
        self.assertEqual(self.doc['audit']['seam']['prior_save_action'], {'epoch': 'recovery', 'index': 115})
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(116, 197)))
        self.assertNotIn('point', journal[-3])
        save = self.doc['audit']['save_game']
        self.assertEqual(save['actual_before_frame'], journal[-1]['actual_frame'])
        self.assertNotEqual(save['actual_before_frame'], save['observed_named_frame'])
        self.assertEqual((save['original_actual_point'], save['actual_original_confirm_action_index'],
                          save['number_of_preexisting_native_saves']), ([437, 512], 196, 128))
        with self.assertRaises(ValueError):
            trace.project_save(self.typed['save'] | {'actual_original_confirm_action_index': 194}, journal)

    def test_notice_links_do_not_override_original_clocks(self):
        journal = self.doc['original_journal']
        notices = self.doc['audit']['ui_measurements']
        self.assertEqual(len(notices), 20)
        markets = notices[::2]
        self.assertTrue(all(m['input'] for m in markets))
        marks = {a['index']: a['native_year'] for a in journal if a['action'] == 'click'}
        self.assertEqual([(m['year'], marks[m['input']['index']]) for m in markets if m['year'] in (3328, 3329)],
                         [(3328, 3327), (3329, 3328)])
        self.assertTrue(all(p['input'] for r in notices[1::2] for p in r['phases']))
        mismatch = deepcopy(self.typed['market_notice_measurements'])
        mismatch[0]['measurement']['measured_paint']['sha256'] = '0' * 64
        self.assertIsNone(trace.project_measurements(mismatch, self.typed['riot_notice_measurements'], journal)[0]['input'])

    def test_reserve_and_historical_hercules(self):
        reserve = self.doc['audit']['reserve_comparison']
        self.assertEqual(reserve['hive_reserve'], [490220, 122825])
        self.assertEqual(reserve['difference_from_arithmetic_quarter'], 270)
        bad = deepcopy(self.doc['audit']['settled_market'])
        bad[3]['measurement']['faction_energy']['player:2'] = 122555
        with self.assertRaises(ValueError):
            trace.reserve_comparison(bad)
        event = self.doc['audit']['hercules']
        self.assertEqual(event['elapsed_mission_years'], 20)
        self.assertEqual(event['forecast']['archive_sha256'], trace.HISTORICAL_SHA)
        self.assertNotIn('input', event['current'])
        self.assertEqual(event['current']['paint'][-1]['bounds'], trace.OK)


class T1230PublishedTests(unittest.TestCase):
    def test_exact_published_original_notice_and_settled_market_geometry(self):
        root = Path(__file__).parent
        raw = (root / RECOVERED_RESERVE_SOURCE).read_bytes()
        self.assertEqual(len(raw), 5_131_145)
        self.assertEqual(sha256(raw).hexdigest(), NORMALIZED_SHA)
        document = json.loads(raw)
        trace.validate(document)
        geometry = RECOVERED_RESERVE_SOURCE.with_name('citizen-gaian-my3331-geometry.json')
        measured = (root / geometry).read_bytes()
        self.assertEqual(sha256(measured).hexdigest(),
                         '6af5664839578abaabbbc5e820e21e4656c26ecfe168a1aed5e45f6e3d329cd1')
        rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=RECOVERED_RESERVE_SOURCE))
        clicks = {row['original_action_index']: row for row in rows if row['pointer'].startswith('/original_inputs/')}
        rects = {(row['source'], row['pointer']): row for row in rows if row['kind'] == 'rectangle'}
        assert_civil_disorder_regions(self, rows, document, json.loads(measured), RECOVERED_RESERVE_SOURCE)
        self.assertEqual((len(clicks), len(rects), sum(bool(row.get('actor')) for row in rows)), (45, 321, 22_957))
        self.assertEqual(sum('related_control' in row for row in clicks.values()), 30)
        for ordinal, point in ((182, [511, 432]), (196, [437, 512])):
            clicked = clicks[ordinal]
            self.assertEqual(clicked['point'], point)
            target = rects[clicked['source'], clicked['control_pointer']]
            self.assertEqual(clicked['control_viewport_sha256'], target['viewport_sha256'])
            self.assertEqual(clicked['viewport_sha256'], clicked['control_measurement_frame_sha256'])
            self.assertNotEqual(clicked['control_viewport_sha256'], clicked['control_measurement_frame_sha256'])
        self.assertIn('related_control', clicks[180])
        headquarters = [row for row in rows if row['label'] == 'The Hive Headquarters']
        self.assertEqual(len(headquarters), 11)
        self.assertTrue(all(row['point'] == [1, 3] and row['actor']['owner_slot'] == 2 for row in headquarters))


if __name__ == '__main__':
    unittest.main()
