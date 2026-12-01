"""Asset-free verification for the original TRACE800 Farm and second Formers."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import gaian_restore_farm_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-gaian-restore-farm-replay.json')


class GaianRestoreFarmReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_fresh_original_load_and_source_seals(self):
        reference = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['replay_source'], self.fixture['save'])
        self.assertEqual(reference['primary_seals'], self.fixture['primary_seals'])
        self.assertEqual(reference['primary_cycle'], self.fixture['primary_cycle'])
        contract.validate(self.output, self.fixture)

    def test_original_cultivate_farm_choice_and_work(self):
        menu = self.points['terraform-menu']
        farm, = (element for element in menu['locations']['elements'] if element['id'] == 'terrain-0')
        self.assertEqual((farm['label'], farm['bounds'], farm['enabled']),
                         ('CULTIVATE FARM (4 TURNS)', [140, 1, 491, 21], True))
        self.assertEqual(menu['pointer_input'], {'control': 'terrain-0', 'click_viewport_point': [315, 11]})
        work = [self.points[key]['actor'] for key in ('assigned', 'MY2902', 'MY2903', 'MY2904')]
        self.assertEqual([(actor['order'], actor['work'], actor['movement_spent']) for actor in work],
                         [(4, 2, 6), (4, 4, 6), (4, 6, 6), (0, 0, 6)])
        self.assertTrue(all(actor['tile_xy'] == [0, 32] for actor in work))

    def test_second_production_home_and_guarded_hold(self):
        start, birth, held = (self.points[key] for key in ('MY2901', 'MY2902', 'second-former-held'))
        self.assertEqual([point['home_queue']['minerals'] for point in (start, birth, held)], [30, 0, 0])
        self.assertEqual([(row['native_slot'], row['tile_xy'], row['home_base_slot']) for row in birth['formers']],
                         [(136, [0, 32], 44), (155, [0, 38], 44)])
        self.assertEqual(birth['selection'], {'mode': 1, 'selected_native_slot': 155})
        self.assertEqual(birth['hold_command'], {'key': 'h', 'actor': 155, 'tile_xy': [0, 38]})
        self.assertEqual(held['selection'], {'mode': 0, 'selected_native_slot': -1})
        self.assertEqual(held['formers'], [birth['formers'][0], {**birth['formers'][1], 'order': 2}])
        self.assertEqual(birth['formers'], birth['uninterrupted_formers'])

    def test_whole_restored_target_matches_before_plant_and_primary(self):
        assigned, final = (self.points[key] for key in ('assigned', 'MY2904'))
        before, after = map(contract.target_row, (assigned, final))
        self.assertEqual((before['items'], after['items']), (0x20100402, 0x20108402))
        self.assertEqual({**before, 'items': after['items']}, after)
        self.assertTrue(final['whole_target_matches_pre_plant_farm'])
        self.assertEqual(after, final['uninterrupted_target'])
        self.assertEqual(final['formers'], final['uninterrupted_formers'])
        self.assertNotIn('pointer_input', final)

    def test_wrong_sibling_home_or_changed_complete_row_is_rejected(self):
        wrong = deepcopy(self.output)
        wrong['trace'][4]['formers'][1]['home_base_slot'] = 45
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][-1]['route_tiles'][-1]['contour'] = 65
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_original_location_index_includes_farm_choice_birth_and_completion(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        farm, = (row for row in index if row['checkpoint'] == 'MY2904' and row.get('label') == 'FARM')
        self.assertEqual(farm['bounds'], [147, 667, 174, 676])
        self.assertEqual(farm['viewport_size'], [1024, 768])
        for checkpoint, xy in (('terraform-menu', [315, 11]), ('MY2902', [0, 38]),
                               ('second-former-held', [890, 584]), ('MY2904', [0, 32])):
            self.assertTrue(any(row['checkpoint'] == checkpoint and row.get('point') == xy for row in index))


if __name__ == '__main__':
    unittest.main()
