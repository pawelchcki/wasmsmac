"""Asset-free verification for the original TRACE650 Perimeter Defense replay."""

from collections import Counter
from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import children_of_earth_perimeter_defense_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-children-of-earth-perimeter-defense.json')


class ChildrenOfEarthPerimeterDefenseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_fresh_original_source_and_route(self):
        metadata = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['primary_seal'], self.fixture['primary_seal'])
        contract.validate(self.output, self.fixture)

    def test_stack_chooser_and_confirmed_pod(self):
        activate = self.points['activate']
        self.assertEqual(activate['input'], {'click_viewport_point': [240, 456], 'target_tile_xy': [0, 38]})
        self.assertEqual(activate['camera']['target_tile_xy'], [6, 32])
        chooser = self.points['pod-highlight']
        rows = [item for item in chooser['locations']['elements'] if item['role'] == 'option']
        self.assertEqual(len(rows), 9)
        self.assertEqual([row['id'] for row in rows if row['selected']], ['row-0'])
        self.assertEqual(rows[0]['label'], 'VERY GREEN COLONY POD')
        self.assertEqual(chooser['input'], {'control': 'ok', 'click_viewport_point': [359, 589]})
        self.assertEqual(self.points['pod-active']['selection'], {'mode': 1, 'selected_native_slot': 133})
        self.assertEqual(self.points['pod-active']['input'], {'key': 'b', 'actor': 133})

    def test_founding_consumes_one_pod_and_compacts_its_original_slot(self):
        name, founded = (self.points[key] for key in ('name', 'founded'))
        self.assertEqual(name['suggested_name'], 'CHILDREN OF EARTH')
        state = founded['city']
        self.assertEqual({key: state[key] for key in self.fixture['city']}, self.fixture['city'])
        self.assertEqual((state['population'], state['workers'], state['doctor_codes'], state['project']), (5, 3, [1, 1], 65))
        self.assertEqual(state['facilities'], [1, 3, 6, 7])
        after = founded['gaian_units']
        self.assertEqual(Counter(u['design_id'] for u in after), {0: 2, 1: 1, 65: 5})
        reused, = (u for u in after if u['native_slot'] == 133)
        self.assertEqual(reused['design_id'], 65)

    def test_native_production_selection_and_original_full_quote(self):
        picker = self.points['perimeter-highlight']
        self.assertEqual(picker['catalogue'], {'count': 23, 'visible_count': 20, 'selected': 11})
        choice, = (item for item in picker['locations']['elements'] if item['id'] == 'perimeter-defense')
        self.assertEqual((choice['native_id'], choice['bounds'], choice['selected']), (4, [311, 285, 443, 390], True))
        quoted, paid = (self.points[key] for key in ('hurry-selected', 'hurry-paid'))
        self.assertEqual(quoted['quote'], {'cost': 160, 'reserve': 365})
        self.assertEqual(quoted['input'], {'control': 'ok', 'click_viewport_point': [511, 460]})
        self.assertEqual((paid['credits'], paid['city']['minerals'], paid['city']['project']), (205, 40, -4))
        self.assertEqual(paid['city']['facilities'], [1, 3, 6, 7])

    def test_installed_in_original_notice_and_two_settled_years(self):
        pending, viewed, next_year = (self.points[key] for key in ('completion', 'facility-view', 'MY2753'))
        self.assertEqual([(point['native_turn'], point['modal'], point['city']['project'])
                          for point in (pending, viewed, next_year)], [(652, 1, -4), (652, 0, -69), (653, 0, -69)])
        self.assertTrue(all(4 in point['city']['facilities'] for point in (pending, viewed, next_year)))
        self.assertEqual((viewed['city']['minerals'], viewed['city']['nutrients'], viewed['credits']), (2, 4, 207))
        self.assertEqual((next_year['city']['minerals'], next_year['city']['nutrients'], next_year['credits']), (2, 8, 209))

    def test_wrong_payment_or_missing_installation_is_rejected(self):
        wrong = deepcopy(self.output)
        wrong['trace'][13]['credits'] = 204
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][15]['city']['facilities'].remove(4)
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_location_index_includes_native_city_and_painted_facility(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        label, = (row for row in index if row['checkpoint'] == 'facility-view' and row.get('label') == 'PERIMETER DEFENSE')
        self.assertEqual(label['bounds'], [720, 154, 822, 163])
        self.assertEqual(label['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'MY2753' and row.get('point') == [0, 38] for row in index))


if __name__ == '__main__':
    unittest.main()
