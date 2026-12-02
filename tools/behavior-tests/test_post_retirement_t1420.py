"""Focused original T1420 checks using only authorized typed fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1420_extract as trace
from state_trace.original_route_locations import MAP_TILE, RECOVERED_OAK_GRAVSHIP_SOURCE, VIEWPORT_SPACE
from state_trace.original_route_locations import recovered_save_campaign_locations


class T1420Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1420_TYPED_FACTS', 'T1420_RECOVERY_FACTS', 'T1420_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior = (Path(os.environ[key]) for key in keys)
        cls.output = trace.serialize(cls.source, cls.prior)
        cls.doc = json.loads(cls.output)

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5675022, '947fd41047fec3fcaaa39db6589ab008eaa9f446e4cbeccce173c2e08969a52f'))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3521.json'
            path.write_bytes(self.output)
            stored = path.read_bytes()
            self.assertEqual(stored, self.output)
            trace.validate(json.loads(stored))

    def test_exact_seam_and_separate_notice_phases(self):
        prior = trace.pinned_json(self.prior, trace.PRIOR_SHA)
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(1842, 2033)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        episodes = self.doc['audit']['episodes']
        bridge = self.doc['audit']['same_year_oak_gravship_extension']
        self.assertEqual([a['index'] for a in bridge['actions']], list(range(1835, 1842)))
        self.assertEqual(bridge['actions'][5]['point'], [562, 515])
        self.assertEqual([s['native']['unit_count'] for s in self.doc['route']], list(trace.ACTOR_COUNTS))

        def measurement(suffix):
            return next(e['measurement'] for e in episodes if e['source_id'].endswith(suffix))

        self.assertEqual(measurement('production-picker.native-picker')['selected_index'], 2)
        self.assertEqual(measurement('skybase-focused.native-picker')['selected_index'], 3)
        samples = measurement('oak-gravship-ordinary-calendar')['samples']
        self.assertEqual([s['resplendent_oak_original_tile_sample']['queue']['minerals'] for s in samples],
                         list(range(10, 21)))
        self.assertEqual(measurement('original-scout-home-with-changed-slot')['double_native_home'], [36, 36])
        orbital = [e for e in episodes if '-orbital-build-' in e['source_id']]
        self.assertEqual([sum(e['year'] == y for e in orbital) for y in (3512, 3513, 3514)], [18, 35, 6])
        self.assertEqual(sum(e['input'] is not None for e in orbital), 46)
        bad = deepcopy(self.doc)
        bad['audit']['same_year_oak_gravship_extension']['native']['units'][0]['x'] += 2
        with self.assertRaises(ValueError):
            trace.validate(bad)

    def test_final_state_and_save(self):
        final = self.doc['route'][-1]
        world = self.doc['worlds'][final['world']]
        gaia = world['native']['players'][0]
        self.assertEqual((trace.oak_queue(world)['minerals'], gaia['research_target'],
                          gaia['research_accumulated']), (20, 23, 270))
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['number_of_preexisting_native_saves']), (2032, [437, 512], 147))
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


class T1420PublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        source = RECOVERED_OAK_GRAVSHIP_SOURCE
        cls.raw = (root / source).read_bytes()
        cls.geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
        cls.rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))

    def test_exact_published_original_and_independent_geometry(self):
        self.assertEqual((len(self.raw), sha256(self.raw).hexdigest()),
                         (5_675_022, '947fd41047fec3fcaaa39db6589ab008eaa9f446e4cbeccce173c2e08969a52f'))
        self.assertEqual((len(self.geometry), sha256(self.geometry).hexdigest()),
                         (150_906, 'd4e2e2a9ee207cb268391add31b16b4abcfeb6ff25c6ae84ca650083cc63f81c'))
        trace.validate(json.loads(self.raw))

    def test_six_physical_oak_actions_have_equal_region_proof(self):
        rows = [r for r in self.rows if r['case'].endswith('-oak-gravship')]
        paint = {r['pointer']: r for r in rows if r['kind'] == 'rectangle'}
        clicks = {r['original_action_index']: r for r in rows if r['kind'] == 'point' and r['space'] == VIEWPORT_SPACE}
        sites = [r for r in rows if r['space'] == MAP_TILE]
        self.assertEqual((len(paint), list(clicks)), (32, list(range(1836, 1842))))
        self.assertEqual([(r['point'], r['production_project'], r['production_minerals']) for r in sites],
                         [([4,38], 74, 10), ([4,38], 75, 10)])
        self.assertEqual(clicks[1840]['point'], [562,515])
        for click in clicks.values():
            target = paint[click['control_pointer']]
            self.assertEqual(target['viewport_sha256'], click['control_viewport_sha256'])
            self.assertEqual(click['viewport_sha256'], click['control_measurement_frame_sha256'])
            x, y = click['point']
            left, top, right, bottom = target['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        card, = (r for r in paint.values() if r['original_action_index'] == 1839 and r['role'] == 'option')
        self.assertEqual(card['bounds'], [581,69,713,174])
        self.assertTrue(any(r['original_action_index'] == 1839 and r['label'] == '38 TURNS' for r in paint.values()))

    def test_every_nessus_ack_and_native_city_are_indexed_once(self):
        points = [r for r in self.rows if r['kind'] == 'point']
        native = [r for r in points if r['space'] == MAP_TILE and '-orbital-build-' in r['checkpoint']]
        ids = {r['original_action_index'] for r in native}
        self.assertEqual((len(native), len(ids)), (59, 59))
        counts = [sum(r['native_turn'] == turn for r in native) for turn in (1412,1413,1414)]
        self.assertEqual(counts, [18,35,6])
        self.assertTrue(all(r['actor']['owner_slot'] == 2 and r['production_project'] == -66 for r in native))
        acknowledgments = [r for r in points if r['space'] == VIEWPORT_SPACE and r.get('original_action_index') in ids]
        self.assertEqual(len(acknowledgments), 59)
        self.assertEqual(sum('control_region_rgb_sha256' in r for r in acknowledgments), 13)
        rectangles = {r['pointer']:r for r in self.rows if r['kind'] == 'rectangle'}
        for record in acknowledgments:
            control = rectangles[record['related_control']['pointer']]
            self.assertEqual((record['point'], control['bounds']), ([511,432], [182,422,840,442]))
        scout, = (r for r in points if r.get('home_base_id') == 36 and r.get('native_design_id') == 74)
        self.assertEqual((scout['point'], scout['actor']['native_slot']), ([4,38], 1984))
