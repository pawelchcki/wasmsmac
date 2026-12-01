"""Asset-free original replay checks for the Believer faction's last city."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_believer_elimination_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-believer-elimination-replay.json')


class BelieverEliminationReplayTests(unittest.TestCase):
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
        load = self.output['load']
        self.assertEqual((load['fresh_native_turn'], load['requested_year']), (1, 2541))
        row, = (element for element in load['selector']['locations']['elements'] if element['id'] == 'file-row')
        self.assertTrue(row['selected'])
        self.assertEqual(row['label'], 'TRACE440.SAV')
        contract.validate(self.output, self.fixture)

    def test_last_believer_unit_disappears_before_city_transfer(self):
        for year in (2541, 2542):
            previous = self.trace[f'MY{year}']
            self.assertEqual(previous['believers'], {'owner_slot': 6, 'alive': True, 'unit_count': 1, 'base_count': 1})
            self.assertEqual(previous['garrison'], [{'native_slot': 14, 'owner_slot': 6, 'tile_xy': [14, 24],
                                                     'prototype_name': 'Missile Infantry'}])
        for stage in ('research-breakthrough', 'research-choice', 'MY2543'):
            before = self.trace[stage]
            self.assertEqual(before['believers'], {'owner_slot': 6, 'alive': True, 'unit_count': 0, 'base_count': 1})
            self.assertEqual((before['city']['name'], before['city']['owner_slot'], before['city']['population']),
                             ('House of Martyrs', 6, 6))
            self.assertEqual(before['garrison'], [])

    def test_actual_adaptive_doctrine_and_research_choice(self):
        breakthrough = self.trace['research-breakthrough']
        title, = (row['label'] for row in breakthrough['locations']['elements'] if row['id'] == 'title')
        self.assertEqual(title, 'ADAPTIVE DOCTRINE')
        self.assertEqual((breakthrough['native_turn'], breakthrough['pending_toward']), (443, 2543))
        self.assertEqual(breakthrough['gaian_research'], {'target_id': -1, 'accumulated': 108, 'adaptive_doctrine_owned': True})
        chooser = self.trace['research-choice']
        selected = chooser['acknowledgment']['control']
        self.assertEqual(chooser['acknowledgment']['click_viewport_point'], [340, 397])
        option, = (row for row in chooser['locations']['elements'] if row['id'] == selected)
        self.assertEqual((option['label'], option['bounds']), ('DOCTRINE: INITIATIVE', [173, 143, 507, 651]))
        self.assertEqual(self.trace['MY2543']['gaian_research']['target_id'], 35)

    def test_original_elimination_and_acknowledgment_preserve_city_transfer(self):
        eliminated = self.trace['believers-eliminated']
        self.assertEqual((eliminated['native_turn'], eliminated['pending_toward'], eliminated['modal']), (443, 2544, 1))
        for stage in ('believers-eliminated', 'MY2544', 'MY2545'):
            checkpoint = self.trace[stage]
            self.assertEqual(checkpoint['believers'], {'owner_slot': 6, 'alive': False, 'unit_count': 0, 'base_count': 0})
            city = checkpoint['city']
            self.assertEqual((city['native_slot'], city['owner_slot'], city['tile_xy'], city['population']), (10, 5, [14, 24], 5))
        self.assertEqual(eliminated['acknowledgment'], {'control': 'ok', 'click_viewport_point': [511, 432]})
        self.assertEqual(self.trace['MY2544']['modal'], 0)
        garrison = {'native_slot': 20, 'owner_slot': 5, 'tile_xy': [14, 24], 'prototype_name': 'Synthmetal Garrison'}
        self.assertEqual(eliminated['garrison'], [garrison])
        self.assertEqual(self.trace['MY2544']['garrison'], [garrison])
        self.assertEqual(self.trace['MY2545']['garrison'], [
            garrison, {'native_slot': 30, 'owner_slot': 5, 'tile_xy': [14, 24], 'prototype_name': 'Chaos Battery'},
        ])
        for checkpoint, workforce, production in ((eliminated, (2, 3), (329, 0)),
                                                  (self.trace['MY2544'], (3, 2), (329, 0)),
                                                  (self.trace['MY2545'], (3, 2), (-6, 1))):
            city = checkpoint['city']
            self.assertEqual((city['workers'], city['specialists']), workforce)
            self.assertEqual((city['project'], city['minerals']), production)
            self.assertEqual(city['waiting'], [])

    def test_rejects_an_acknowledgment_outside_the_measured_control(self):
        changed = deepcopy(self.output)
        notice, = (point for point in changed['trace'] if point['id'] == 'believers-eliminated')
        notice['acknowledgment']['click_viewport_point'] = [511, 450]
        with self.assertRaises(ProtocolError):
            contract.validate(changed, self.fixture)

    def test_notice_geometry_and_city_tile_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for identity, label, bounds in (('believers-eliminated', 'OK', [182, 422, 840, 442]),
                                        ('research-breakthrough', 'OK', [252, 649, 772, 669]),
                                        ('research-choice', 'DOCTRINE: INITIATIVE', [173, 143, 507, 651])):
            rect, = [entry for entry in index if entry['checkpoint'] == identity and entry['label'] == label
                     and entry.get('bounds') == bounds]
            self.assertEqual(rect['viewport_size'], [1024, 768])
        city, = [entry for entry in index if entry['checkpoint'] == 'believers-eliminated' and entry['kind'] == 'point'
                 and entry['label'] == 'House of Martyrs']
        self.assertEqual((city['space'], city['point']), ('original-map-tile', [14, 24]))


if __name__ == '__main__':
    unittest.main()
