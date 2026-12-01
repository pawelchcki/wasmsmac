"""Asset-free checks for the original BR636 Chiron Preserve founding."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import chiron_preserve_founding_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-chiron-preserve-founding.json')


class ChironPreserveFoundingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_pinned_original_two_fresh_br636_loads(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['primary_seal'], self.fixture['primary_seal'])
        contract.validate(self.output, self.fixture)

    def test_only_the_original_selected_colony_pod_opens_naming(self):
        loaded, naming = (self.points[key] for key in ('loaded', 'naming'))
        for point in (loaded, naming):
            self.assertEqual(point['selection'], {'mode': 1, 'selected_native_slot': 139})
            self.assertEqual(point['selected'], {'native_slot': 139, 'owner_slot': 1, 'design_id': 0, 'name': 'Colony Pod',
                                                 'home_base_slot': -1, 'order': 0, 'tile_xy': [5, 29]})
            self.assertEqual(point['camera']['target_tile_xy'], [5, 29])
            self.assertIsNone(point['city'])
        self.assertEqual(loaded['input'], {'key': 'b', 'actor': 139})
        self.assertEqual(naming['suggested_name'], 'CHIRON PRESERVE')

    def test_original_name_control_and_actual_founding_alert(self):
        name, notice = (self.points[key] for key in ('naming', 'founded-notice'))
        self.assertEqual(name['input'], {'control': 'ok', 'click_viewport_point': [390, 344]})
        self.assertEqual(notice['input'], {'control': 'ok', 'click_viewport_point': [511, 432]})
        painted = {item['id']: item for item in name['locations']['elements']}
        self.assertEqual(painted['edit']['bounds'], [323, 294, 431, 314])
        self.assertEqual(painted['ok']['bounds'], [271, 334, 508, 354])
        log = {item['id']: item for item in notice['locations']['elements']}
        self.assertEqual(log['notice']['label'], 'CHIRON PRESERVE FOUNDED IN 2737.')
        self.assertEqual(log['ok']['bounds'], [182, 422, 840, 442])

    def test_founder_is_consumed_and_native_city_persists(self):
        original, final = (self.points[key] for key in ('loaded', 'map-return'))
        self.assertEqual({row['native_slot'] for row in original['gaian_units']} -
                         {row['native_slot'] for row in final['gaian_units']}, {139})
        self.assertEqual(len(final['gaian_units']), 8)
        self.assertEqual({unit['home_base_slot'] for unit in final['gaian_units']}, {-1})
        expected = {'native_slot': 45, 'owner_slot': 1, 'tile_xy': [5, 29], 'name': 'Chiron Preserve',
                    'population': 5, 'workers': 3, 'specialists': 2, 'worked_mask': 15, 'doctor_codes': [1, 1],
                    'project': 65, 'waiting': [], 'minerals': 0, 'nutrients': 0}
        for phase in ('founded-notice', 'city-open', 'map-return'):
            self.assertEqual(self.points[phase]['city'], expected)
        self.assertEqual(final['selection'], {'mode': 0, 'selected_native_slot': -1})

    def test_wrong_city_or_missing_founder_is_rejected(self):
        wrong = deepcopy(self.output)
        wrong['trace'][-1]['city']['tile_xy'] = [7, 29]
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        missing = deepcopy(self.output)
        missing['trace'][-4]['selected'] = None
        with self.assertRaises(ProtocolError):
            contract.validate(missing, self.fixture)

    def test_location_index_includes_measured_map_name_and_native_city(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        label, = (row for row in index if row['checkpoint'] == 'map-return' and row['label'] == 'Chiron Preserve'
                  and row.get('bounds') == [485, 331, 572, 340])
        self.assertEqual(label['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'map-return' and row.get('point') == [5, 29]
                            and row['space'] == 'original-map-tile' for row in index))


if __name__ == '__main__':
    unittest.main()
