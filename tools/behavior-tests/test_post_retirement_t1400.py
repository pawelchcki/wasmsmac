"""Focused original T1400 checks using only authorized typed fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1400_extract as trace
from state_trace.original_route_locations import MAP_TILE, RECOVERED_NESSUS_ASTEROID_SOURCE, recovered_save_campaign_locations


class T1400Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1400_TYPED_FACTS', 'T1400_RECOVERY_FACTS', 'T1400_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior = (Path(os.environ[key]) for key in keys)
        cls.output = trace.serialize(cls.source, cls.prior)
        cls.doc = json.loads(cls.output)

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5226624, '14f0a42e5105b0b4bd27d2e9c11dd542972a9f870af9eebe30b4916170afc8fe'))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3501.json'
            path.write_bytes(self.output)
            stored = path.read_bytes()
            self.assertEqual(stored, self.output)
            trace.validate(json.loads(stored))

    def test_exact_seam_and_separate_notice_phases(self):
        prior = trace.pinned_json(self.prior, trace.PRIOR_SHA)
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(1534, 1738)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        episodes = self.doc['audit']['episodes']
        self.assertEqual(len(episodes), 69)
        self.assertEqual([a['index'] for a in self.doc['audit']['same_year_pre_graviton_actions']],
                         list(range(1528, 1534)))
        self.assertEqual([s['native']['unit_count'] for s in self.doc['route']], list(trace.ACTOR_COUNTS))

        def event(suffix):
            return next(e for e in episodes if e['source_id'].endswith(suffix))

        strike = event('strike.measured-control')
        self.assertEqual(strike['acknowledgment']['index'], 1552)
        self.assertIsNone(strike['input'])
        self.assertEqual(event('relaunch-series-and-survey')['measurement']['counted_genuine_original_mining_notices'], 20)
        for suffix, hive in (('asteroid-satellite-report.measured-report', '0'),
                             ('relaunch-satellite-report.measured-report', '20')):
            cells = [r['cells'][1] for r in event(suffix)['measurement']['rows']]
            self.assertEqual([c['painted_value'] for c in cells], ['0', hive, *(['0'] * 5)])
            self.assertTrue(all('mask' not in cell for cell in cells))
        self.assertEqual(event('award.native-and-unlock')['input']['index'], 1704)
        self.assertEqual(event('surface.actual-cards')['input']['index'], 1705)
        self.assertEqual(event('award-and-applied-gravitonics-choice')['measurement']['actual_native_labs'], [335, 6])
        actor = self.doc['audit']['design74_observation']['actor']
        self.assertEqual((actor['runtime_id'], actor['x'], actor['y']), (2038, 4, 38))
        self.assertNotIn('home', actor)
        bad = deepcopy(self.doc)
        bad['route'][-1]['native']['unit_count'] = 2048
        with self.assertRaises(ValueError):
            trace.validate(bad)

    def test_final_state_and_save(self):
        final = self.doc['route'][-1]
        world = self.doc['worlds'][final['world']]
        gaia = world['native']['players'][0]
        self.assertEqual((trace.oak_queue(world)['minerals'], gaia['research_target'],
                          gaia['research_accumulated']), (0, 23, 50))
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['number_of_preexisting_native_saves']), (1737, [437, 512], 145))
        self.assertEqual(save['actual_before_frame'], self.doc['original_journal'][-1]['actual_frame'])
        self.assertEqual(save['observed_named_frame'], save['actual_before_frame'])
        self.assertEqual(save['byte_count'], 333132)

    def test_only_exact_notice_frames_link(self):
        journal = {row['index']: row for row in self.doc['original_journal']}
        notices = self.doc['audit']['ui_measurements']
        markets = [n for n in notices if n['id'].endswith(':market')]
        self.assertEqual((len(markets), len(notices) - len(markets)), (10, 10))
        for notice in markets:
            measured = notice['measurement']['measured_paint']['sha256']
            actual = journal[notice['measurement']['original_pending_action'] + 1]
            link = notice['input']
            self.assertEqual(link is not None, measured == actual['actual_frame']['sha256'])
            if link:
                self.assertEqual(link['before_frame'], actual['actual_frame'])


class T1400PublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        source = RECOVERED_NESSUS_ASTEROID_SOURCE
        cls.raw = (root / source).read_bytes()
        cls.geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
        cls.locations = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))

    def test_published_campaign_and_independent_geometry(self):
        self.assertEqual((len(self.raw), sha256(self.raw).hexdigest()),
                         (5_226_624, '14f0a42e5105b0b4bd27d2e9c11dd542972a9f870af9eebe30b4916170afc8fe'))
        self.assertEqual((len(self.geometry), sha256(self.geometry).hexdigest()),
                         (141_087, '6ef8e59e4f6703d23a2c27685d3aa9d74f519404df65df6a68998dbd59a29ece'))
        trace.validate(json.loads(self.raw))

    def test_both_original_satellite_reports_and_nessus_notice_locations(self):
        for suffix, start, mining in (('after-strike', 1557, ['0'] * 7),
                                      ('after-rebuild', 1608, ['0', '20', '0', '0', '0', '0', '0'])):
            rows = [r for r in self.locations if r['case'].endswith(f'nessus-{suffix}')]
            paint = {r['pointer']: r for r in rows if r['kind'] == 'rectangle'}
            clicks = [r for r in rows if r['kind'] == 'point']
            self.assertEqual((len(paint), [r['original_action_index'] for r in clicks]), (50, list(range(start, start+4))))
            self.assertEqual([r['point'] for r in clicks], [[60, 539], [27, 375], [260, 231], [636, 520]])
            values = [r for r in paint.values() if r.get('role') == 'report-value']
            self.assertEqual(len(values), 35)
            self.assertEqual([(r['owner_slot'], r['value']) for r in values if r['label'] == 'Nessus Mining Station'],
                             list(enumerate(mining, 1)))
            for click in clicks:
                x, y = click['point']
                x0, y0, x1, y1 = paint[click['control_pointer']]['bounds']
                self.assertTrue(x0 <= x < x1 and y0 <= y < y1)
                self.assertEqual(len(click['control_region_rgb_sha256']), 64)
        named = {r['original_action_index']: r for r in self.locations if r['kind'] == 'point'
                 and r.get('original_action_index') in (1552, 1563)}
        self.assertEqual([r['point'] for r in named.values()], [[511, 432]] * 2)
        self.assertNotEqual(named[1552]['viewport_sha256'], named[1552]['control_viewport_sha256'])
        self.assertEqual(named[1563]['viewport_sha256'], named[1563]['control_viewport_sha256'])
        first, = (r for r in self.locations if r['space'] == MAP_TILE and r['checkpoint'] == 'first-relaunch-notice')
        self.assertEqual((first['point'], first['production_project'], first['actor']['native_slot']), ([29, 9], -66, 15))

    def test_original_pre_graviton_workshop_and_first_trained_scout_location(self):
        rows = [r for r in self.locations if r['case'].endswith('-pre-graviton-workshop')]
        clicks = [r for r in rows if r['kind'] == 'point']
        self.assertEqual([r['original_action_index'] for r in clicks], [1529, 1531, 1532, 1533])
        vacant, = (r for r in rows if r.get('checkpoint') == 'pre-graviton-chassis-picker'
                    and r.get('bounds') == [459, 266, 564, 357])
        self.assertEqual(vacant['role'], 'option')
        native, = (r for r in self.locations if r['space'] == MAP_TILE and r.get('point') == [4, 38]
                    and r.get('actor', {}).get('kind') == 'unit' and r['actor']['native_slot'] == 2038)
        self.assertEqual(native['checkpoint'], 'recovery:MY3501')
        self.assertEqual(native['actor']['owner_slot'], 1)
        chosen, = (r for r in self.locations if r['kind'] == 'point' and r.get('original_action_index') == 1705)
        self.assertEqual((chosen['label'], chosen['point']), ('APPLIED GRAVITONICS', [190, 205]))
        self.assertEqual(chosen['related_control']['viewport_sha256'], chosen['viewport_sha256'])
