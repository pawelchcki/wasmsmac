"""Asset-free verification for the two consecutive recovery windows."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1430_t1440_extract as trace
from state_trace.original_route_locations import MAP_TILE, VIEWPORT_SPACE, RECOVERED_APPLIED_GRAVITONICS_SOURCE
from state_trace.original_route_locations import RECOVERED_REPEAT_SUNSPOT_SOURCE, recovered_save_campaign_locations


class ContinuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1430_TYPED_FACTS', 'T1430_RECOVERY_FACTS', 'T1440_TYPED_FACTS',
                'T1440_RECOVERY_FACTS', 'T1430_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror and frozen archive paths')
        source, mirror, later, later_mirror, cls.prior = (Path(os.environ[k]) for k in keys)
        with TemporaryDirectory() as directory:
            seam = Path(directory) / 'citizen-gaian-my3531.json'
            cls.earlier = trace.serialize(source, cls.prior, 1430)
            cls.earlier_mirror = trace.serialize(mirror, cls.prior, 1430)
            seam.write_bytes(cls.earlier)
            cls.first = json.loads(seam.read_bytes())
            cls.later = trace.serialize(later, seam, 1440)
            cls.later_mirror = trace.serialize(later_mirror, seam, 1440)
            end = Path(directory) / 'citizen-gaian-my3541.json'
            end.write_bytes(cls.later)
            cls.second = json.loads(end.read_bytes())

    def test_exact_mirrors_and_stored_validation(self):
        for result, mirror, document, size, digest in (
            (self.earlier, self.earlier_mirror, self.first, 5163932,
             '06a3014132a0518a68c9841bfc04dcb9b8fee2897af9edce27a87453f59c2bd0'),
            (self.later, self.later_mirror, self.second, 5156787,
             '5326c8d845fee6ad7d14c95001a3afc4c067507a54092b415a4739ede695dd91'),
        ):
            self.assertEqual(result, mirror)
            self.assertEqual((len(result), sha256(result).hexdigest()), (size, digest))
            trace.validate(document)

    def test_save_seams_and_stock(self):
        self.assertEqual(self.first['route'][0], trace.pinned_json(self.prior, trace.P350_SHA)['route'][-1])
        self.assertEqual(self.first['route'][-1], self.second['route'][0])
        for doc, first, last, files, stock in ((self.first, 2033, 2108, 148, 30),
                                               (self.second, 2109, 2183, 149, 40)):
            self.assertEqual([a['index'] for a in doc['original_journal']], list(range(first, last + 1)))
            self.assertEqual(sum(a['action'] == 'turn-complete' for a in doc['original_journal']), 10)
            save = doc['audit']['save_game']
            self.assertEqual((save['original_actual_point'], save['number_of_preexisting_native_saves']),
                             ([437, 512], files))
            self.assertEqual(trace.oak_queue(doc['worlds'][doc['route'][-1]['world']])['minerals'], stock)

    def test_award_and_sunspot_links(self):
        def event(doc, suffix):
            return next(e for e in doc['audit']['episodes'] if e['source_id'].endswith(suffix))

        award = event(self.first, 'award.native-and-unlock')
        cards = event(self.first, 'surface.actual-cards')
        self.assertEqual((award['input']['index'], cards['input']['index']), (2082, 2083))
        self.assertEqual(award['measurement']['observed_labs'], [336, 341])
        selected = event(self.first, 'econometrics-selected')['measurement']
        self.assertEqual((selected['research_target'], selected['research_labs']), (75, 6))
        sunspot = event(self.second, 'sunspot-disruption-repeat.measured-control')
        self.assertEqual(sunspot['acknowledgment']['index'], 2155)
        self.assertIsNone(sunspot['input'])
        self.assertEqual(sunspot['measurement']['observed_native_diplomacy_context'],
                         {'modal': 1, 'commlink': 0, 'session': 0, 'peer_slot': 2})

    def test_contradictory_sunspot_receipt_fails(self):
        bad = deepcopy(self.second)
        event = next(e for e in bad['audit']['episodes'] if 'sunspot' in e['source_id'])
        event['measurement']['observed_native_diplomacy_context']['commlink'] = 1
        with self.assertRaises(ValueError):
            trace.validate(bad)


class ContinuationPublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        cls.archives = {}
        for source in (RECOVERED_APPLIED_GRAVITONICS_SOURCE, RECOVERED_REPEAT_SUNSPOT_SOURCE):
            raw = (root / source).read_bytes()
            geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
            cls.archives[source.stem] = raw, geometry, list(recovered_save_campaign_locations(
                root, ('point', 'rectangle'), source=source))

    def test_exact_published_original_sources(self):
        for name, sizes, digests in (
                ('citizen-gaian-my3531', (5_163_932, 80_940),
                 ('06a3014132a0518a68c9841bfc04dcb9b8fee2897af9edce27a87453f59c2bd0',
                  '0dfffeeec66e1fdaef003700b0acbbb01ae51b51527a10a3851c9b5a1296e6e4')),
                ('citizen-gaian-my3541', (5_156_787, 78_791),
                 ('5326c8d845fee6ad7d14c95001a3afc4c067507a54092b415a4739ede695dd91',
                  '2b35ed4788e20bee398c7bdbcf1e022fcc17f2dffcb506ae1f7930dcb517dfbb'))):
            original, geometry, _ = self.archives[name]
            self.assertEqual((len(original), len(geometry)), sizes)
            self.assertEqual((sha256(original).hexdigest(), sha256(geometry).hexdigest()), digests)
            trace.validate(json.loads(original))

    def test_exact_original_research_and_sunspot_controls(self):
        first = self.archives['citizen-gaian-my3531'][2]
        second = self.archives['citizen-gaian-my3541'][2]
        for rows, index, point, bounds, cropped in (
                (first, 2082, [512,658], [252,649,772,669], False),
                (first, 2083, [510,205], [352,158,668,636], False),
                (second, 2155, [511,432], [182,422,840,442], True)):
            click, = (r for r in rows if r['kind'] == 'point' and r.get('original_action_index') == index)
            target, = (r for r in rows if r['pointer'] == click['related_control']['pointer'] and r['kind'] == 'rectangle')
            self.assertEqual((click['space'], target['space']), (VIEWPORT_SPACE, VIEWPORT_SPACE))
            self.assertEqual(click['viewport_sha256'], target['viewport_sha256'])
            self.assertEqual((click['point'], target['bounds']), (point, bounds))
            self.assertEqual('control_region_rgb_sha256' in click, cropped)
            if cropped:
                self.assertNotEqual(click['control_viewport_sha256'], click['viewport_sha256'])
        offers = [r for r in first if r.get('role') == 'option' and r.get('original_action_index') == 2083]
        self.assertEqual([r['native_id'] for r in offers], [58,75,76])

    def test_both_original_city_production_locations(self):
        for offset, (_, _, rows) in enumerate(self.archives.values()):
            cities = [r for r in rows if r['kind'] == 'point' and r['space'] == MAP_TILE and
                      r['pointer'].startswith('/audit/episodes/') and 'production_minerals' in r]
            self.assertEqual(len(cities), 22)
            self.assertEqual({r['production_project'] for r in cities}, {75})
            self.assertEqual([r['production_minerals'] for r in cities if r['point'] == [0,38]], [0]*11)
            self.assertEqual([r['production_minerals'] for r in cities if r['point'] == [4,38]],
                             list(range(20 + 10*offset, 31 + 10*offset)))
