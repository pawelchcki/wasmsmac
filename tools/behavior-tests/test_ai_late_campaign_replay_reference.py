"""Asset-free checks for the original MY2451 load and pending late-turn notices."""

from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from state_trace import ai_late_campaign_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-late-campaign-replay.json')


class LateCampaignReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.trace = {point['year']: point for point in cls.output['trace']}
        cls.events = {point['id']: point for point in cls.output['events']}

    def test_exact_pinned_replay_and_original_save_provenance(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['uninterrupted_source'], self.fixture['campaign'])
        self.assertEqual(self.output['original_save']['filename'], 'TRACE350.SAV')
        self.assertEqual(list(self.trace), list(range(2451, 2462)))
        self.assertTrue(all(self.trace[2451]['comparison']['native_exact'].values()))
        self.assertFalse(self.trace[2452]['first_turn_exact']['units'])
        contract.validate(self.output, self.fixture)

    def test_original_project_is_authorized_while_previous_year_remains_current(self):
        event = self.events['weather-paradigm']
        original = self.output['primary_event_context']['weather-paradigm']
        self.assertEqual(event['pending_toward'], 2457)
        self.assertEqual(event['replay_focus']['native_year'], original['native_year'])
        self.assertEqual(event['replay_focus']['modal'], 1)
        project = event['replay_focus']['cities']['weather-paradigm']
        self.assertEqual(project, {'owner': 7, 'tile_xy': [14, 60], 'native_slot': 6, 'project': -72, 'minerals': 7})
        self.assertEqual(self.trace[2457]['replay_focus']['cities']['weather-paradigm']['project'], -72)
        self.assertEqual(self.events['research-goal']['input'], 'POLYMORPHIC SOFTWARE')

    def test_original_university_eradication_and_last_city_transfer_run_one_year_earlier(self):
        replay = self.events['university-elimination']
        primary = self.output['primary_event_context']['university-elimination']
        self.assertEqual((primary['native_year'], replay['replay_focus']['native_year'], replay['pending_toward']),
                         (2460, 2459, 2460))
        self.assertTrue(self.trace[2459]['replay_focus']['university_alive'])
        self.assertFalse(replay['replay_focus']['university_alive'])
        self.assertTrue(self.trace[2460]['uninterrupted_focus']['university_alive'])
        for year in (2460, 2461):
            end = self.trace[year]['replay_focus']
            self.assertFalse(end['university_alive'])
            self.assertEqual(end['university_bases'], 0)
            self.assertEqual(end['cities']['university-elimination']['owner'], 5)
        self.assertEqual(replay['replay_focus']['cities']['university-elimination']['tile_xy'], [17, 1])

    def test_roster_and_city_locations_are_kept_at_every_original_year(self):
        loaded = self.trace[2451]['loaded_world']['native']
        self.assertEqual(len(loaded['units']), 48)
        for year in range(2451, 2462):
            native = self.trace[year]['replay']['native']
            self.assertEqual([row['id'] for row in native['players']], list(range(1, 8)))
            self.assertEqual(native['turn'], year - 2100)
            self.assertTrue(all(0 <= row['x'] < 40 and 0 <= row['y'] < 80 and
                                (row['x'] + row['y']) % 2 == 0 for row in native['bases']))

    def test_original_notice_controls_and_native_actors_are_indexed(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for group in ('weather-paradigm', 'university-elimination'):
            ok, = [entry for entry in index if entry['checkpoint'] == group and entry['label'] == 'OK'
                   and entry.get('bounds') == [182, 422, 840, 442]]
            self.assertEqual(ok['viewport_size'], [1024, 768])
        last, = [entry for entry in index if entry['checkpoint'] == 'MY2460' and entry.get('actor', {}).get('kind') == 'base'
                 and entry['actor']['native_slot'] == 13]
        self.assertEqual((last['point'], last['actor']['owner_slot']), ([17, 1], 5))


if __name__ == '__main__':
    unittest.main()
