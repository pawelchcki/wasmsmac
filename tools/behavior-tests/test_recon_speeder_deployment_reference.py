"""Asset-free verification for the original TRACE710 Recon Speeder deployment."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import recon_speeder_deployment_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-recon-speeder-deployment.json')


class ReconSpeederDeploymentTests(unittest.TestCase):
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
        contract.validate(self.output, self.fixture)

    def test_native_city_context_acts_on_one_original_unit(self):
        loaded, context, active = (self.points[key] for key in ('loaded', 'context', 'activated'))
        self.assertEqual(loaded['camera']['target_tile_xy'], [4, 38])
        self.assertEqual(loaded['map_input'], {'target_tile_xy': [4, 38], 'right_click_viewport_point': [528, 312]})
        row, = (element for element in context['locations']['elements'] if element['id'] == 'activate-unit-here')
        self.assertEqual((row['label'], row['bounds']), ('ACTIVATE UNIT HERE', [529, 333, 782, 353]))
        self.assertEqual(context['input'], {'control': 'activate-unit-here', 'click_viewport_point': [620, 343]})
        self.assertEqual(active['selection'], {'mode': 1, 'selected_native_slot': 94})
        self.assertEqual(active['input'], {'key': 'KP_Right', 'actor': 94})
        self.assertEqual([point['actor']['order'] for point in (loaded, context, active)], [2, 2, 0])

    def test_original_movement_and_readable_unit_hud(self):
        east = self.points['east']
        state = east['actor']
        self.assertEqual(east['selection'], {'mode': 1, 'selected_native_slot': 94})
        self.assertEqual((state['tile_xy'], state['home_base_slot'], state['order'], state['movement_spent']), ([6, 38], 46, 0, 3))
        self.assertEqual((east['design']['slot'], east['design']['name'], east['design']['reactor']), (64, 'Recon Speeder', 2))
        elements = {item['id']: item for item in east['locations']['elements']}
        self.assertEqual((elements['unit-name']['label'], elements['unit-name']['bounds']), ('RECON SPEEDER', [29, 642, 115, 653]))
        self.assertEqual((elements['unit-moves']['label'], elements['unit-moves']['bounds']), ('MOVES: 1', [15, 698, 61, 707]))
        self.assertEqual(elements['unit-home']['label'], 'RESPLENDENT OAK')
        self.assertEqual(elements['unit-orders']['label'], 'NO ORDERS')
        self.assertEqual(elements['unit-morale']['label'], 'VERY GREEN (+)')

    def test_market_and_city_queue_are_read_across_the_same_year(self):
        for point in self.points.values():
            self.assertEqual(point['market']['faction_slots']['player:2'], {'deadline_turn': 726, 'stake': 1000})
            self.assertEqual((point['faction_credits']['player:1'], point['faction_credits']['player:2']), (368, 478))
            self.assertEqual((point['origin_city']['project'], point['origin_city']['project_name'], point['origin_city']['minerals']),
                             (-3, 'Recycling Tanks', 4))
        self.assertEqual(self.output['changed_fields'], {'native_units': [94], 'native_bases': [], 'terrain_tiles': [[4, 38], [6, 38]]})
        loaded, east = (self.points[key] for key in ('loaded', 'east'))
        self.assertEqual([(point['route_tiles'][2]['territory_owner_slot'], point['route_tiles'][2]['occupant_slot'])
                          for point in (loaded, east)], [(1, 7), (1, 1)])

    def test_wrong_home_or_market_mutation_is_rejected(self):
        wrong = deepcopy(self.output)
        wrong['trace'][3]['actor']['home_base_slot'] = 45
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][3]['market']['faction_slots']['player:2']['stake'] = 0
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_location_index_includes_city_unit_hud_and_map_input(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        moves, = (row for row in index if row['checkpoint'] == 'east' and row.get('label') == 'MOVES: 1')
        self.assertEqual(moves['bounds'], [15, 698, 61, 707])
        self.assertEqual(moves['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'loaded' and row.get('point') == [528, 312] for row in index))
        self.assertTrue(any(row['checkpoint'] == 'east' and row.get('point') == [6, 38] for row in index))


if __name__ == '__main__':
    unittest.main()
