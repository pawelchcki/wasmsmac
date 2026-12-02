"""Focused original T1410 checks using only authorized typed fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1410_extract as trace
from state_trace.original_route_locations import MAP_TILE, RECOVERED_GRAVSHIP_SOURCE, recovered_save_campaign_locations


class T1410Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1410_TYPED_FACTS', 'T1410_RECOVERY_FACTS', 'T1410_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior = (Path(os.environ[key]) for key in keys)
        cls.output = trace.serialize(cls.source, cls.prior)
        cls.doc = json.loads(cls.output)

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5562051, '2130f35d9b305d77e1f031d12c42c6228effea14fed7f4090ae557ebf09be099'))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3511.json'
            path.write_bytes(self.output)
            stored = path.read_bytes()
            self.assertEqual(stored, self.output)
            trace.validate(json.loads(stored))

    def test_exact_seam_and_separate_notice_phases(self):
        prior = trace.pinned_json(self.prior, trace.PRIOR_SHA)
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(1760, 1835)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        history, home, registration, calendar, nessus = self.doc['audit']['episodes']
        bridge = self.doc['audit']['same_year_gravship_extension']
        self.assertEqual([a['index'] for a in bridge['actions']], list(range(1738, 1760)))
        self.assertEqual([s['native']['unit_count'] for s in self.doc['route']], list(trace.ACTOR_COUNTS))
        self.assertEqual(home['measurement']['direct_read_home_slots'], [36, 36])
        self.assertEqual(len(history['measurement']['exact_original_after_registration_sources']), 161)
        self.assertEqual(registration['measurement']['after_chassis_card']['label'], 'SRAVSHIP')
        self.assertEqual(bridge['queues'][35]['project'], 75)
        self.assertEqual([s['capital_queue']['minerals'] for s in calendar['measurement']['member_calendar']],
                         [0] * 11)
        self.assertEqual(nessus['acknowledgment']['index'], 1827)
        self.assertIsNone(nessus['input'])
        bad = deepcopy(self.doc)
        bad['audit']['same_year_gravship_extension']['native']['units'][0]['x'] += 2
        with self.assertRaises(ValueError):
            trace.validate(bad)

    def test_final_state_and_save(self):
        final = self.doc['route'][-1]
        world = self.doc['worlds'][final['world']]
        gaia = world['native']['players'][0]
        self.assertEqual((trace.oak_queue(world)['minerals'], gaia['research_target'],
                          gaia['research_accumulated']), (10, 23, 160))
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['number_of_preexisting_native_saves']), (1834, [437, 512], 146))
        self.assertEqual(save['actual_before_frame'], self.doc['original_journal'][-1]['actual_frame'])
        self.assertNotEqual(save['observed_named_frame'], save['actual_before_frame'])
        self.assertEqual(save['byte_count'], 333600)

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


class T1410PublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        source = RECOVERED_GRAVSHIP_SOURCE
        cls.raw = (root / source).read_bytes()
        cls.geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
        cls.locations = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))

    def test_published_campaign_and_independent_geometry(self):
        self.assertEqual((len(self.raw), sha256(self.raw).hexdigest()),
                         (5_562_051, '2130f35d9b305d77e1f031d12c42c6228effea14fed7f4090ae557ebf09be099'))
        self.assertEqual((len(self.geometry), sha256(self.geometry).hexdigest()),
                         (165_660, 'd69ad081965d607b4288d57d96c8edbd0898f21f426109c50da3343680a3e425'))
        trace.validate(json.loads(self.raw))

    def test_twenty_original_workshop_and_capital_actions(self):
        route = [r for r in self.locations if r['case'].endswith('-gravship-and-capital')]
        paint = {r['pointer']: r for r in route if r['kind'] == 'rectangle'}
        clicks = {r['original_action_index']: r for r in route if r['kind'] == 'point' and 'original_action_index' in r}
        self.assertEqual((len(paint), list(clicks)), (304, [*range(1739, 1752), *range(1753, 1760)]))
        different = []
        for ordinal, click in clicks.items():
            target = paint[click['control_pointer']]
            self.assertEqual(target['viewport_sha256'], click['control_viewport_sha256'])
            self.assertEqual(click['viewport_sha256'], click['control_measurement_frame_sha256'])
            if target['viewport_sha256'] != click['viewport_sha256']:
                different.append(ordinal)
            x, y = click['point']
            x0, y0, x1, y1 = target['bounds']
            self.assertTrue(x0 <= x < x1 and y0 <= y < y1)
        self.assertEqual(different, [1739, 1741, 1753])
        self.assertEqual([clicks[i]['point'] for i in (1750, 1755, 1756, 1757, 1758)],
                         [[295, 499], [876, 98], [876, 98], [647, 123], [562, 515]])
        self.assertNotEqual(clicks[1755]['viewport_sha256'], clicks[1756]['viewport_sha256'])
        self.assertEqual([r['value'] for r in paint.values() if r.get('role') == 'quote'], [48, 48, 64, 64, 48, 48])

    def test_original_native_site_and_scout_home(self):
        capital = [r for r in self.locations if r['pointer'].startswith('/same_year_gravship_and_capital/capital_before_after')]
        self.assertEqual([(r['point'], r['production_project'], r['production_minerals']) for r in capital],
                         [([0, 38], -69, 0), ([0, 38], 75, 0)])
        self.assertTrue(all(r['space'] == MAP_TILE and r['actor']['native_slot'] == 35 for r in capital))
        scout, = (r for r in self.locations if r.get('home_base_id') == 36 and r.get('native_design_id') == 74)
        self.assertEqual((scout['point'], scout['actor']['native_slot']), ([4, 38], 2038))
        nessus, = (r for r in self.locations if r.get('original_action_index') == 1827 and r['kind'] == 'point')
        self.assertNotEqual(nessus['control_viewport_sha256'], nessus['viewport_sha256'])
        self.assertEqual(nessus['control_measurement_frame_sha256'], nessus['viewport_sha256'])
        self.assertEqual(nessus['point'], [511, 432])
