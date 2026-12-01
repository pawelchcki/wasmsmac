"""Asset-free original Transit System replay and location checks."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_planetary_transit_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-planetary-transit-replay.json')


class TransitSystemReplayTests(unittest.TestCase):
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
        self.assertEqual((load['fresh_native_turn'], load['requested_year']), (1, 2501))
        selected, = (element for element in load['selector']['locations']['elements'] if element['id'] == 'file-row')
        self.assertTrue(selected['selected'])
        self.assertEqual(selected['label'], 'TRACE400.SAV')
        contract.validate(self.output, self.fixture)

    def test_nearing_and_completion_original_clock_and_assignments(self):
        before = self.trace['MY2501']
        self.assertEqual((before['city']['project'], before['city']['minerals']), (-77, 220))
        nearing = self.trace['transit-nearing']
        self.assertEqual((nearing['native_turn'], nearing['pending_toward']), (407, 2508))
        self.assertEqual((nearing['city']['project'], nearing['city']['minerals']), (-77, 322))
        self.assertEqual(self.trace['MY2508']['city'], nearing['city'])
        self.assertEqual(nearing['project_locations'], {'weather': 6, 'merchant': 6, 'transit': -1})
        built = self.trace['transit-completed']
        self.assertEqual((built['native_turn'], built['pending_toward']), (408, 2509))
        self.assertEqual((built['city']['project'], built['city']['minerals'], built['city']['tile_xy']), (-77, 7, [14, 60]))
        self.assertEqual(built['project_locations'], {'weather': 6, 'merchant': 6, 'transit': 6})

    def test_followup_unit_project_progress_and_calendar_notice(self):
        next_year = self.trace['MY2509']
        self.assertEqual((next_year['city']['project'], next_year['city']['project_name'], next_year['city']['minerals']),
                         (467, 'Chaos Artillery', 7))
        perihelion = self.trace['perihelion']
        self.assertEqual((perihelion['native_turn'], perihelion['pending_toward']), (410, 2510))
        self.assertEqual(perihelion['city'], self.trace['MY2510']['city'])
        self.assertEqual(self.trace['MY2510']['city']['project'], 467)
        self.assertEqual(self.trace['MY2510']['city']['minerals'], 22)
        for checkpoint in (next_year, perihelion, self.trace['MY2510']):
            self.assertEqual(checkpoint['project_locations'], {'weather': 6, 'merchant': 6, 'transit': 6})
            self.assertEqual(checkpoint['city']['waiting'], [])

    def test_contract_rejects_an_early_assignment_or_lost_weather_project(self):
        for index, value in ((8, {'weather': 6, 'merchant': 6, 'transit': 6}),
                             (9, {'weather': -1, 'merchant': 6, 'transit': 6})):
            with self.subTest(stage=index):
                changed = deepcopy(self.output)
                changed['trace'][index]['project_locations'] = value
                with self.assertRaises(ProtocolError):
                    contract.validate(changed, self.fixture)

    def test_actual_notice_geometry_and_headquarters_tile_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        completion = [row for row in index if row['checkpoint'] == 'transit-completed'
                      and row['label'].startswith('U.N. HEADQUARTERS')]
        self.assertEqual([row['bounds'] for row in completion], [[389, 439, 819, 454]])
        final_line, = [row for row in index if row['checkpoint'] == 'perihelion' and row['label'] == 'DRAMATICALLY.']
        self.assertEqual(final_line['bounds'][1::2], [333, 348])
        for identity, bounds in (('transit-nearing', [182, 422, 840, 442]),
                                 ('transit-completed', [182, 488, 840, 508]),
                                 ('perihelion', [182, 422, 840, 442])):
            ok, = [entry for entry in index if entry['checkpoint'] == identity and entry['label'] == 'OK'
                   and entry.get('bounds') == bounds]
            self.assertEqual(ok['viewport_size'], [1024, 768])
            point, = [entry for entry in index if entry['checkpoint'] == identity and entry['kind'] == 'point']
            self.assertEqual((point['space'], point['point']), ('original-map-tile', [14, 60]))


if __name__ == '__main__':
    unittest.main()
