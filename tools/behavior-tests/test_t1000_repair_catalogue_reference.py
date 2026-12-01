"""Verify the repeated original TRACE1000 Repair Fusion Transport build boundary."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import t1000_repair_catalogue_contract as contract


OBSERVATIONS = Path(__file__).with_name('state_trace') / 'observations'
OBSERVATION = OBSERVATIONS / 'smacx-gog-2.0-t1000-repair-catalogue.json'
WORKSHOP = OBSERVATIONS / 'smacx-gog-2.0-t1000-repair-bay.json'


class Trace1000RepairCatalogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}
        cls.prefix = read_json(WORKSHOP)['observations'][0]['output']

    def test_exact_pinned_original_reload_and_workshop_prefix(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(ref['engine_version'], 'wine-11.20')
        self.assertEqual(ref['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(ref['replay_source'], self.fixture['save'])
        self.assertEqual(ref['source_seal'], self.fixture['source_seal'])
        self.assertEqual(ref['source_world'], self.fixture['source_world'])
        self.assertEqual(ref['workshop_reference_sha256'], self.fixture['workshop_reference_sha256'])
        self.assertEqual(ref['workshop_reference_sha256'], sha256(WORKSHOP.read_bytes()).hexdigest())
        contract.validate(self.output, self.fixture, self.prefix)

    def test_actual_city_picker_and_map_points_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        by_pointer = {r['pointer']: r for r in index}
        clicks = [r for r in index if r['pointer'].endswith('/click_viewport_point')]
        linked = [r for r in clicks if 'control_pointer' in r]
        self.assertEqual((len(clicks), len(linked)), (8, 6))
        for entry in linked:
            control = by_pointer[entry['control_pointer']]
            self.assertEqual(entry['checkpoint'], control['checkpoint'])
            x, y = entry['point']
            left, top, right, bottom = control['bounds']
            self.assertTrue(left <= x < right and top <= y < bottom)
        self.assertEqual([(r['checkpoint'], r['point']) for r in clicks if 'control_pointer' not in r],
                         [('capital-located', [384, 288]), ('oak-open-located', [576, 288])])
        for name, located, tile in (('capital', 'capital-located', [0, 38]), ('oak', 'oak-open-located', [4, 38])):
            key = f'{name}-choose-home'
            bounds = contract.elements(self.points[key])['cancel']['bounds']
            self.assertTrue(any(row['checkpoint'] == key and row.get('bounds') == bounds and
                                row.get('viewport_size') == [1024, 768] for row in index))
            self.assertTrue(any(row['checkpoint'] == located and row.get('point') == tile and
                                row['space'] == 'original-map-tile' for row in index))

    def test_full_catalogue_guard_detects_injected_unseen_design(self):
        output = deepcopy(self.output)
        for point in output['trace']:
            if point['id'] in ('capital-choose', 'capital-choose-home'):
                point['catalogue']['options'].append({'native_id': 72, 'label': 'Repair Fusion Transport', 'details': []})
        with self.assertRaises(ProtocolError):
            contract.validate(output, self.fixture, self.prefix)


if __name__ == '__main__':
    unittest.main()
