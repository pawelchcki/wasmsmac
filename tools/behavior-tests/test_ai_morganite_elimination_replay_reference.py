"""Asset-free original replay checks for the Morganite alive-to-dead boundary."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_morganite_elimination_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-morganite-elimination-replay.json')


class MorganiteEliminationReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.trace = {checkpoint['id']: checkpoint for checkpoint in cls.output['trace']}

    def test_pinned_original_two_fresh_loads(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['uninterrupted_source'], self.fixture['campaign'])
        self.assertEqual(self.fixture['save']['name'], 'TRACE460.SAV')
        load = self.output['load']
        self.assertEqual((load['fresh_native_turn'], load['requested_year']), (1, 2561))
        row, = (element for element in load['selector']['locations']['elements'] if element['id'] == 'file-row')
        self.assertEqual((row['selected'], row['label']), (True, 'TRACE460.SAV'))
        contract.validate(self.output, self.fixture)

    def test_morganite_roster_and_two_native_city_positions_at_load(self):
        loaded = self.trace['MY2561']
        self.assertEqual(loaded['morganites'], {'owner_slot': 4, 'alive': True, 'unit_count': 3, 'base_count': 2})
        self.assertEqual([(city['native_slot'], city['owner_slot'], city['tile_xy']) for city in loaded['cities']],
                         [(3, 4, [37, 53]), (8, 4, [4, 76])])
        self.assertEqual([(unit['native_slot'], unit['tile_xy']) for unit in loaded['morganite_units']],
                         [(13, [4, 76]), (19, [37, 53]), (23, [37, 53])])

    def test_morgan_industries_transfers_before_the_last_city(self):
        forecast = self.trace['hive-genome-nearing']
        self.assertEqual((forecast['native_turn'], forecast['pending_toward']), (464, 2565))
        self.assertEqual((forecast['cities'][0]['owner_slot'], forecast['cities'][0]['population']), (4, 11))
        new_year = self.trace['MY2565']
        self.assertEqual(new_year['cities'][0], {'name': 'Morgan Industries', 'native_slot': 3, 'owner_slot': 7,
                                               'tile_xy': [37, 53], 'population': 10, 'project': -6, 'minerals': 0,
                                               'waiting': []})
        self.assertEqual(new_year['morganites'], {'owner_slot': 4, 'alive': True, 'unit_count': 1, 'base_count': 1})
        self.assertEqual(new_year['cities'][1]['owner_slot'], 4)

    def test_first_native_dead_boundary_and_actual_acknowledgment(self):
        pending = self.trace['morganites-eliminated']
        previous = self.trace['MY2570']
        self.assertEqual(list(self.trace)[list(self.trace).index(pending['id']) - 1], previous['id'])
        self.assertEqual((pending['native_turn'], pending['pending_toward'], pending['modal']), (470, 2571, 1))
        self.assertEqual(previous['morganites'], {'owner_slot': 4, 'alive': True, 'unit_count': 0, 'base_count': 1})
        self.assertEqual((previous['cities'][1]['owner_slot'], previous['cities'][1]['project'],
                          previous['cities'][1]['minerals']), (4, 264, 22))
        for checkpoint in (pending, self.trace['MY2571']):
            self.assertEqual(checkpoint['morganites'], {'owner_slot': 4, 'alive': False, 'unit_count': 0, 'base_count': 0})
            city = checkpoint['cities'][1]
            self.assertEqual((city['native_slot'], city['owner_slot'], city['tile_xy']), (8, 7, [4, 76]))
            self.assertEqual((city['name'], city['population'], city['project'], city['minerals']),
                             ('Morgan Antimatter', 3, 471, 0))
            self.assertEqual(checkpoint['last_city_garrison'], [
                {'native_slot': 23, 'owner_slot': 7, 'tile_xy': [4, 76], 'prototype_name': 'Chaos Squad'},
            ])
        self.assertEqual(pending['acknowledgment'], {'control': 'ok', 'click_viewport_point': [511, 432]})
        self.assertEqual(self.trace['MY2571']['modal'], 0)

    def test_visible_interruption_and_elimination_bounds_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for identity, bounds in (('hive-genome-nearing', [182, 422, 840, 442]),
                                 ('hive-genome-completed', [182, 488, 840, 508]),
                                 ('defiance-freehold-epidemic', [182, 422, 840, 442]),
                                 ('morganites-eliminated', [182, 422, 840, 442])):
            rect, = [entry for entry in index if entry['checkpoint'] == identity and entry['label'] == 'OK'
                     and entry.get('bounds') == bounds]
            self.assertEqual(rect['viewport_size'], [1024, 768])
        native = [entry['point'] for entry in index if entry['checkpoint'] == 'morganites-eliminated'
                  and entry['space'] == 'original-map-tile']
        self.assertIn([37, 53], native)
        self.assertIn([4, 76], native)

    def test_contract_rejects_an_acknowledgment_outside_the_measured_control(self):
        changed = deepcopy(self.output)
        notice, = (point for point in changed['trace'] if point['id'] == 'morganites-eliminated')
        notice['acknowledgment']['click_viewport_point'] = [511, 470]
        with self.assertRaises(ProtocolError):
            contract.validate(changed, self.fixture)


if __name__ == '__main__':
    unittest.main()
