"""Check the original TRACE960 low-reserve and facility observations without assets."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import t960_maintenance_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-t960-maintenance.json')


class Trace960MaintenanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_pinned_original_reload_and_repeat(self):
        reference = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['replay_source'], self.fixture['save'])
        for field in ('source_seal', 'market_reference_sha256'):
            self.assertEqual(reference[field], self.fixture[field])
        contract.validate(self.output, self.fixture)

    def test_prior_market_prefix_all_matches(self):
        self.assertEqual(len(self.output['frozen_market_prefix']), 13)
        self.assertTrue(all(row['identical'] for row in self.output['frozen_market_prefix']))

    def test_real_epidemic_preserves_raw_population_and_specialist_values(self):
        boundary, = (point for point in self.points.values() if point.get('notice_kind') == 'prometheus-epidemic')
        self.assertEqual((boundary['native_turn'], boundary['radius'], boundary['epidemic_city']['tile_xy']), (967, 6, [19, 5]))
        seen = [(p['tile_xy'], p['population'], p['specialists']) for p in boundary['specialist_anomalies']]
        self.assertEqual(seen, [([23, 1], 7, 8), ([19, 5], 6, 7), ([13, 1], 6, 8)])

    def test_original_riot_proceed_and_ok_are_separate_actions(self):
        notices = [p for p in self.points.values() if p.get('notice_kind') == 'gaian-riots']
        self.assertGreaterEqual(len(notices), 2)
        for before, after in zip(notices[::2], notices[1::2], strict=True):
            self.assertEqual(before['notice_focus'], 'zoom')
            self.assertEqual(after['notice_focus'], 'proceed')
            self.assertEqual(before['riot_city']['tile_xy'], [0, 38])
            self.assertEqual(before['pointer_input'], {'control': 'proceed', 'click_viewport_point': [510, 452]})
            self.assertEqual(after['pointer_input'], {'control': 'ok', 'click_viewport_point': [676, 482]})
            self.assertEqual(before['world_sha256'], after['world_sha256'])

    def test_zero_gaian_credits_and_facility_snapshot_repeat_through_turn_971(self):
        years = [self.points[f'MY{year}'] for year in range(3065, 3072)]
        self.assertEqual(len(self.points), 43)
        self.assertEqual([p['faction_credits']['player:1'] for p in years], [21, 14, 7, 0, 0, 0, 0])
        self.assertEqual([p['painted_gaian_credits'] for p in years[1:]], [14, 7, 0, 0, 0, 0])
        self.assertEqual([p['facility_maintenance']['player:1'] for p in years], [16] * 7)
        self.assertTrue(all(tuple(c['facilities'] for c in p['gaian_cities']) == contract.FLAT_FACILITIES
                            for p in self.points.values()))
        self.assertEqual([p['research'][0]['accumulated'] for p in years], [139, 148, 157, 166, 175, 184, 193])
        self.assertEqual(years[-1]['native_counts'], {'factions': 7, 'cities': 40, 'actors': 515, 'tiles': 1600})

    def test_ordinary_riot_and_market_notices_keep_separate_clocks(self):
        points = self.points
        arrivals = [p for p in points.values() if p.get('notice_kind') == 'gaian-riots']
        self.assertEqual([p['native_turn'] for p in arrivals[::2]], [967, 968, 969, 970, 971])
        self.assertTrue(all(p['facility_maintenance']['player:1'] == 0 for p in arrivals))
        self.assertEqual([points[f'MY{year}']['market_slots']['player:2']['deadline_turn']
                          for year in range(3067, 3072)], [984, 987, 988, 989, 989])
        self.assertEqual(points['MY3071']['market_slots']['player:2']['stake'], 1000)
        perihelion = points['notice-970-4']
        self.assertEqual((perihelion['notice_kind'], perihelion['native_turn'], perihelion['reported_years']),
                         ('hercules-perihelion', 970, 20))
        self.assertEqual(perihelion['pointer_input'], {'control': 'ok', 'click_viewport_point': [511, 432]})

    def test_location_index_includes_zero_credit_hud_and_named_riot_site(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        boundary = self.points['MY3068']
        self.assertEqual(boundary['painted_gaian_credits'], 0)
        self.assertEqual(contract.elements(boundary)['gaian-energy']['bounds'], [789, 743, 839, 754])
        self.assertTrue(any(row['checkpoint'] == 'MY3068' and row.get('viewport_size') == [1024, 768] and
                            row.get('bounds') == [789, 743, 839, 754] for row in index))
        self.assertTrue(any(row['checkpoint'] == 'notice-967-4' and row.get('point') == [0, 38] and
                            row['space'] == 'original-map-tile' for row in index))

    def test_click_and_original_facility_site_coordinates_resolve(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            path.symlink_to(OBSERVATION)
            rows = list(locations(directory, ('point', 'rectangle')))

        clicks = [row for row in rows if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        expected = [(point['id'], point['pointer_input']['click_viewport_point'])
                    for point in self.output['trace'] if 'pointer_input' in point]
        self.assertEqual(len(expected), 42)
        self.assertEqual([(row['checkpoint'], row['point']) for row in clicks], expected)
        by_pointer = {row['pointer']: row for row in rows}
        for entry in clicks:
            checkpoint = entry['checkpoint']
            point = self.points[checkpoint]
            control = contract.elements(point)[point['pointer_input']['control']]
            source = by_pointer[entry['control_pointer']]
            self.assertEqual((entry['control_id'], source['checkpoint'], source['bounds']),
                             (control['id'], checkpoint, control['bounds']))

        sites = [row for row in rows if '/city_facilities/' in row['pointer']]
        self.assertEqual(len(sites), 280)
        self.assertEqual([(row['checkpoint'], row['label'], row['point'], row['actor']) for row in sites], [
            (point['id'], city['name'], city['tile_xy'],
             {'kind': 'base', 'owner_slot': city['owner_slot'], 'native_slot': city['native_slot']})
            for point in self.output['trace'] for city in point.get('city_facilities', ())
        ])
        affected = [row for row in rows if row['checkpoint'] == 'notice-967-3'
                    and '/specialist_anomalies/' in row['pointer']]
        self.assertEqual([(row['point'], row['actor']['native_slot']) for row in affected],
                         [([23, 1], 14), ([19, 5], 20), ([13, 1], 27)])

    def test_fabricated_available_credit_is_rejected(self):
        output = deepcopy(self.output)
        next(p for p in output['trace'] if p['id'] == 'MY3068')['faction_credits']['player:1'] = 1
        with self.assertRaises(ProtocolError):
            contract.validate(output, self.fixture)


if __name__ == '__main__':
    unittest.main()
