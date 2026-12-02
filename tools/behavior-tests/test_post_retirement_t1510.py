"""Asset-free checks for the exact T1510 continuation."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1510_extract as trace
from state_trace.original_route_locations import (
    MAP_TILE, RECOVERED_CROPS_SOURCE, VIEWPORT_SPACE, recovered_save_campaign_locations,
)


class ContinuationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keys = ('T1510_TYPED_FACTS', 'T1510_RECOVERY_FACTS', 'T1510_PRIOR_ARCHIVE')
        if not all(os.environ.get(key) for key in keys):
            raise unittest.SkipTest('Set typed source, mirror, frozen archive paths')
        source, mirror, cls.prior = (Path(os.environ[k]) for k in keys)
        cls.output = trace.serialize(source, cls.prior)
        cls.mirror = trace.serialize(mirror, cls.prior)
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'citizen-gaian-my3611.json'
            path.write_bytes(cls.output)
            cls.doc = json.loads(path.read_bytes())

    def event(self, suffix):
        return next(e for e in self.doc['audit']['episodes'] if e['source_id'].endswith(suffix))

    def test_exact_mirror_and_stored_validation(self):
        self.assertEqual(self.output, self.mirror)
        self.assertEqual((len(self.output), sha256(self.output).hexdigest()),
                         (5205647, '71516e7a0aae212d4b7769a9c95481628de01d7132da156da9a8d8e430ef7d4a'))
        trace.validate(self.doc)

    def test_seam_save_and_census(self):
        self.assertEqual(self.doc['route'][0], trace.pinned_json(self.prior, trace.PRIOR_SHA)['route'][-1])
        self.assertEqual([s['native']['unit_count'] for s in self.doc['route']], list(trace.ACTOR_COUNTS))
        self.assertEqual([a['index'] for a in self.doc['original_journal']], list(range(2775, 2854)))
        self.assertEqual(sum(a['action'] == 'turn-complete' for a in self.doc['original_journal']), 10)
        save = self.doc['audit']['save_game']
        self.assertEqual((save['actual_original_confirm_action_index'], save['original_actual_point'],
                          save['byte_count'], save['number_of_preexisting_native_saves']),
                         (2853, [437, 512], 333600, 156))

    def test_satellite_counters_and_frame_boundaries(self):
        survey = self.event('satellite-summary-and-exact-return')
        report = self.event('digit-verified-report')
        self.assertEqual([x['action']['index'] for x in survey['frame_transitions']], list(range(2775, 2779)))
        self.assertEqual(report['input']['index'], 2778)
        cells = [c for r in report['measurement']['rows'] for c in r['cells']]
        self.assertEqual(len(cells), 35)
        self.assertEqual(cells[6]['painted_value'], '62')
        self.assertEqual(cells[6]['original_whole_cell_ocr'], '82')
        self.assertEqual(sum(c['painted_value'] == '0/0' and not c['verified_numerals'] for c in cells), 6)
        self.assertNotIn('"mask"', json.dumps(self.doc['audit']['episodes']))
        self.assertTrue(survey['measurement']['same_original_world_after_return'])

    def test_crops_and_market_boundaries(self):
        crops = self.event('capital-bumper-crops-notice.measured-control')
        self.assertEqual(crops['acknowledgment']['index'], 2846)
        self.assertIsNone(crops['input'])
        self.assertEqual([r['year'] for r in self.doc['audit']['market_notice_chain']], list(range(3602, 3612)))
        expiry = self.event('capital-haze-expiry-and-bumper-crops')['measurement']['original_settlements']
        self.assertEqual([r['cities'][0]['raw_city_byte_292'] for r in expiry[-3:]], [1, 0, 10])
        self.assertEqual(expiry[-1]['cities'][0]['stored_intakes'], [53, 2, 3])
        bad = deepcopy(self.doc)
        notice = next(e for e in bad['audit']['ui_measurements'] if e['id'].endswith(':market'))
        notice['measurement']['native_market_before_ack']['all_faction_reserves']['player:2'] += 1
        with self.assertRaises(ValueError):
            trace.validate(bad)


class CropsPublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        source = RECOVERED_CROPS_SOURCE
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
                         (5_205_647, '71516e7a0aae212d4b7769a9c95481628de01d7132da156da9a8d8e430ef7d4a'))
        self.assertEqual((len(self.geometry), sha256(self.geometry).hexdigest()),
                         (106_552, '29755b81ff7ea802988ecad37f0a89e368438ef3f144718f364641e8731baf4e'))
        trace.validate(json.loads(self.raw))

    def test_satellite_counters_controls_and_native_guild_readbacks(self):
        expected = [([60, 539], [9, 528, 117, 549]), ([27, 375], [5, 366, 131, 387]),
                    ([260, 231], [140, 220, 423, 240]), ([636, 520], [513, 510, 759, 530])]
        for index, (point, bounds) in enumerate(expected, 2775):
            click = self.clicks[index]
            self.assertEqual((click['point'], self.related_region(click)['bounds']), (point, bounds))
            self.assertEqual('control_region_rgb_sha256' in click, index != 2778)
        counters = [row for row in self.regions.values() if row.get('role') == 'counter']
        self.assertEqual(len(counters), 35)
        self.assertEqual([row['value'] for row in counters if row['owner_slot'] == 2], ['57', '62', '57', '37/37', '35'])
        divider, = (row for row in self.regions.values() if row.get('role') == 'counter-numeral' and row['label'] == '/')
        self.assertEqual((divider['bounds'], divider['owner_slot'], divider['column']),
                         ([675, 175, 678, 184], 2, 'Orbital Defense Pod'))
        guild = [row for row in self.rows if row.get('installed_project') == 74]
        self.assertEqual([(r['point'], r['production_project'], r['production_minerals']) for r in guild],
                         [([1, 3], 162, 20228)] * 2)
        self.assertNotEqual(guild[0]['source_receipt_sha256'], guild[1]['source_receipt_sha256'])

    def test_crop_and_market_original_locations(self):
        crops = self.clicks[2846]
        self.assertEqual((crops['point'], self.related_region(crops)['bounds']), ([511, 432], [182, 422, 840, 442]))
        self.assertTrue(crops['control_region_rgb_sha256'])
        city = [row for row in self.rows if row['space'] == MAP_TILE and 'native_city_effect_byte' in row]
        self.assertEqual(len(city), 24)
        cap = [row for row in city if row['point'] == [0, 38]]
        self.assertEqual([row['native_city_effect_byte'] for row in cap[-3:]], [1, 0, 10])
        self.assertEqual([row['stored_intakes'] for row in cap[-3:]], [[40, 2, 2], [40, 2, 3], [53, 2, 3]])
        self.assertEqual([row['stored_intakes'] for row in city if row['point'] == [4, 38]], [[31, 2, 2]] * 12)
        markets = [row for row in self.clicks.values() if 'related_native_market' in row]
        self.assertEqual(len(markets), 10)
        self.assertTrue(self.clicks[2781]['control_region_rgb_sha256'])
        for click in markets:
            self.assertEqual(set(click['related_native_market']), {'prior', 'pending', 'following'})
            self.assertEqual(len({ref['source_receipt_sha256'] for ref in click['related_native_market'].values()}), 3)
