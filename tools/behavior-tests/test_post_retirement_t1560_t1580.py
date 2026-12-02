"""Focused original typed archive checks with opt-in owner fixtures."""

import json
import os
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1560_t1580_extract as trace
from state_trace.original_route_locations import (
    MAP_TILE, RECOVERED_GAIAN_GROWTH_SOURCES, VIEWPORT_SPACE, recovered_save_campaign_locations,
)

PINS = {
    1560: (5175308, '4208306f624e566418cc1f179ba01812d265dbb1de1ebbbc98e0542973125d8b'),
    1570: (5153620, '0783232e3ab399643880c40f4bb49124dbd721e522c416cc09b92a083394b95a'),
    1580: (5176725, '6daac405d394a7c7413623c3926394e65182d1074ed7d8b3e4fbad68602f93cc'),
}
FIXTURES = ('CROSSFIRE_T1560_T1580_TYPED_DIR', 'CROSSFIRE_T1560_T1580_PRIOR')


class SourceChecks(unittest.TestCase):
    def test_calendar_and_pins_chain(self):
        for turn, first_year, last in ((1560, 3651, 3198), (1570, 3661, 3241), (1580, 3671, 3291)):
            self.assertEqual(trace.window_years(turn), tuple(range(first_year, first_year + 11)))
            self.assertEqual(trace.WINDOWS[turn]['journal'][1], last)
        self.assertEqual(trace.prior_hash(1570), PINS[1560][1])
        self.assertEqual(trace.prior_hash(1580), PINS[1570][1])
        self.assertEqual([trace.market_journal_year(y) for y in (3659, 3660, 3661, 3662)],
                         [3659, 3659, 3660, 3662])


@unittest.skipUnless(all(os.environ.get(key) for key in FIXTURES), 'Owner typed fixture paths are unset')
class TypedArchiveChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = {}
        typed, initial_prior = (Path(os.environ[key]) for key in FIXTURES)
        with TemporaryDirectory() as work:
            prior = {scope: initial_prior for scope in ('original', 'recovery')}
            for turn, pin in PINS.items():
                results = {}
                for scope in prior:
                    fixture = typed / f'wasmsmac-t{turn}-typed-{scope}-facts-dec02.json'
                    output = trace.serialize(fixture, prior[scope], turn)
                    stored = Path(work) / f'{turn}-{scope}.json'
                    stored.write_bytes(output)
                    results[scope] = stored.read_bytes()
                    if results[scope] != output or (len(output), sha256(output).hexdigest()) != pin:
                        raise AssertionError(f'T{turn} {scope} stored archive pin differs')
                    trace.validate(json.loads(results[scope]))
                    prior[scope] = stored
                if results['original'] != results['recovery']:
                    raise AssertionError(f'T{turn} independently chained outputs differ')
                cls.docs[turn] = json.loads(results['original'])

    def test_settlements_market_and_save(self):
        for turn, count, previous in ((1560, 47, 161), (1570, 43, 162), (1580, 50, 163)):
            doc = self.docs[turn]
            self.assertEqual(len(doc['route']), 11)
            self.assertEqual(len(doc['original_journal']), count)
            self.assertEqual(sum(r['action'] == 'turn-complete' for r in doc['original_journal']), 10)
            self.assertTrue(all(e['id'].endswith(':market') for e in doc['audit']['ui_measurements']))
            self.assertEqual(len(doc['audit']['ui_measurements']), 10)
            self.assertEqual(doc['audit']['save_game']['number_of_preexisting_native_saves'], previous)
            if turn != 1560:
                self.assertEqual(doc['route'][0], self.docs[turn - 10]['route'][-1])

    def test_city_growth_and_distinct_source_frames(self):
        for turn, year, pop, intake in ((1560, 3655, 9, 25), (1570, 3665, 10, 28), (1580, 3675, 11, 31)):
            growth = self.docs[turn]['audit']['growth_city_samples']
            cap, oak = growth[str(year)]['measurement']['original_gaian_cities']
            self.assertEqual((cap['native_city']['population'], cap['stored_intakes']), (pop, [intake, 2, 3]))
            self.assertEqual(oak['native_city']['population'], 6)
            self.assertNotIn('original_radius_tiles', cap)
        episodes = self.docs[1580]['audit']['episodes']
        for suffix, ordinal in (('authorization.measured-control', 3279), ('completion.measured-control', 3285)):
            project = next(e for e in episodes if e['source_id'].endswith(suffix))
            self.assertEqual(project['acknowledgment']['index'], ordinal)
            self.assertIsNone(project['input'])

    def test_rejects_growth_receipt_with_wrong_checkpoint(self):
        doc = self.docs[1580]
        audit = doc['audit']
        growth = audit['growth_city_samples']
        sample = growth['3681'] | {'measurement': growth['3681']['measurement'] | {'checkpoint_sha256': '0' * 64}}
        with self.assertRaisesRegex(ValueError, 'growth receipt'):
            trace.validate(doc | {'audit': audit | {'growth_city_samples': growth | {'3681': sample}}})


class GrowthPublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).parent
        cls.raw, cls.geometry, cls.rows = {}, {}, {}
        sources = {int(source.stem.rsplit('my', 1)[-1]) - 2101: source for source in RECOVERED_GAIAN_GROWTH_SOURCES}
        for turn in PINS:
            source = sources[turn]
            cls.raw[turn] = (root / source).read_bytes()
            cls.geometry[turn] = (root / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
            cls.rows[turn] = list(recovered_save_campaign_locations(root, ('point', 'rectangle'), source=source))

    def test_exact_published_original_and_independent_geometry(self):
        sidecars = {
            1560: (11_069, '82e141917e4cf7b7b4705466e0e00317b08644ae6a1b371ffecc692fb9f2b823'),
            1570: (8_345, 'bea04121fa79158388ea215362fbff4d23f92e1df242d66118cdb2f7fb5473ab'),
            1580: (14_844, '35385769351f520c4b0da070edaeefb2696cbf12dfe2c482652763a83b9fbf4b'),
        }
        for turn, raw in self.raw.items():
            self.assertEqual((len(raw), sha256(raw).hexdigest()), PINS[turn])
            geometry = self.geometry[turn]
            self.assertEqual((len(geometry), sha256(geometry).hexdigest()), sidecars[turn])
            trace.validate(json.loads(raw))

    def test_native_city_growth_and_all_market_source_links(self):
        boundaries = {1560: (8, 9, 66, 7, 22, 25), 1570: (9, 10, 70, 8, 25, 28),
                      1580: (10, 11, 80, 9, 28, 31)}
        for turn, rows in self.rows.items():
            cities = [r for r in rows if r['space'] == MAP_TILE and 'observed_city_population' in r]
            self.assertEqual(len(cities), 22)
            before, after = [r for r in cities if r['point'] == [0, 38]][3:5]
            self.assertEqual((before['observed_city_population'], after['observed_city_population'],
                              before['stored_nutrients'], after['stored_nutrients'],
                              before['stored_intakes'][0], after['stored_intakes'][0]), boundaries[turn])
            self.assertEqual([r['observed_city_population'] for r in cities if r['point'] == [4, 38]], [6] * 11)
            market = [r for r in rows if 'related_native_market' in r]
            self.assertEqual(len(market), 10)
            self.assertEqual(sum('control_region_rgb_sha256' in r for r in market), 7 if turn == 1580 else 8)

    def test_original_project_registry_orbital_and_psi_click_locations(self):
        orbital = [r for r in self.rows[1560] if r['space'] == MAP_TILE and '-orbital-build-' in r['checkpoint']]
        self.assertEqual([(r['point'], r['production_project']) for r in orbital], [([1, 53], -65), ([1, 53], -67)])
        rows = self.rows[1580]
        clicks = {r['original_action_index']: r for r in rows if r['space'] == VIEWPORT_SPACE and r['kind'] == 'point'}
        rectangles = {(r['source'], r['pointer']): r for r in rows if r['kind'] == 'rectangle'}
        for ix, point, bounds in ((3274, [512, 658], [252, 649, 772, 669]), (3275, [340, 190], [173, 143, 507, 651]),
                                  (3279, [511, 432], [182, 422, 840, 442]), (3285, [511, 498], [182, 488, 840, 508])):
            click = clicks[ix]
            control = click['related_control']
            self.assertEqual((click['point'], rectangles[control['source'], control['pointer']]['bounds']), (point, bounds))
            self.assertEqual('control_region_rgb_sha256' in click, ix in (3279, 3285))
        registry = [r for r in rows if r.get('project') == 86]
        self.assertEqual([(r['point'], r['project_location_slot'], r['production_project'], r['production_minerals'])
                          for r in registry], [([1, 3], -1, -86, 24297), ([1, 3], 0, -86, 24092), ([1, 3], 0, 131, 24092)])
