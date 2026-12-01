"""Asset-free verification for the original TRACE710 Heat Wave."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import children_of_earth_heat_wave_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-children-of-earth-heat-wave.json')


class ChildrenOfEarthHeatWaveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_fresh_original_source_and_route(self):
        reference = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['replay_source'], self.fixture['save'])
        self.assertEqual(reference['primary_seal'], self.fixture['primary_seal'])
        contract.validate(self.output, self.fixture)

    def test_native_speeder_remains_held_on_east_tile(self):
        deployed, held = (self.points[key] for key in ('deployed', 'held'))
        self.assertEqual(deployed['selection'], {'mode': 1, 'selected_native_slot': 94})
        self.assertEqual(held['selection'], {'mode': 0, 'selected_native_slot': -1})
        self.assertEqual([deployed['speeder']['order'], held['speeder']['order']], [0, 2])
        for point in self.output['trace'][2:]:
            actor = point['speeder']
            self.assertEqual((actor['design_id'], actor['home_base_slot'], actor['order'], actor['movement_spent']),
                             (64, 46, 2, 0))
            self.assertEqual(actor['tile_xy'], [6, 38])
            self.assertEqual(point['camera']['target_tile_xy'], [4, 38])

    def test_real_notice_and_first_modal_free_native_reads(self):
        before, pending, after_ack, settled = (self.points[key] for key in (
            'MY2815', 'heat-wave-notice', 'heat-wave-after-ack', 'MY2816'))
        self.assertEqual([(point['native_turn'], point['modal'], point['flare_word']) for point in
                          (before, pending, after_ack, settled)],
                         [(715, 0, 0), (716, 1, 0), (716, 0, 0), (716, 0, 0)])
        elements = {item['id']: item for item in pending['locations']['elements']}
        self.assertEqual(elements['title']['label'], 'CHIEF PLANETOLOGIST')
        self.assertEqual(elements['message']['bounds'], [389, 293, 827, 308])
        self.assertEqual((elements['duration']['label'], elements['duration']['bounds']),
                         ('NEXT 10 YEARS!', [389, 313, 484, 328]))
        self.assertEqual(elements['ok']['bounds'], [182, 422, 840, 442])
        self.assertEqual(pending['acknowledgment']['click_viewport_point'], [511, 432])
        self.assertEqual(after_ack['locations'], settled['locations'])

    def test_local_city_intake_and_uninterrupted_comparison(self):
        ids = ('MY2815', 'heat-wave-notice', 'heat-wave-after-ack', 'MY2816')
        city_rows = [contract.cities(self.points[key]) for key in ids]
        self.assertEqual([rows[45]['energy'] for rows in city_rows], [3, 3, 9, 9])
        self.assertEqual([rows[46]['energy'] for rows in city_rows], [1, 1, 1, 1])
        self.assertEqual((city_rows[3][45]['owner_slot'], city_rows[3][45]['tile_xy']), (1, [0, 38]))
        self.assertEqual((city_rows[3][46]['owner_slot'], city_rows[3][46]['tile_xy']), (1, [4, 38]))
        self.assertEqual(len(city_rows[1]), 47)
        self.assertEqual([slot for slot in city_rows[1] if city_rows[1][slot] != city_rows[3][slot]], [45])
        self.assertEqual(city_rows[2], city_rows[3])
        for key in ('heat-wave-notice', 'MY2816'):
            self.assertEqual(self.points[key]['uninterrupted_intake'],
                             {'flare_word': 0, 'same_city_sites': True, 'different_city_slots': [1]})
        self.assertNotIn('uninterrupted_intake', self.points['heat-wave-after-ack'])

    def test_wrong_modal_or_global_flare_is_rejected(self):
        wrong = deepcopy(self.output)
        wrong['trace'][6]['modal'] = 0
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][7]['flare_word'] = 1
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_location_index_includes_notice_ack_world_tile_and_turn_input(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        button, = (row for row in index if row['checkpoint'] == 'heat-wave-notice'
                   and row.get('label') == 'OK' and row.get('bounds', [None])[0] == 182)
        self.assertEqual(button['bounds'], [182, 422, 840, 442])
        self.assertEqual(button['viewport_size'], [1024, 768])
        for checkpoint, xy in (('heat-wave-notice', [511, 432]), ('MY2815', [890, 584]),
                               ('MY2816', [6, 38]), ('MY2816', [0, 38])):
            self.assertTrue(any(row['checkpoint'] == checkpoint and row.get('point') == xy for row in index))


if __name__ == '__main__':
    unittest.main()
