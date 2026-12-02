"""Asset-free checks for the exact T1530 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1530_extract as trace
from state_trace.original_route_locations import (
    MAP_TILE, RECOVERED_STASIS_GARRISON_SOURCE, VIEWPORT_SPACE, recovered_save_campaign_locations,
)


class ContinuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1530_TYPED_FACTS', 'T1530_RECOVERY_FACTS', 'T1530_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror, frozen archive paths')
        source, mirror, cls.prior = (Path(os.environ[k]) for k in keys)
        cls.output = trace.serialize(source, cls.prior)
        cls.mirror = trace.serialize(mirror, cls.prior)
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3631.json'
            path.write_bytes(cls.output)
            cls.doc = json.loads(path.read_bytes())

    def event(self, suffix):
        return next(e for e in self.doc['audit']['episodes'] if e['source_id'].endswith(suffix))

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, self.mirror)
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5233874, '5140c2071c195a92796b231dbb8d00d35fc611f29b51cc947e8ed7335e3ed0ff'))
        trace.validate(self.doc)

    def test_seam_save_and_census(self):
        self.assertEqual(self.doc['route'][0], trace.pinned_json(self.prior, trace.PRIOR_SHA)['route'][-1])
        self.assertEqual([s['native']['unit_count'] for s in self.doc['route']], list(trace.ACTOR_COUNTS))
        self.assertEqual([a['index'] for a in self.doc['original_journal']], list(range(2939, 3014)))
        self.assertEqual(sum(a['action'] == 'turn-complete' for a in self.doc['original_journal']), 10)
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['byte_count'], save['number_of_preexisting_native_saves']),
                         (3013, [437, 512], 333600, 158))

    def test_hercules_and_native_garrison_samples(self):
        notice = self.event('hercules-perihelion.measured-control')
        self.assertEqual(notice['acknowledgment']['index'], 2999)
        self.assertIsNone(notice['input'])
        self.assertEqual(notice['measurement']['elapsed_observed_approach_years'], 80)
        rows = self.event('dome-to-stasis-garrison-queue')['measurement']['original_settlements']
        self.assertEqual([r['native_city_slot_8_queue']['project'] for r in rows[:3]], [-67, -78, 131])
        self.assertTrue(all(r['design_131_total'] == 1264 for r in rows))
        self.assertEqual([r['design_131_at_city'] for r in rows[-4:]], [21, 23, 24, 24])
        stage = self.doc['route'][-1]
        bad = deepcopy(rows[-1])
        bad['all_design_131_world_tile_counts'][0][2] += 1
        with self.assertRaises(ValueError):
            trace.check_garrison_sample(bad, stage, self.doc['worlds'][stage['world']])

    def test_crop_and_market_boundaries(self):
        chain = self.doc['audit']['market_notice_chain']
        self.assertEqual([r['gaian_reserves'] for r in chain],
                         [[n, n, n + 10] for n in range(30, 130, 10)])
        last = self.doc['audit']['settled_market'][-1]['measurement']
        self.assertEqual(last['faction_market_native_fields']['player:2'],
                         {'stake': 2758, 'deadline_turn': 1550})
        calendar = self.event('capital-crops-settled-calendar')['measurement']['original_settlements']
        self.assertTrue(all(r['cities'][0]['raw_city_byte_292'] == 0 for r in calendar[-11:]))
        self.assertEqual(calendar[-1]['cities'][0]['stored_intakes'], [40, 2, 3])


class StasisPublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        source = RECOVERED_STASIS_GARRISON_SOURCE
        cls.raw = (root / source).read_bytes()
        cls.geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
        cls.rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))
        cls.clicks = {row['original_action_index']: row for row in cls.rows
                      if row['space'] == VIEWPORT_SPACE and row['kind'] == 'point'}
        cls.regions = {(row['source'], row['pointer']): row for row in cls.rows if row['kind'] == 'rectangle'}

    def test_exact_published_original_and_independent_geometry(self):
        self.assertEqual((len(self.raw), sha256(self.raw).hexdigest()),
                         (5_233_874, '5140c2071c195a92796b231dbb8d00d35fc611f29b51cc947e8ed7335e3ed0ff'))
        self.assertEqual((len(self.geometry), sha256(self.geometry).hexdigest()),
                         (80_351, '452edeb067247a608c1c732addd63188f76f43043e24bc59c4ade712c7004d44'))
        trace.validate(json.loads(self.raw))

    def test_original_hercules_and_market_control_locations(self):
        forecast = self.clicks[2999]
        ref = forecast['related_control']
        control = self.regions[ref['source'], ref['pointer']]
        self.assertEqual((forecast['point'], control['bounds']), ([511, 432], [182, 422, 840, 442]))
        self.assertTrue(forecast['control_region_rgb_sha256'])
        earlier, = (r for r in self.regions.values() if r['label'] == 'Earlier Hercules approach panel')
        self.assertEqual((earlier['checkpoint'], earlier['bounds']), ('MY3550:hercules-perihelion', [174, 255, 850, 450]))
        self.assertEqual(earlier['measurement_reference_viewport_sha256'], forecast['control_viewport_sha256'])
        markets = [r for r in self.clicks.values() if 'related_native_market' in r]
        self.assertEqual(len(markets), 10)
        self.assertTrue(self.clicks[2941]['control_region_rgb_sha256'])

    def test_garrison_census_and_city_intake_points(self):
        native = [row for row in self.rows if row['space'] == MAP_TILE]
        queues = [row for row in native if 'local_design_actor_count' in row]
        self.assertEqual(len(queues), 11)
        self.assertEqual([(r['point'], r['production_project']) for r in queues], [([1, 53], 131)] * 11)
        self.assertEqual([r['local_design_actor_count'] for r in queues[-4:]], [21, 23, 24, 24])
        self.assertEqual([r['production_minerals'] for r in (queues[0], queues[-1])], [76158, 77766])
        for queue in queues:
            cohort = [r for r in native if r['checkpoint'] == queue['checkpoint'] and 'cohort_tile_actor_count' in r]
            self.assertEqual(sum(r['cohort_tile_actor_count'] for r in cohort), 1264)
            site, = (r for r in cohort if r['point'] == [1, 53])
            self.assertEqual(site['cohort_tile_actor_count'], queue['local_design_actor_count'])
            self.assertEqual(len(cohort), len({tuple(r['point']) for r in cohort}))
        city = [row for row in native if 'native_city_effect_byte' in row]
        self.assertEqual([row['native_city_effect_byte'] for row in city], [0] * 22)
        self.assertEqual([row['stored_intakes'] for row in city], [[40, 2, 3], [31, 2, 2]] * 11)
