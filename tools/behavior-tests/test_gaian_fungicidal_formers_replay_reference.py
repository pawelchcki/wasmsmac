"""Asset-free verification for the original TRACE780 Formers production and notice."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import gaian_fungicidal_formers_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-gaian-fungicidal-formers-replay.json')


class GaianFungicidalFormersReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_fresh_original_load_and_source_seal(self):
        reference = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['replay_source'], self.fixture['save'])
        self.assertEqual(reference['primary_seal'], self.fixture['primary_seal'])
        contract.validate(self.output, self.fixture)

    def test_original_q70_stocks_and_birth_at_children_of_earth(self):
        trace = self.output['trace']
        self.assertEqual([point['origin_queue']['minerals'] for point in trace], [22, 24, 26, 28, 30, 0, 0, 2, 2])
        self.assertTrue(all(point['origin_queue']['project'] == 70 for point in trace))
        self.assertTrue(all(not point['formers'] for point in trace[:5]))
        born = self.points['MY2886']
        actor, = born['formers']
        self.assertEqual((actor['design_id'], actor['owner_slot'], actor['home_base_slot'], actor['tile_xy']),
                         (70, 1, 44, [0, 38]))
        self.assertEqual((actor['native_slot'], born['uninterrupted_birth_actor']['native_slot']), (142, 141))
        for key in ('design_id', 'owner_slot', 'home_base_slot', 'tile_xy', 'order', 'movement_spent'):
            self.assertEqual(actor[key], born['uninterrupted_birth_actor'][key])
        self.assertEqual(born['hold_command'], {'key': 'h', 'actor': actor, 'new_order': 2})
        self.assertEqual(self.points['MY2887']['formers'], [{**actor, 'order': 2}])
        elements = {item['id']: item for item in born['locations']['elements']}
        self.assertEqual(elements['design-name-line-1']['bounds'], [22, 642, 117, 653])
        self.assertEqual(elements['home-base']['bounds'], [15, 684, 105, 693])
        self.assertEqual((elements['moves']['label'], elements['moves']['bounds']), ('MOVES: 2', [15, 698, 61, 707]))

    def test_original_first_epidemic_notice_and_acknowledgment(self):
        born, pending, after = (self.points[key] for key in ('MY2886', 'epidemic-notice', 'after-epidemic'))
        self.assertEqual([(point['native_turn'], point['modal']) for point in (born, pending, after)],
                         [(786, 0), (787, 1), (787, 0)])
        self.assertEqual(pending['epidemic_origin'], {'native_slot': 39, 'owner_slot': 2, 'name': 'Great Clustering',
                                                     'tile_xy': [33, 13], 'population': 2})
        self.assertEqual(pending['painted_radius_squares'], 2)
        self.assertEqual(pending['acknowledgment']['click_viewport_point'], [511, 432])
        elements = {item['id']: item for item in pending['locations']['elements']}
        self.assertEqual(elements['message-line-2']['bounds'], [389, 313, 839, 328])
        self.assertEqual(elements['ok']['bounds'], [182, 422, 840, 442])
        self.assertEqual(self.output['end'], 'epidemic')
        self.assertNotIn('MY2888', self.points)

    def test_all_city_sites_and_two_population_changes_match_uninterrupted(self):
        before, pending, after = (self.points[key] for key in ('MY2886', 'epidemic-notice', 'after-epidemic'))
        old, now = map(contract.cities, (before, pending))
        self.assertEqual(len(old), 46)
        self.assertEqual({slot: (old[slot]['population'], now[slot]['population']) for slot in old
                          if old[slot]['population'] != now[slot]['population']}, {29: (4, 2), 39: (4, 2)})
        self.assertEqual(now, contract.cities(after))
        for point in (p for p in self.points.values() if 'uninterrupted_focus' in p):
            self.assertTrue(point['uninterrupted_focus']['same_city_sites'])
            self.assertEqual(point['uninterrupted_focus']['different_population_slots'], [])
            self.assertEqual(point['origin_queue'], point['uninterrupted_focus']['queue'])

    def test_wrong_birth_home_or_epidemic_radius_is_rejected(self):
        wrong = deepcopy(self.output)
        wrong['trace'][5]['formers'][0]['home_base_slot'] = 45
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][6]['painted_radius_squares'] = 3
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_name_and_notice_interaction_locations_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        hud, = (row for row in index if row['checkpoint'] == 'MY2886' and row.get('label') == 'FUNGICIDAL FUSION')
        self.assertEqual(hud['bounds'], [22, 642, 117, 653])
        self.assertEqual(hud['viewport_size'], [1024, 768])
        for checkpoint, xy in (('epidemic-notice', [511, 432]), ('MY2886', [890, 584]),
                               ('MY2886', [0, 38]), ('MY2887', [33, 13])):
            self.assertTrue(any(row['checkpoint'] == checkpoint and row.get('point') == xy for row in index))


if __name__ == '__main__':
    unittest.main()
