"""Asset-free checks for the exact T1500 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1500_extract as trace
from state_trace.original_route_locations import (
    MAP_TILE, RECOVERED_CAPITAL_HAZE_SOURCE, VIEWPORT_SPACE, recovered_save_campaign_locations,
)


class ContinuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1500_TYPED_FACTS', 'T1500_RECOVERY_FACTS', 'T1500_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror, frozen archive paths')
        source, mirror, cls.prior = (Path(os.environ[k]) for k in keys)
        cls.output = trace.serialize(source, cls.prior)
        cls.mirror = trace.serialize(mirror, cls.prior)
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3601.json'
            path.write_bytes(cls.output)
            cls.doc = json.loads(path.read_bytes())

    def event(self, suffix):
        return next(e for e in self.doc['audit']['episodes'] if e['source_id'].endswith(suffix))

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, self.mirror)
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5270259, 'cd2979f83d454dcb6316db166976e4096bbff6ba2fda88bc81d6311f0e47523a'))
        trace.validate(self.doc)

    def test_seam_save_and_census(self):
        self.assertEqual(self.doc['route'][0], trace.pinned_json(self.prior, trace.PRIOR_SHA)['route'][-1])
        self.assertEqual([s['native']['unit_count'] for s in self.doc['route']], list(trace.ACTOR_COUNTS))
        self.assertEqual([a['index'] for a in self.doc['original_journal']], list(range(2630, 2775)))
        self.assertEqual(sum(a['action'] == 'turn-complete' for a in self.doc['original_journal']), 10)
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['byte_count'], save['number_of_preexisting_native_saves']),
                         (2774, [437, 512], 333600, 155))

    def test_oak_reset_and_capital_haze(self):
        reset = self.event('second-stock-reset-no-observed-actor')['measurement']
        self.assertEqual(reset['exact_sampled_oak_mineral_values'], [47, 47, 47, 47, 0])
        self.assertEqual(reset['exact_sampled_prototype_flags'], [5] * 5)
        self.assertEqual(reset['elapsed_years_between_observed_resets'], 48)
        haze = self.event('capital-severe-haze-notice-and-native-city')
        self.assertEqual(haze['input']['index'], 2760)
        closure = self.event('capital-haze-notice-and-settled-native')['measurement']
        self.assertEqual([s['cities'][0]['native_292'] for s in closure['original_settlements']], [0, 10, 9])
        self.assertEqual(closure['native_pending_rows'][0]['raw_292'], 10)
        self.assertEqual(closure['native_pending_rows'][0]['stored_intakes'], [40, 2, 3])

    def test_orbital_and_market_boundaries(self):
        orbital = [e for e in self.doc['audit']['episodes'] if '-orbital-build-' in e['source_id']]
        self.assertEqual([sum(e['year'] == y for e in orbital) for y in (3592, 3593)], [28, 6])
        self.assertEqual(sum(e['input'] is not None for e in orbital), 13)
        chain = self.event('notice-chain')
        self.assertEqual(chain['acknowledgments'][0]['native_year'], 3591)
        self.assertEqual(chain['measurement']['original_samples'][0]['original_notices'][0]['native_turn'], 1491)
        self.assertEqual(chain['my3599_hive_reserves'], [172954, 43238])
        bad = deepcopy(self.doc)
        notice = next(e for e in bad['audit']['ui_measurements'] if e['id'].endswith(':market'))
        notice['measurement']['native_market_before_ack']['all_faction_reserves']['player:2'] += 1
        with self.assertRaises(ValueError):
            trace.validate(bad)


class CapitalHazePublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        source = RECOVERED_CAPITAL_HAZE_SOURCE
        cls.raw = (root / source).read_bytes()
        cls.geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
        cls.rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))
        cls.clicks = {row['original_action_index']: row for row in cls.rows
                      if row['space'] == VIEWPORT_SPACE and row['kind'] == 'point'}
        cls.regions = {(row['source'], row['pointer']): row for row in cls.rows if row['kind'] == 'rectangle'}

    def related_region(self, click):
        control = click['related_control']
        return self.regions[control['source'], control['pointer']]

    def test_exact_published_original_and_independent_geometry(self):
        self.assertEqual((len(self.raw), sha256(self.raw).hexdigest()),
                         (5_270_259, 'cd2979f83d454dcb6316db166976e4096bbff6ba2fda88bc81d6311f0e47523a'))
        self.assertEqual((len(self.geometry), sha256(self.geometry).hexdigest()),
                         (120_285, 'c63dc228c8df42c5a170d586fc6d8e7ae30926dd9325acd55fec8ac46edb6466'))
        trace.validate(json.loads(self.raw))

    def test_pending_and_strict_haze_and_oak_reset_locations(self):
        haze = self.clicks[2760]
        region = self.related_region(haze)
        self.assertEqual((haze['point'], region['bounds']), ([511, 432], [182, 422, 840, 442]))
        self.assertEqual(haze['viewport_sha256'], region['viewport_sha256'])
        native = [row for row in self.rows if row['space'] == MAP_TILE]
        cities = [row for row in native if 'native_haze_byte' in row]
        capital = [row for row in cities if row['point'] == [0, 38]]
        oak = [row for row in cities if row['point'] == [4, 38]]
        self.assertEqual([row['native_haze_byte'] for row in capital], [10, 0, 10, 9])
        self.assertEqual([row['stored_intakes'] for row in capital], [[40, 2, 3], [40, 2, 3], [40, 2, 2], [40, 2, 2]])
        self.assertEqual([row['native_haze_byte'] for row in oak], [0] * 4)
        self.assertEqual([row['stored_intakes'] for row in oak], [[31, 2, 2]] * 4)
        self.assertEqual([row['actor']['native_slot'] for row in cities], [35, 36] * 4)
        self.assertEqual([row['original_action_index'] for row in cities if 'original_action_index' in row], [2760, 2760])
        reset = [row for row in native if 'prototype_actor_count' in row and row['point'] == [4, 38]]
        self.assertEqual([row['production_minerals'] for row in reset], [47, 47, 47, 47, 0])
        self.assertEqual([(row['prototype_flags'], row['prototype_actor_count']) for row in reset], [(5, 0)] * 5)

    def test_orbital_and_market_clicks_keep_exact_and_regional_frame_links(self):
        orbital = [row for row in self.rows if row['space'] == MAP_TILE and '-orbital-build-' in row['checkpoint']]
        self.assertEqual(len(orbital), 34)
        self.assertEqual({row['production_project'] for row in orbital}, {-66})
        orbital_clicks = [self.clicks[row['original_action_index']] for row in orbital]
        self.assertEqual(sum('control_region_rgb_sha256' in row for row in orbital_clicks), 21)
        for click in orbital_clicks:
            self.assertEqual(click['point'], [511, 432])
            self.assertEqual(self.related_region(click)['bounds'], [182, 422, 840, 442])
        market = [row for row in self.rows if 'related_native_market' in row]
        self.assertEqual(len(market), 10)
        for click in market:
            self.assertEqual(set(click['related_native_market']), {'prior', 'pending', 'following'})
        first = self.clicks[2688]
        self.assertEqual(first['native_year'], 3591)
        self.assertIn('MY3592', self.related_region(first)['checkpoint'])
        self.assertNotEqual(first['control_viewport_sha256'], first['viewport_sha256'])
        self.assertTrue(first['control_region_rgb_sha256'])
