"""Focused original typed archive checks with opt-in owner fixtures."""

import json
import os
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1630_extract as trace
from state_trace.original_route_locations import (
    MAP_TILE, RECOVERED_ORBITAL_REBUILD_SOURCE, RECOVERED_REPEAT_SOLAR_STORM_SOURCE,
    VIEWPORT_SPACE, recovered_save_campaign_locations,
)

PIN = (5480418, '29862179a30a95e83b2d13d27e7f47355ac80cdadf727b01b81a8b9d604222b1')
FIXTURES = ('CROSSFIRE_T1630_TYPED_DIR', 'CROSSFIRE_T1630_PRIOR')


class SourceChecks(unittest.TestCase):
    def test_calendar_and_journal(self):
        self.assertEqual(trace.YEARS, tuple(range(3721, 3732)))
        self.assertEqual(trace.CONFIG['journal'], (3744, 3974))
        self.assertEqual(trace.market_journal_year(3727), 3726)


@unittest.skipUnless(all(os.environ.get(key) for key in FIXTURES), 'Owner typed fixture paths are unset')
class TypedArchiveChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        typed, prior = (Path(os.environ[key]) for key in FIXTURES)
        with TemporaryDirectory() as work:
            results = []
            for scope in ('live', 'mirror'):
                output = trace.serialize(typed / f'{scope}-1630.json', prior)
                stored = Path(work) / f'{scope}.json'
                stored.write_bytes(output)
                reread = stored.read_bytes()
                if reread != output or (len(reread), sha256(reread).hexdigest()) != PIN:
                    raise AssertionError(f'{scope} stored archive pin differs')
                trace.validate(json.loads(reread))
                results.append(reread)
            if results[0] != results[1]:
                raise AssertionError('Normalized archive copies differ')
        cls.doc = json.loads(results[0])

    def episode(self, suffix):
        return next(e for e in self.doc['audit']['episodes'] if e['source_id'].endswith(suffix))

    def test_shared_navigation_is_linked_to_prior_receipts(self):
        audit = self.doc['audit']
        shared = audit['shared_prior_post_save_satellite']
        self.assertEqual(shared['archive_sha256'], trace.PRIOR_SHA)
        self.assertEqual([a['index'] for a in shared['action_pointers']], list(range(3744, 3748)))
        self.assertEqual(self.doc['original_journal'][4]['index'], 3748)
        bad = shared['action_pointers'][:]
        bad[0] = bad[0] | {'actual_after_frame': bad[1]['actual_after_frame']}
        with self.assertRaisesRegex(ValueError, 'shared navigation'):
            trace.validate(self.doc | {'audit': audit | {'shared_prior_post_save_satellite': shared | {
                'action_pointers': bad,
            }}})

    def test_storm_report_mask_receipts_and_native_project(self):
        storm = self.episode('major-solar-storm.measured-control')
        self.assertEqual(storm['acknowledgment']['index'], 3773)
        report = self.episode('digit-verified-report')['measurement']
        self.assertEqual(sum(len(r['cells']) for r in report['rows']), 35)
        self.assertEqual([c['painted_value'] for c in report['rows'][1]['cells']], ['60', '62', '0', '0/0', '35'])
        self.assertNotIn('"mask":', json.dumps(self.doc, separators=(',', ':')))
        typed = Path(os.environ[FIXTURES[0]]) / 'live-1630.json'
        events = json.loads(typed.read_bytes())['special_events']
        original = next(e['measurement'] for k, e in events.items() if k.endswith('digit-verified-report'))
        for r, source in zip(report['rows'], original['rows'], strict=True):
            for c, source_c in zip(r['cells'], source['cells'], strict=True):
                for n, raw in zip(c['verified_numerals'], source_c['verified_numerals'], strict=True):
                    x0, y0, x1, y1 = raw['bounds']
                    self.assertEqual(n['mask_receipt'], {'width': x1 - x0, 'height': y1 - y0,
                                                         'sha256': trace.canonical_digest(raw['mask'])})
        for suffix in ('satellite-report.native-secret-project', 'return-map.native-secret-project'):
            reading = self.episode(suffix)['measurement']
            self.assertEqual((reading['project_id'], reading['project_location_slot']), (86, 0))

    def test_measured_orbital_and_recession_scope(self):
        episodes = self.doc['audit']['episodes']
        build_actions = [e['acknowledgment']['index'] for e in episodes if '-orbital-build-' in e['source_id']]
        self.assertEqual(len(set(build_actions)), 73)
        self.assertGreater(min(build_actions), 3788)
        recession = self.episode('hercules-receded.measured-control')
        self.assertEqual(recession['acknowledgment']['index'], 3956)
        self.assertEqual(recession['historical_forecast']['original_action_index'], 3592)
        self.assertEqual(recession['measurement']['elapsed_actual_notice_years'], 20)

    def test_terminal_save(self):
        self.assertEqual(len(self.doc['route']), 11)
        self.assertEqual(len(self.doc['original_journal']), 231)
        self.assertEqual(len(self.doc['audit']['ui_measurements']), 20)
        self.assertEqual(self.doc['audit']['save_game']['actual_original_confirm_action_index'], 3974)
        self.assertEqual(self.doc['audit']['save_game']['number_of_preexisting_native_saves'], 168)


class RepeatSolarStormPublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        source = RECOVERED_REPEAT_SOLAR_STORM_SOURCE
        cls.raw = (root / source).read_bytes()
        cls.geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
        cls.rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))

    def test_exact_published_original_and_independent_geometry(self):
        self.assertEqual((len(self.raw), sha256(self.raw).hexdigest()), PIN)
        self.assertEqual((len(self.geometry), sha256(self.geometry).hexdigest()),
                         (120960, 'c4a8b0e2cb366376eeb28aa64e3ba6ddddc85eaf57a6ee85ed270bc898032b54'))
        trace.validate(json.loads(self.raw))

    def test_real_points_shared_receipts_and_current_report(self):
        clicks = {r['original_action_index']: r for r in self.rows if r['kind'] == 'point' and r['space'] == VIEWPORT_SPACE}
        self.assertEqual(len(clicks), 124)
        self.assertEqual(sum('related_native_market' in r for r in clicks.values()), 10)
        self.assertEqual([r['original_action_index'] for r in clicks.values() if 'shared_original_input' in r], list(range(3744, 3748)))
        for r in clicks.values():
            if 'shared_original_input' in r:
                self.assertEqual(r['shared_original_input']['source'], RECOVERED_ORBITAL_REBUILD_SOURCE.as_posix())
        expected = {3773: [511, 432], 3778: [60, 539], 3779: [27, 375], 3780: [260, 231],
                    3781: [636, 520], 3956: [511, 432], 3974: [437, 512]}
        for ordinal, point in expected.items():
            self.assertEqual(clicks[ordinal]['point'], point)
            self.assertTrue('related_control' in clicks[ordinal] or 'control_pointer' in clicks[ordinal])
        values = [r for r in self.rows if r.get('role') == 'counter']
        self.assertEqual(len(values), 35)
        self.assertEqual([r['value'] for r in values if r['owner_slot'] == 2], ['60', '62', '0', '0/0', '35'])
        self.assertEqual(sum(r.get('role') == 'control-label' for r in self.rows), 5)

    def test_73_native_build_sites_and_two_distinct_project_receipts(self):
        native = [r for r in self.rows if r['kind'] == 'point' and r['space'] == MAP_TILE]
        projects = [r for r in native if r.get('project') == 86]
        self.assertEqual([(r['point'], r['project_location_slot']) for r in projects], [([1, 3], 0)] * 2)
        self.assertNotEqual(projects[0]['source_receipt_sha256'], projects[1]['source_receipt_sha256'])
        build = [r for r in native if '-orbital-build-' in r['checkpoint']]
        self.assertEqual(len(build), 73)
        self.assertEqual(sum(r['production_project'] == -67 for r in build), 50)
        self.assertEqual(sum(r['production_project'] == -68 for r in build), 23)
