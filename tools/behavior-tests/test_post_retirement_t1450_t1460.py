"""Asset-free verification for the two consecutive recovery windows."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1450_t1460_extract as trace
from state_trace.original_route_locations import MAP_TILE, VIEWPORT_SPACE, RECOVERED_OAK_THRESHOLD_SOURCE
from state_trace.original_route_locations import RECOVERED_SENTIENT_ECONOMETRICS_SOURCE, recovered_save_campaign_locations


class ContinuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1450_TYPED_FACTS', 'T1450_RECOVERY_FACTS', 'T1460_TYPED_FACTS',
                'T1460_RECOVERY_FACTS', 'T1450_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        source, mirror, later, later_mirror, cls.prior = (Path(os.environ[k]) for k in keys)
        with TemporaryDirectory() as directory:
            seam = Path(directory) / 'citizen-gaian-my3551.json'
            cls.earlier = trace.serialize(source, cls.prior, 1450)
            cls.earlier_mirror = trace.serialize(mirror, cls.prior, 1450)
            seam.write_bytes(cls.earlier)
            cls.first = json.loads(seam.read_bytes())
            cls.later = trace.serialize(later, seam, 1460)
            cls.later_mirror = trace.serialize(later_mirror, seam, 1460)
            end = Path(directory) / 'citizen-gaian-my3561.json'
            end.write_bytes(cls.later)
            cls.second = json.loads(end.read_bytes())

    def test_exact_mirrors_and_stored_validation(self):
        for result, mirror, document, size, digest in (
            (self.earlier, self.earlier_mirror, self.first, 5163448,
             '8307f157a8ac1c965497f29ab3962eff79a4e3ff18d5dac91bea3da4a05a8d82'),
            (self.later, self.later_mirror, self.second, 5167335,
             'b94012bc10f3fb0cb419053fda5d4d8fef84fca7331ebf13974c0f3411fbac96'),
        ):
            self.assertEqual(result, mirror)
            self.assertEqual((len(result), sha256(result).hexdigest()), (size, digest))
            trace.validate(document)

    def test_save_seams_and_stock(self):
        self.assertEqual(self.first['route'][0], trace.pinned_json(self.prior, trace.P352_SHA)['route'][-1])
        self.assertEqual(self.first['route'][-1], self.second['route'][0])
        for doc, first, last, files, stock in ((self.first, 2184, 2262, 150, 2),
                                               (self.second, 2263, 2340, 151, 12)):
            self.assertEqual([a['index'] for a in doc['original_journal']], list(range(first, last + 1)))
            self.assertEqual(sum(a['action'] == 'turn-complete' for a in doc['original_journal']), 10)
            save = doc['audit']['save_game']
            self.assertEqual((save['original_actual_point'], save['number_of_preexisting_native_saves']),
                             ([437, 512], files))
            self.assertEqual(trace.oak_queue(doc['worlds'][doc['route'][-1]['world']])['minerals'], stock)

    def test_award_and_sunspot_links(self):
        def event(doc, suffix):
            return next(e for e in doc['audit']['episodes'] if e['source_id'].endswith(suffix))

        boundary = event(self.first, 'prototyped-no-observed-actor')['measurement']
        self.assertEqual(boundary['exact_sampled_oak_mineral_values'], [47, 47, 47, 47, 0])
        self.assertEqual(boundary['exact_sampled_prototype_flags'], [1, 1, 1, 1, 5])
        self.assertTrue(all(not r['observed_gaian_actors_design75'] for r in boundary['actual_original_sources']))
        forecast = event(self.first, 'pending-2247.measured-control')
        self.assertEqual(forecast['measurement']['elapsed_observed_approach_years'], 80)
        self.assertEqual(forecast['acknowledgment']['index'], 2248)
        award = event(self.second, 'award.native-and-unlock')
        cards = event(self.second, 'surface.actual-cards')
        self.assertEqual((award['input']['index'], cards['input']['index']), (2321, 2322))
        self.assertEqual(award['measurement']['observed_labs'], [336, 347])
        self.assertEqual(cards['measurement']['first_card_row'][0]['card_bounds'], [344, 143, 678, 651])
        sunspot = event(self.second, 'sunspot-restoration-repeat.measured-control')
        self.assertEqual(sunspot['acknowledgment']['index'], 2288)
        self.assertEqual(sunspot['measurement']['observed_native_diplomacy_context'],
                         {'modal': 1, 'commlink': 0, 'session': 0, 'peer_slot': 2})
        self.assertEqual(self.second['audit']['market_transition']['settled_stages'],
                         ['recovery:MY3559', 'recovery:MY3560', 'recovery:MY3561'])

    def test_contradictory_sunspot_receipt_fails(self):
        bad = deepcopy(self.second)
        event = next(e for e in bad['audit']['episodes'] if 'sunspot' in e['source_id'])
        event['measurement']['observed_native_diplomacy_context']['commlink'] = 1
        with self.assertRaises(ValueError):
            trace.validate(bad)


class ThresholdPublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        cls.archives = {}
        for source in (RECOVERED_OAK_THRESHOLD_SOURCE, RECOVERED_SENTIENT_ECONOMETRICS_SOURCE):
            raw = (root / source).read_bytes()
            geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
            cls.archives[source.stem] = raw, geometry, list(recovered_save_campaign_locations(
                root, ('point', 'rectangle'), source=source))

    def test_exact_published_original_sources(self):
        for name, sizes, digests in (
                ('citizen-gaian-my3551', (5_163_448, 78_758),
                 ('8307f157a8ac1c965497f29ab3962eff79a4e3ff18d5dac91bea3da4a05a8d82',
                  '8f3d0ec861a98aaaf34f546cf7afc57cb961052a291052f061d65ec699db8388')),
                ('citizen-gaian-my3561', (5_167_335, 82_313),
                 ('b94012bc10f3fb0cb419053fda5d4d8fef84fca7331ebf13974c0f3411fbac96',
                  '554d8c62d7696546f0eb3baa0a6989aabf8cfb949b5986460779f34b3314cb62'))):
            original, geometry, _ = self.archives[name]
            self.assertEqual((len(original), len(geometry)), sizes)
            self.assertEqual((sha256(original).hexdigest(), sha256(geometry).hexdigest()), digests)
            trace.validate(json.loads(original))

    def test_threshold_cities_retain_all_five_direct_original_readbacks(self):
        rows = self.archives['citizen-gaian-my3551'][2]
        native = [r for r in rows if r['space'] == MAP_TILE and 'prototype_flags' in r]
        names = ['prior-settled', 'market-pending', 'riot-pending', 'riot-proceed-focused', 'next-settled']
        self.assertEqual(len(native), 10)
        oak = [r for r in native if r['point'] == [4,38]]
        cap = [r for r in native if r['point'] == [0,38]]
        self.assertEqual([r['checkpoint'] for r in oak], names)
        self.assertEqual([r['checkpoint'] for r in cap], names)
        self.assertEqual([r['native_turn'] for r in oak], [1448,1448,1449,1449,1449])
        self.assertEqual([r['production_minerals'] for r in oak], [47,47,47,47,0])
        self.assertEqual([r['production_minerals'] for r in cap], [0]*5)
        self.assertEqual([r['prototype_flags'] for r in oak], [1,1,1,1,5])
        self.assertEqual([r['prototype_actor_count'] for r in oak], [0]*5)
        self.assertEqual({r['production_project'] for r in native}, {75})

    def test_original_forecast_sunspot_award_research_and_market_controls(self):
        first = self.archives['citizen-gaian-my3551'][2]
        second = self.archives['citizen-gaian-my3561'][2]
        for rows, index, point, bounds, cropped in (
                (first, 2248, [511,432], [182,422,840,442], True),
                (second, 2288, [511,432], [182,422,840,442], True),
                (second, 2321, [512,658], [252,649,772,669], False),
                (second, 2322, [511,190], [344,143,678,651], False),
                (second, 2326, [511,432], [182,422,840,442], False)):
            click, = (r for r in rows if r['kind'] == 'point' and r.get('original_action_index') == index)
            actual = click['related_control']
            target, = (r for r in rows if (r['source'], r['pointer']) == (actual['source'], actual['pointer']))
            self.assertEqual((click['space'], target['space']), (VIEWPORT_SPACE, VIEWPORT_SPACE))
            self.assertEqual(click['viewport_sha256'], target['viewport_sha256'])
            self.assertEqual((click['point'], target['bounds']), (point, bounds))
            self.assertEqual('control_region_rgb_sha256' in click, cropped)
        options = [r for r in second if r.get('role') == 'option' and r.get('original_action_index') == 2322]
        self.assertEqual([r['native_id'] for r in options], [58])
