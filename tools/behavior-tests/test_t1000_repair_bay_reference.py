"""Verify repeated original TRACE1000 Repair Bay Workshop locations and effects."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import t1000_repair_bay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') / 'observations' /
               'smacx-gog-2.0-t1000-repair-bay.json')


class Trace1000RepairBayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_pinned_original_reload_and_repeat(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(ref['engine_version'], 'wine-11.20')
        self.assertEqual(ref['executable_sha256'], EXECUTABLE_SHA256)
        for field in ('source_seal', 'source_world', 'award'):
            self.assertEqual(ref[field], self.fixture[field])
        self.assertEqual(ref['replay_source'], self.fixture['save'])
        contract.validate(self.output, self.fixture)

    def test_original_picker_geometry_indexes_ability_and_confirmation(self):
        picker = self.points['ability-picker']
        repair, = [item for item in contract.choices(picker) if item['label'].startswith('REPAIR BAY:')]
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'ability-picker' and row.get('bounds') == repair['bounds'] and
                            row.get('viewport_size') == [1024, 768] for row in index))
        focus = self.points[f"ability-focus-{repair['row']}"]
        ok = contract.elements(focus)['ok']['bounds']
        self.assertTrue(any(row['checkpoint'] == focus['id'] and row.get('bounds') == ok for row in index))
        self.assertTrue(any(row['checkpoint'] == 'workshop-closed' and row.get('point') == [4, 38] and
                            row['space'] == 'original-map-tile' for row in index))
        pointers = {row['pointer']: row for row in index}
        clicks = [row for row in index if row['pointer'].endswith('/click_viewport_point')]
        expected = [stage['id'] for stage in self.points.values() if 'pointer_input' in stage]
        self.assertEqual(len(clicks), 8)
        self.assertEqual([row['checkpoint'] for row in clicks], expected)
        for row in clicks:
            control = pointers[row['control_pointer']]
            self.assertEqual(control['checkpoint'], row['checkpoint'])
            x, y = row['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)

    def test_contract_rejects_replaced_native_design(self):
        output = deepcopy(self.output)
        apply = next(point for point in output['trace'] if point['id'] == 'repair-bay-applied')
        apply['registry_delta']['removed'] = [{'slot': 127}]
        with self.assertRaises(ProtocolError):
            contract.validate(output, self.fixture)


if __name__ == '__main__':
    unittest.main()
