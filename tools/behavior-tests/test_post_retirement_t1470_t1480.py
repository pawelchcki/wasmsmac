"""Asset-free verification for the two consecutive recovery windows."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1470_t1480_extract as trace
from state_trace.original_route_locations import MAP_TILE, VIEWPORT_SPACE, RECOVERED_HERCULES_MARKET_SOURCE
from state_trace.original_route_locations import RECOVERED_MARKET_DEADLINES_SOURCE, recovered_save_campaign_locations


class ContinuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1470_TYPED_FACTS', 'T1470_RECOVERY_FACTS', 'T1480_TYPED_FACTS',
                'T1480_RECOVERY_FACTS', 'T1470_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        source, mirror, later, later_mirror, cls.prior = (Path(os.environ[k]) for k in keys)
        with TemporaryDirectory() as directory:
            seam = Path(directory) / 'citizen-gaian-my3571.json'
            cls.earlier = trace.serialize(source, cls.prior, 1470)
            cls.earlier_mirror = trace.serialize(mirror, cls.prior, 1470)
            seam.write_bytes(cls.earlier)
            cls.first = json.loads(seam.read_bytes())
            cls.later = trace.serialize(later, seam, 1480)
            cls.later_mirror = trace.serialize(later_mirror, seam, 1480)
            end = Path(directory) / 'citizen-gaian-my3581.json'
            end.write_bytes(cls.later)
            cls.second = json.loads(end.read_bytes())

    def test_exact_mirrors_and_stored_validation(self):
        for result, mirror, document, size, digest in (
            (self.earlier, self.earlier_mirror, self.first, 5181252,
             'e4d7be738405b454f1e757ed3241844ff394d698d3d4201b38a8f241c47360d5'),
            (self.later, self.later_mirror, self.second, 5180434,
             'a0d78cf7968db077556c4c1e3b89be34e06d644a7c93a48ee6c0fbdbef33e7ea'),
        ):
            self.assertEqual(result, mirror)
            self.assertEqual((len(result), sha256(result).hexdigest()), (size, digest))
            trace.validate(document)

    def test_save_seams_and_stock(self):
        self.assertEqual(self.first['route'][0], trace.pinned_json(self.prior, trace.P354_SHA)['route'][-1])
        self.assertEqual(self.first['route'][-1], self.second['route'][0])
        for doc, first, last, files, stock in ((self.first, 2341, 2415, 152, 22),
                                               (self.second, 2416, 2488, 153, 32)):
            self.assertEqual([a['index'] for a in doc['original_journal']], list(range(first, last + 1)))
            self.assertEqual(sum(a['action'] == 'turn-complete' for a in doc['original_journal']), 10)
            save = doc['audit']['save_game']
            self.assertEqual((save['original_actual_point'], save['number_of_preexisting_native_saves']),
                             ([437, 512], files))
            self.assertEqual(trace.oak_queue(doc['worlds'][doc['route'][-1]['world']])['minerals'], stock)

    def test_original_market_chains_and_hercules(self):
        for doc, start, deadline, links in ((self.first, 3562, 1481, 10), (self.second, 3572, 1491, 9)):
            chain = next(e for e in doc['audit']['episodes'] if e['source_id'].endswith('notice-chain'))
            samples = chain['measurement']['original_samples']
            self.assertEqual([s['actual_original_year'] for s in samples], list(range(start, start + 10)))
            self.assertEqual([s['original_notices'][0]['native_market']['player:2']['deadline_turn']
                              for s in samples], list(range(deadline, deadline + 10)))
            self.assertTrue(all(a['point'] == [511, 432] for a in chain['acknowledgments']))
            self.assertEqual(sum(m['input'] is not None for m in doc['audit']['ui_measurements']
                                 if m['id'].endswith(':market')), links)
        recession = next(e for e in self.first['audit']['episodes'] if 'hercules-receded' in e['source_id'])
        self.assertEqual(recession['measurement']['elapsed_actual_notice_years'], 20)
        self.assertEqual(recession['acknowledgment']['index'], 2401)
        self.assertIsNone(recession['input'])

    def test_contradictory_market_receipt_fails(self):
        bad = deepcopy(self.second)
        notice = next(e for e in bad['audit']['ui_measurements'] if e['id'].endswith(':market'))
        notice['measurement']['native_market_before_ack']['all_faction_reserves']['player:1'] = 1
        with self.assertRaises(ValueError):
            trace.validate(bad)


class MarketChainPublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        cls.archives = {}
        for source in (RECOVERED_HERCULES_MARKET_SOURCE, RECOVERED_MARKET_DEADLINES_SOURCE):
            raw = (root / source).read_bytes()
            geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
            cls.archives[source.stem] = raw, geometry, list(recovered_save_campaign_locations(
                root, ('point', 'rectangle'), source=source))

    def test_exact_published_original_sources(self):
        for name, sizes, digests in (
                ('citizen-gaian-my3571', (5_181_252, 78_427),
                 ('e4d7be738405b454f1e757ed3241844ff394d698d3d4201b38a8f241c47360d5',
                  '579bb7de91b94384bc8e065344160d776e2fe286c4355b9768d7a053b697bd24')),
                ('citizen-gaian-my3581', (5_180_434, 77_768),
                 ('a0d78cf7968db077556c4c1e3b89be34e06d644a7c93a48ee6c0fbdbef33e7ea',
                  '872afac5114936906a18e0626a27c284a857b9ecaf3f8225cb2755ba46f1976c'))):
            original, geometry, _ = self.archives[name]
            self.assertEqual((len(original), len(geometry)), sizes)
            self.assertEqual((sha256(original).hexdigest(), sha256(geometry).hexdigest()), digests)
            trace.validate(json.loads(original))

    def test_all_twenty_original_market_actions_resolve_to_their_measured_controls(self):
        count = 0
        for original, _, rows in self.archives.values():
            doc = json.loads(original)
            episode_index, chain = next((i, e) for i, e in enumerate(doc['audit']['episodes'])
                                        if e['source_id'].endswith('market-notice-chain'))
            samples = chain['measurement']['original_samples']
            actions = [notice['original_control'] for sample in samples for notice in sample['original_notices']]
            self.assertEqual(len(actions), 10)
            for i, (action, sample) in enumerate(zip(actions, samples, strict=True)):
                clicks = [r for r in rows if r['kind'] == 'point' and r.get('original_action_index') == action['index']]
                click, = clicks
                expected = click['related_control']
                control, = (r for r in rows if (r['source'], r['pointer']) == (expected['source'], expected['pointer']))
                self.assertEqual((click['space'], control['space']), (VIEWPORT_SPACE, VIEWPORT_SPACE))
                self.assertEqual((click['point'], control['bounds']), ([511,432], [182,422,840,442]))
                self.assertEqual(click['viewport_sha256'], control['viewport_sha256'])
                self.assertEqual('control_region_rgb_sha256' in click, action['index'] == 2418)
                base = f'/audit/episodes/{episode_index}/measurement/original_samples/{i}'
                self.assertEqual(click['related_native_market'], {
                    'prior': {'source': click['source'], 'pointer': f'{base}/prior_ordinary',
                              'source_receipt_sha256': sample['prior_ordinary']['source']['sha256']},
                    'pending': {'source': click['source'], 'pointer': f'{base}/original_notices/0',
                                'source_receipt_sha256': sample['original_notices'][0]['native_world']['sha256']},
                    'following': {'source': click['source'], 'pointer': f'{base}/followed_ordinary',
                                  'source_receipt_sha256': sample['followed_ordinary']['source']['sha256']},
                })
                count += 1
            self.assertEqual(sum('related_native_market' in r for r in rows), 10)
        self.assertEqual(count, 20)

    def test_original_hercules_control_and_measured_native_production_worlds(self):
        first = self.archives['citizen-gaian-my3571'][2]
        press, = (r for r in first if r['kind'] == 'point' and r.get('original_action_index') == 2401)
        self.assertEqual(press['point'], [511,432])
        self.assertNotEqual(press['control_viewport_sha256'], press['viewport_sha256'])
        self.assertTrue(press['control_region_rgb_sha256'])
        for i, (_, _, rows) in enumerate(self.archives.values()):
            sites = [r for r in rows if r['space'] == MAP_TILE and r.get('production_project') == 75]
            self.assertEqual(len(sites), 22)
            self.assertEqual([r['production_minerals'] for r in sites if r['point'] == [0,38]], [0]*11)
            self.assertEqual([r['production_minerals'] for r in sites if r['point'] == [4,38]],
                             list(range(12+10*i, 23+10*i)))
