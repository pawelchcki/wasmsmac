"""Asset-free verification for the original TRACE690 late notice sequence."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import hive_hunter_seeker_communications_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-hive-hunter-seeker-communications.json')


class HiveHunterSeekerCommunicationsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_fresh_original_load_source_and_route(self):
        metadata = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['primary_seal'], self.fixture['primary_seal'])
        self.assertEqual(sum('turn_input' in point for point in self.points.values()), 10)
        contract.validate(self.output, self.fixture)

    def test_actual_prometheus_notice_and_house_of_martyrs_population(self):
        before, notice, after = (self.points[key] for key in ('MY2791', 'prometheus-house-of-martyrs', 'MY2792'))
        self.assertEqual([(point['native_turn'], point['modal']) for point in (before, notice, after)], [(691, 0), (692, 1), (692, 0)])
        towns = [contract.cities(point)['House of Martyrs'] for point in (before, notice, after)]
        self.assertTrue(all((row['native_slot'], row['owner_slot'], row['tile_xy']) == (7, 2, [14, 24]) for row in towns))
        self.assertEqual([row['population'] for row in towns], [10, 5, 5])
        self.assertEqual(notice['acknowledgment'], {'control': 'ok', 'click_viewport_point': [511, 432]})

    def test_outbreak_projection_scopes_native_city_fields(self):
        expected = {'name', 'native_slot', 'owner_slot', 'tile_xy', 'population', 'workers'}
        for point in self.points.values():
            parts = contract.cities(point)
            self.assertEqual(set(parts['House of Martyrs']), expected)
            self.assertIn('project', parts['Proletarian Knot'])
            self.assertIn('project', parts['Morgan Antimatter'])

    def test_project_installation_and_peacekeeper_removal_share_pending_turn(self):
        before, built, removed, after = (self.points[key] for key in ('MY2794', 'hunter-seeker-built', 'peacekeepers-eliminated', 'MY2795'))
        self.assertEqual([point['native_turn'] for point in (before, built, removed, after)], [694, 694, 694, 695])
        self.assertEqual([point['project_location_slot'] for point in (before, built, removed, after)], [-1, 9, 9, 9])
        projects = [contract.cities(point)['Proletarian Knot'] for point in (before, built, removed, after)]
        self.assertEqual([(row['project'], row['minerals']) for row in projects], [(-85, 297), (-85, 9), (171, 9), (171, 9)])
        self.assertEqual([point['factions'][6]['alive'] for point in (before, built, removed, after)], [True, True, False, False])
        self.assertEqual([(point['factions'][6]['city_count'], point['factions'][6]['unit_count'])
                          for point in (built, removed, after)], [(1, 1), (0, 0), (0, 0)])
        before_base = contract.cities(built)['Morgan Antimatter']
        after_base = contract.cities(removed)['Morgan Antimatter']
        self.assertEqual((before_base['owner_slot'], before_base['population'], before_base['project'], before_base['minerals']),
                         (7, 12, -11, 64))
        self.assertEqual((after_base['owner_slot'], after_base['population'], after_base['project'], after_base['minerals']),
                         (2, 11, 171, 0))
        self.assertEqual(built['rival_site_units'], [])
        self.assertEqual([(u['owner_slot'], u['design_id']) for u in removed['rival_site_units']], [(2, 137)])

    def test_communications_notice_and_settled_rival_site(self):
        notice, final = (self.points[key] for key in ('communications-restored', 'MY2801'))
        self.assertEqual([(point['native_turn'], point['modal']) for point in (notice, final)], [(701, 1), (701, 0)])
        self.assertEqual(notice['acknowledgment'], {'control': 'ok', 'click_viewport_point': [511, 432]})
        self.assertEqual(final['project_location_slot'], 9)
        base = contract.cities(final)['Morgan Antimatter']
        self.assertEqual((base['tile_xy'], base['owner_slot'], base['population'], base['project'], base['minerals']),
                         ([4, 76], 2, 7, -6, 31))
        self.assertEqual((final['rival_site_tile']['territory_owner_slot'], final['rival_site_tile']['occupant_slot']),
                         (2, 2))
        self.assertEqual([(u['owner_slot'], u['design_id'], u['name']) for u in final['rival_site_units']],
                         [(2, 137, 'Tachyon Artillery')])

    def test_wrong_project_or_elimination_clock_is_rejected(self):
        wrong = deepcopy(self.output)
        next(point for point in wrong['trace'] if point['id'] == 'hunter-seeker-built')['project_location_slot'] = -1
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        next(point for point in wrong['trace'] if point['id'] == 'peacekeepers-eliminated')['native_turn'] = 695
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_location_index_includes_native_city_and_measured_acknowledgment(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for key, box in (('hunter-seeker-built', [182, 488, 840, 508]), ('communications-restored', [182, 422, 840, 442])):
            row, = (element for element in index if element['checkpoint'] == key and element.get('bounds') == box)
            self.assertEqual(row['label'], 'OK')
            self.assertEqual(row['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'communications-restored' and row.get('point') == [511, 432] for row in index))
        self.assertTrue(any(row['checkpoint'] == 'MY2801' and row.get('point') == [4, 76] for row in index))


if __name__ == '__main__':
    unittest.main()
