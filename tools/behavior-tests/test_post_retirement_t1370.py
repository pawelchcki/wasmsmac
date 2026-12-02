"""Focused original T1370 checks using only authorized typed fixtures."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1370_extract as trace
from state_trace.original_route_locations import MAP_TILE, RECOVERED_DIGITAL_SENTIENCE_SOURCE, recovered_save_campaign_locations


class T1370Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1370_TYPED_FACTS', 'T1370_RECOVERY_FACTS', 'T1370_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        cls.source, cls.mirror, cls.prior = (Path(os.environ[key]) for key in keys)
        cls.output = trace.serialize(cls.source, cls.prior)
        cls.doc = json.loads(cls.output)

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, trace.serialize(self.mirror, self.prior))
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5158704, '6f3b630868ca5fc0fa0aabccbb5468760270c53eb2f3700f96049f72d075d047'))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3471.json'
            path.write_bytes(self.output)
            stored = path.read_bytes()
            self.assertEqual(stored, self.output)
            trace.validate(json.loads(stored))

    def test_exact_seam_and_separate_notice_phases(self):
        prior = trace.pinned_json(self.prior, trace.PRIOR_SHA)
        self.assertEqual(self.doc['route'][0], prior['route'][-1])
        journal = self.doc['original_journal']
        self.assertEqual([r['index'] for r in journal], list(range(1289, 1371)))
        self.assertEqual(sum(r['action'] == 'turn-complete' for r in journal), 10)
        command, hq, menu, award, chosen, cards, directed, authorized, closure, completed, hercules = (
            self.doc['audit']['episodes']
        )
        self.assertEqual([a['index'] for a in self.doc['audit']['same_year_market_command_actions']],
                         [1286, 1287, 1288])
        self.assertTrue(command['measurement']['same_world_after_return'])
        self.assertFalse(command['measurement']['original_quote_or_notice_observed'])
        self.assertEqual(hq['measurement']['next_point'], [260, 391])
        self.assertEqual([award['input']['index'], cards['input']['index']], [1324, 1325])
        self.assertEqual(chosen['measurement']['native_labs'], [325, 0])
        self.assertEqual([authorized['input']['index'], completed['input']['index']], [1329, 1338])
        self.assertEqual(closure['measurement']['original_settled_placements'], [-1, 0, 0])
        self.assertIsNone(hercules['input'])
        bad = deepcopy(self.doc)
        bad['audit']['episodes'][0]['measurement']['original_quote_or_notice_observed'] = True
        with self.assertRaises(ValueError):
            trace.validate(bad)

    def test_final_state_and_save(self):
        final = self.doc['route'][-1]
        world = self.doc['worlds'][final['world']]
        gaia = world['native']['players'][0]
        self.assertEqual((trace.oak_queue(world)['minerals'], gaia['research_target'],
                          gaia['research_accumulated']), (4, 21, 55))
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['number_of_preexisting_native_saves']), (1370, [437, 512], 142))
        self.assertEqual(save['actual_before_frame'], self.doc['original_journal'][-1]['actual_frame'])
        self.assertNotEqual(save['observed_named_frame'], save['actual_before_frame'])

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


class T1370PublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        source = RECOVERED_DIGITAL_SENTIENCE_SOURCE
        cls.raw = (root / source).read_bytes()
        cls.geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
        cls.locations = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))

    def test_published_trace_and_independent_geometry(self):
        self.assertEqual((len(self.raw), sha256(self.raw).hexdigest()),
                         (5_158_704, '6f3b630868ca5fc0fa0aabccbb5468760270c53eb2f3700f96049f72d075d047'))
        self.assertEqual((len(self.geometry), sha256(self.geometry).hexdigest()),
                         (82_172, 'cbaa97fca94584b7c475cca2365dfb1673064716433895f97eb56a218c01ad0c'))
        trace.validate(json.loads(self.raw))

    def test_zero_reserve_market_and_research_controls(self):
        market = [r for r in self.locations if r['case'].endswith('-same-year-market')]
        rectangles = {r['pointer']: r for r in market if r['kind'] == 'rectangle'}
        clicks = {r['original_action_index']: r for r in market if r['kind'] == 'point'}
        self.assertEqual((len(rectangles), list(clicks)), (6, [1286, 1287, 1288]))
        for click, expected in zip(clicks.values(), ([60, 539], [27, 375], [260, 391]), strict=True):
            target = rectangles[click['control_pointer']]
            self.assertEqual(click['point'], expected)
            self.assertEqual(target['viewport_sha256'], click['control_viewport_sha256'])
            self.assertEqual(len(click['control_region_rgb_sha256']), 64)
        named = {r['original_action_index']: r for r in self.locations if r['kind'] == 'point'
                 and r.get('original_action_index') in (1324, 1325, 1356)}
        self.assertEqual([named[i]['point'] for i in (1324, 1325, 1356)], [[512, 658], [340, 190], [511, 432]])
        self.assertEqual(named[1325]['label'], 'GRAVITON THEORY')
        self.assertEqual(named[1325]['related_control']['viewport_sha256'], named[1325]['viewport_sha256'])
        self.assertNotEqual(named[1356]['control_viewport_sha256'], named[1356]['viewport_sha256'])
        self.assertEqual(len(named[1356]['control_region_rgb_sha256']), 64)

    def test_original_project_placement_phases(self):
        native = [r for r in self.locations if r.get('project') == 91 and r['space'] == MAP_TILE]
        self.assertEqual(len(native), 5)
        self.assertTrue(all(r['point'] == [1, 3] and r['actor']['native_slot'] == 0 for r in native))
        self.assertTrue(all(r['actor']['owner_slot'] == 2 for r in native))
        self.assertEqual([r.get('project_location_slot') for r in native], [None, None, 0, -1, 0])
        settled, = (r for r in native if r['checkpoint'].endswith('authorization-through-settled'))
        self.assertEqual(settled['production_minerals'], 13716)
