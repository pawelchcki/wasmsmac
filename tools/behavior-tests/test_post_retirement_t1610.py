"""Focused original typed archive checks with opt-in owner fixtures."""

import json
import os
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from state_trace import post_retirement_t1610_extract as trace
from state_trace.original_route_locations import (
    MAP_TILE, RECOVERED_SOLAR_STORM_SOURCE, VIEWPORT_SPACE, recovered_save_campaign_locations,
)

PIN = (5466155, '9974df5857fca482a0bf992d6e67c7771c3a280193fb3e51ff042f9bfd16306a')
FIXTURES = ('CROSSFIRE_T1610_TYPED_DIR', 'CROSSFIRE_T1610_PRIOR')


class SourceChecks(unittest.TestCase):
    def test_calendar_and_market_journal_clocks(self):
        self.assertEqual(trace.YEARS, tuple(range(3701, 3712)))
        self.assertEqual(trace.CONFIG['journal'], (3429, 3648))
        self.assertEqual([trace.market_journal_year(y) for y in range(3707, 3712)],
                         [3707, 3707, 3709, 3709, 3711])


@unittest.skipUnless(all(os.environ.get(key) for key in FIXTURES), 'Owner typed fixture paths are unset')
class TypedArchiveChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        typed, prior = (Path(os.environ[key]) for key in FIXTURES)
        with TemporaryDirectory() as work:
            results = []
            for scope in ('live', 'mirror'):
                output = trace.serialize(typed / f'{scope}-1610.json', prior)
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

    def test_storm_report_and_measured_build_inventory(self):
        storm = self.episode('major-solar-storm.measured-control')
        self.assertEqual(storm['acknowledgment']['index'], 3477)
        self.assertIsNone(storm['input'])
        survey = self.episode('digit-verified-report')['measurement']
        self.assertEqual(sum(len(r['cells']) for r in survey['rows']), 35)
        hive = survey['rows'][1]['cells']
        self.assertEqual((hive[0]['original_whole_cell_ocr'], hive[0]['painted_value']), ('80', '60'))
        self.assertTrue(all('mask' not in n for r in survey['rows'] for c in r['cells']
                            for n in c['verified_numerals']))
        builds = [e for e in self.doc['audit']['episodes'] if '-orbital-build-' in e['source_id']]
        self.assertEqual(len(builds), 68)
        self.assertEqual(len({e['acknowledgment']['index'] for e in builds}), 68)

    def test_research_market_and_save(self):
        audit = self.doc['audit']
        player = self.doc['worlds'][self.doc['route'][-1]['world']]['native']['players'][0]
        self.assertEqual((player['research_target'], player['research_accumulated']), (64, 30))
        self.assertEqual(self.episode('surface.actual-route')['input']['index'], 3516)
        self.assertEqual(len(self.doc['original_journal']), 220)
        self.assertEqual(len(audit['ui_measurements']), 20)
        self.assertEqual(audit['save_game']['actual_original_confirm_action_index'], 3648)
        self.assertEqual(audit['save_game']['number_of_preexisting_native_saves'], 166)

    def test_rejects_wrong_report_activation(self):
        journal = self.doc['original_journal'][:]
        offset = 3485 - trace.CONFIG['journal'][0]
        journal[offset] = journal[offset] | {'point': [637, 520]}
        inputs = [r for r in journal if r['action'] in ('click', 'turn-complete', 'key')]
        changed = self.doc | {'original_journal': journal, 'original_inputs': inputs}
        with self.assertRaisesRegex(ValueError, 'event activation'):
            trace.validate(changed)


class SolarStormPublishedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = Path(__file__).parent
        source = RECOVERED_SOLAR_STORM_SOURCE
        cls.raw = (directory / source).read_bytes()
        cls.geometry = (directory / source.with_name(f'{source.stem}-geometry.json')).read_bytes()
        cls.rows = list(recovered_save_campaign_locations(directory, ('point', 'rectangle'), source=source))

    def test_exact_published_original_and_independent_geometry(self):
        self.assertEqual((len(self.raw), sha256(self.raw).hexdigest()), PIN)
        self.assertEqual((len(self.geometry), sha256(self.geometry).hexdigest()),
                         (124208, '6dbce49e810a37d3bb16ae68207268bc050097730e3aa16a2ef83a94f1ba2d51'))
        trace.validate(json.loads(self.raw))

    def test_original_storm_report_research_and_orbital_action_locations(self):
        rectangles = {(r['source'], r['pointer']): r for r in self.rows if r['kind'] == 'rectangle'}
        clicks = {r['original_action_index']: r for r in self.rows if r['kind'] == 'point' and r['space'] == VIEWPORT_SPACE}
        self.assertEqual(len(clicks), 117)
        self.assertEqual(sum('related_native_market' in r for r in clicks.values()), 10)
        related = {3477: [511, 432], 3482: [60, 539], 3483: [27, 375], 3484: [260, 231],
                   3485: [636, 520], 3515: [512, 658], 3516: [190, 205], 3592: [511, 432], 3648: [437, 512]}
        for index, point in related.items():
            action = clicks[index]
            self.assertEqual(action['point'], point)
            control = action.get('related_control') or {'source': action['source'], 'pointer': action['control_pointer']}
            left, top, right, bottom = rectangles[control['source'], control['pointer']]['bounds']
            x, y = point
            self.assertTrue(left <= x < right and top <= y < bottom)
        self.assertEqual({i for i in related if 'control_region_rgb_sha256' in clicks[i]},
                         {3477, 3482, 3483, 3484, 3592, 3648})
        forecast = [r for r in self.rows if r['pointer'].startswith('/original_hercules_forecast/') and r['kind'] == 'rectangle']
        self.assertEqual(len(forecast), 5)
        self.assertTrue(all(r['original_action_index'] == 3592 and r['native_turn'] == 1610 for r in forecast))
        self.assertEqual(json.loads(self.geometry)['original_hercules_forecast']['expected_native_activity_years'], 20)
        cells = [r for r in self.rows if r.get('role') == 'counter']
        self.assertEqual(len(cells), 35)
        self.assertEqual([r['value'] for r in cells if r['owner_slot'] == 2], ['60', '62', '0', '0/0', '35'])
        self.assertTrue(any(r.get('role') == 'counter-numeral' and r.get('owner_slot') == 2 for r in self.rows))
        builds = [r for r in self.rows if r['kind'] == 'point' and r['space'] == MAP_TILE and '-orbital-build-' in r['checkpoint']]
        self.assertEqual(len(builds), 68)
        self.assertTrue(all(r['actor']['owner_slot'] == 2 and r['original_action_index'] in clicks for r in builds))

    def test_same_year_pholus_site_and_temporary_city_energy(self):
        sites = [r for r in self.rows if r.get('project') == 86]
        self.assertEqual([(r['checkpoint'], r['point'], r['project_location_slot'], r['production_minerals']) for r in sites],
                         [('satellite-report', [1, 3], 0, 25657), ('satellite-return-map', [1, 3], 0, 25657)])
        self.assertNotEqual(sites[0]['source_receipt_sha256'], sites[1]['source_receipt_sha256'])
        cities = [r for r in self.rows if 'stored_intakes' in r and r.get('native_turn') in range(1607, 1612)]
        self.assertEqual([r['stored_intakes'][-1] for r in cities], [3, 2, 3, 2, 9, 6, 3, 2, 3, 2])

    def test_turn_complete_and_secondary_original_glyph_positions(self):
        rectangles = {(r['source'], r['pointer']): r for r in self.rows if r['kind'] == 'rectangle'}
        turns = [r for r in self.rows if r['kind'] == 'point' and r['label'] == 'Turn Complete']
        self.assertEqual(len(turns), 10)
        for turn in turns:
            link = turn['related_control']
            rectangle = rectangles[link['source'], link['pointer']]
            self.assertEqual(rectangle['role'], 'button-label')
            self.assertEqual(turn['viewport_sha256'], rectangle['viewport_sha256'])
            left, top, right, bottom = rectangle['bounds']
            x, y = turn['point']
            self.assertTrue(left <= x < right and top <= y < bottom)
        self.assertEqual(sum(r.get('role') == 'control-word' for r in self.rows), 20)
        glyphs = [r for r in self.rows if r.get('role') in ('control-label', 'heading', 'option-label')]
        self.assertEqual([r['original_action_index'] for r in glyphs], [3477, 3515] + [3485] * 4 + [3516] * 4)
