"""Focused original typed archive checks with opt-in owner fixtures."""

from collections import Counter
import json
import os
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1640_extract as trace
from state_trace.original_route_locations import (
    MAP_TILE, RECOVERED_MORGAN_ANTIMATTER_SOURCE, VIEWPORT_SPACE, recovered_save_campaign_locations,
)

PIN = (5333185, '58bbb819ffd77a1a07d83ae34741809543dd2a6f4ead07ceeb46cefa0ce1fd4a')
FIXTURES = ('CROSSFIRE_T1640_TYPED_DIR', 'CROSSFIRE_T1640_PRIOR')


class SourceChecks(unittest.TestCase):
    def test_calendar_and_census_boundaries(self):
        self.assertEqual(trace.YEARS, tuple(range(3731, 3742)))
        self.assertEqual(trace.CONFIG['journal'], (3975, 4072))
        self.assertEqual([trace.city_count(y) for y in trace.YEARS], [37] * 10 + [36])
        self.assertEqual([trace.actor_count(y) for y in trace.YEARS], [2048] * 10 + [1997])


@unittest.skipUnless(all(os.environ.get(key) for key in FIXTURES), 'Owner typed fixture paths are unset')
class TypedArchiveChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        typed, prior = (Path(os.environ[key]) for key in FIXTURES)
        with TemporaryDirectory() as work:
            results = []
            for scope in ('live', 'mirror'):
                output = trace.serialize(typed / f'{scope}-1640.json', prior)
                stored = Path(work) / f'{scope}.json'
                stored.write_bytes(output)
                reread = stored.read_bytes()
                if reread != output or (len(reread), sha256(reread).hexdigest()) != PIN:
                    raise AssertionError(f'{scope} stored archive pin differs')
                trace.validate(json.loads(reread))
                results.append(reread)
            if results[0] != results[1]:
                raise AssertionError('Normalized archive copies differ')
        cls.doc = json.loads(results[0])

    def episode(self, suffix):
        return next(e for e in self.doc['audit']['episodes'] if e['source_id'].endswith(suffix))

    def test_research_and_independent_market_to_riot_deltas(self):
        award = self.episode('award.native-and-unlock')
        choice = self.episode('surface.actual-route')
        self.assertEqual(award['input']['index'], 4058)
        self.assertEqual(choice['input']['index'], 4059)
        self.assertEqual(choice['paint'][0]['bounds'], [344, 143, 678, 651])
        measured = self.episode('selection-and-map-observation')['measurement']
        self.assertEqual(measured['observed_map_visibility_masks_unchanged_on_sites'], 1600)
        changes = measured['earlier_market_to_riot_exact_original_item_changes']
        self.assertEqual(len(changes), 524)
        self.assertTrue(all(r['items_before'] ^ r['items_pending'] == 2 for r in changes))

    def test_asteroid_site_and_dust(self):
        asteroid = self.doc['audit']['original_asteroid_supplement']
        self.assertEqual(asteroid['observed_site'], {'name': 'Morgan Antimatter', 'owner': 2,
                                                     'prior_slot': 4, 'tile': [4, 76]})
        phases = asteroid['index']['phases']
        self.assertEqual([p['city_count'] for p in phases], [37, 37, 36, 36])
        self.assertEqual([sum(p['actor_counts']) for p in phases], [2048, 2048, 1997, 1997])
        self.assertEqual(asteroid['index']['observed_only_dust_by_phase'], [0, None, 10, 10])
        self.assertEqual(len(asteroid['index']['original_source_members']), 29)
        self.assertEqual(asteroid['notice']['acknowledgment']['index'], 4065)
        self.assertIsNone(asteroid['notice']['input'])
        strike = self.episode('strike.measured-control')['measurement']
        self.assertEqual(len(strike['observed_changed_map_cells']), 599)
        self.assertEqual(len(strike['observed_changed_original_columns']), 6)

    def test_terminal_save_and_city_slots(self):
        audit = self.doc['audit']
        self.assertEqual(len(self.doc['original_journal']), 98)
        self.assertEqual(len(audit['ui_measurements']), 20)
        self.assertEqual((audit['save_game']['actual_original_confirm_action_index'],
                          audit['save_game']['byte_count'], audit['save_game']['number_of_preexisting_native_saves']),
                         (4072, 330648, 169))
        terminal = self.doc['worlds'][self.doc['route'][-1]['world']]
        self.assertEqual([(q['base_slot'], q['tile'], q['project'], q['minerals']) for q in terminal['queues'][-2:]],
                         [(34, [0, 38], 75, 0), (35, [4, 38], 75, 46)])

    def test_rejects_replaced_asteroid_pre_click_receipt(self):
        audit = self.doc['audit']
        asteroid = audit['original_asteroid_supplement']
        inputs = asteroid['adjacent_inputs'][:]
        inputs[1] = inputs[1] | {'actual_frame': inputs[0]['actual_frame']}
        updated = audit | {'original_asteroid_supplement': asteroid | {'adjacent_inputs': inputs}}
        with self.assertRaisesRegex(ValueError, 'asteroid supplement projection'):
            trace.validate(self.doc | {'audit': updated})


class PublishedLocations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        source = RECOVERED_MORGAN_ANTIMATTER_SOURCE
        cls.raw = (root / source).read_bytes()
        cls.doc = json.loads(cls.raw)
        cls.geometry = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
        cls.rows = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))

    def test_asset_free_published_archive_and_geometry(self):
        self.assertEqual((len(self.raw), sha256(self.raw).hexdigest()), PIN)
        self.assertEqual(sha256(self.geometry).hexdigest(),
                         '7403ca6fbf826f2ffe400f9215450fbb278ae3696c59611c8a72f703ff357f94')
        trace.validate(self.doc)

    def test_actual_viewport_inputs_keep_frame_and_region_provenance(self):
        points = {r['original_action_index']: r for r in self.rows
                  if (r['kind'], r['space']) == ('point', VIEWPORT_SPACE)}
        self.assertEqual(len(points), 54)
        self.assertEqual(sum('related_native_market' in r for r in points.values()), 10)
        self.assertTrue(all('related_control' in r or 'control_pointer' in r for r in points.values()))
        self.assertEqual([points[i]['point'] for i in (4058, 4059, 4065, 4072)],
                         [[512, 658], [511, 190], [511, 432], [437, 512]])
        supplementary = {i for i, r in points.items() if 'control_measurement_frame_sha256' in r
                         and 'control_pointer' not in r}
        self.assertEqual(supplementary, {3977, 3979, 3981, 4065})
        for i in supplementary:
            self.assertNotEqual(points[i]['control_viewport_sha256'], points[i]['viewport_sha256'])
            self.assertEqual(points[i]['control_measurement_frame_sha256'], points[i]['viewport_sha256'])
        choice, = [r for r in self.rows if r.get('native_id') == 51]
        self.assertEqual((choice['bounds'], choice['viewport_sha256']),
                         ([344, 143, 678, 651], points[4059]['viewport_sha256']))
        self.assertEqual(sum(r['kind'] == 'rectangle' for r in self.rows), 403)

    def test_native_tiles_and_city_coordinates_keep_their_sample_boundaries(self):
        native = [r for r in self.rows if r['space'] == MAP_TILE]
        affected = [r for r in native if r['label'] == 'Observed asteroid-adjacent tile change']
        item_changes = [r for r in native if 'changed_item_mask' in r]
        self.assertEqual(len({tuple(r['point']) for r in affected}), 599)
        self.assertEqual(Counter(k for r in affected for k in r['observed_native_changes']),
                         {'climate': 15, 'contour': 23, 'items': 569, 'landmarks': 43,
                          'occupant_slot': 8, 'territory_owner_slot': 101})
        self.assertEqual(len({tuple(r['point']) for r in item_changes}), 524)
        self.assertEqual({r['changed_item_mask'] for r in item_changes}, {2})
        self.assertTrue(all('previous_native_world_sha256' in r for r in affected + item_changes))
        city, = [r for r in native if r['label'] == 'Morgan Antimatter' and 'absent_at_checkpoint' in r]
        self.assertEqual((city['point'], city['actor']), ([4, 76], {'kind': 'base', 'owner_slot': 2, 'native_slot': 4}))
        sites = [r for r in native if r['label'] == 'Gaian city at the asteroid boundary']
        self.assertEqual([(r['point'], r['actor']['native_slot']) for r in sites],
                         [([0, 38], 35), ([4, 38], 36)] * 2 + [([0, 38], 34), ([4, 38], 35)] * 2)
        endpoint = [r for r in native if r['checkpoint'] == 'recovery:MY3741']
        units = [r for r in endpoint if r.get('actor', {}).get('kind') == 'unit']
        self.assertEqual(Counter(r['actor']['owner_slot'] for r in units), {1: 14, 2: 1983})
