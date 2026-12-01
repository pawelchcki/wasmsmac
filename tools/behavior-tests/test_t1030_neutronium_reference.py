"""Verify repeated original TRACE1030 Neutronium Armor and city queue evidence."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import t1030_neutronium_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') / 'observations' /
               'smacx-gog-2.0-t1030-neutronium.json')


class Trace1030NeutroniumTests(unittest.TestCase):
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
        self.assertEqual(ref['replay_source'], self.fixture['save'])
        for field in ('source_seal', 'source_world', 'award'):
            self.assertEqual(ref[field], self.fixture[field])
        contract.validate(self.output, self.fixture)

    def test_original_component_and_production_geometry_is_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for stage, control in (('armor-focused', 'cell-1-1'), ('neutronium-draft', 'prototype-quote'),
                               ('oak-design-focused', 'option-0-focus'), ('oak-design-queued', 'active-design')):
            box = contract.elements(self.points[stage])[control]['bounds']
            self.assertTrue(any(row['checkpoint'] == stage and row.get('bounds') == box and
                                row.get('viewport_size') == [1024, 768] for row in index))
        self.assertTrue(any(row['checkpoint'] == 'oak-design-queued' and row.get('point') == [4, 38] and
                            row['space'] == 'original-map-tile' for row in index))

    def test_observed_queue_boundary_does_not_claim_a_completed_unit(self):
        output = deepcopy(self.output)
        queued = next(point for point in output['trace'] if point['id'] == 'oak-design-queued')
        queued['production_boundary']['card_estimate'] = '0 turns'
        self.assertRaises(ProtocolError, contract.validate, output, self.fixture)


if __name__ == '__main__':
    unittest.main()
