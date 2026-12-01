"""Asset-free verification for the replayed original project production chain."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_project_chain_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-project-chain-replay.json')


class ProjectChainReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.trace = {checkpoint['id']: checkpoint for checkpoint in cls.output['trace']}

    def test_exact_pinned_replay_and_original_save(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['uninterrupted_source'], self.fixture['campaign'])
        load = self.output['load']
        self.assertEqual((load['fresh_native_turn'], load['requested_year']), (1, 2471))
        selected, = (element for element in load['selector']['locations']['elements'] if element['id'] == 'file-row')
        self.assertTrue(selected['selected'])
        self.assertEqual(selected['label'], 'TRACE370.SAV')
        self.assertEqual(list(self.trace), [stage[0] for stage in contract.STAGES])
        contract.validate(self.output, self.fixture)

    def test_actual_pending_project_queue_and_location_progression(self):
        near, built, merchant = (self.trace[name] for name in
                                 ('weather-nearing', 'weather-completed', 'merchant-authorized'))
        self.assertEqual((near['native_turn'], near['pending_toward']), (371, 2472))
        self.assertEqual((built['native_turn'], built['pending_toward']), (372, 2473))
        self.assertEqual((merchant['native_turn'], merchant['pending_toward']), (372, 2473))
        for checkpoint, project, minerals, weather_slot in ((near, -72, 210, -1), (built, -72, 6, 6),
                                                            (merchant, -73, 6, 6)):
            self.assertEqual(checkpoint['city'], {**contract.HQ, 'project': project, 'minerals': minerals, 'waiting': []})
            self.assertEqual(checkpoint['project_locations'], {'weather': weather_slot, 'merchant': -1})
        self.assertEqual(self.trace['MY2473']['city'], merchant['city'])
        self.assertEqual(self.trace['MY2474']['city']['minerals'], 22)

    def test_contract_rejects_an_earlier_installation_or_merged_notice(self):
        for index, field, value in ((2, 'project_locations', {'weather': 6, 'merchant': -1}),
                                    (4, 'pending_toward', None)):
            with self.subTest(stage=index, field=field):
                changed = deepcopy(self.output)
                changed['trace'][index][field] = value
                with self.assertRaises(ProtocolError):
                    contract.validate(changed, self.fixture)

    def test_notice_geometry_and_headquarters_tile_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for checkpoint, ok_bounds in (('weather-nearing', [182, 422, 840, 442]),
                                      ('weather-completed', [182, 488, 840, 508]),
                                      ('merchant-authorized', [182, 422, 840, 442])):
            ok, = [entry for entry in index if entry['checkpoint'] == checkpoint and entry['label'] == 'OK'
                   and entry.get('bounds') == ok_bounds]
            self.assertEqual(ok['viewport_size'], [1024, 768])
            point, = [entry for entry in index if entry['checkpoint'] == checkpoint and entry['kind'] == 'point']
            self.assertEqual((point['space'], point['point']), ('original-map-tile', [14, 60]))


if __name__ == '__main__':
    unittest.main()
