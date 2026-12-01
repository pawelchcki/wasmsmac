"""Asset-free verification for the original TRACE740 Hive Supercollider replay."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_hive_supercollider_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-hive-supercollider-replay.json')


class HiveSupercolliderReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.reference = read_json(OBSERVATION)
        cls.output = validate_observations(cls.reference, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_fresh_original_load_and_source_seals(self):
        reference = self.reference['reference']
        self.assertEqual(self.reference['repeat'], 2)
        self.assertEqual(reference['engine_version'], 'wine-11.20')
        self.assertEqual(reference['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(reference['replay_source'], self.fixture['save'])
        self.assertEqual(reference['primary_seals'], self.fixture['primary_seals'])
        contract.validate(self.output, self.fixture)

    def test_installed_in_original_hive_city_during_pending_year(self):
        before, pending, after, settled = (self.points[key] for key in
            ('MY2843', 'supercollider-notice', 'after-supercollider', 'MY2844'))
        self.assertEqual([(point['native_turn'], point['modal']) for point in (before, pending, after, settled)],
                         [(743, 0), (743, 1), (744, 0), (744, 0)])
        self.assertEqual([(point['city']['project'], point['city']['minerals']) for point in
                          (before, pending, after, settled)], [(-82, 192), (-82, 1), (157, 1), (157, 1)])
        self.assertEqual(pending['project']['assignment'], {'native_slot': 8, 'owner_slot': 2, 'tile_xy': [31, 1]})
        self.assertEqual(pending['project'], settled['project'])
        delta = [(index, old, new) for index, (old, new) in
                 enumerate(zip(before['registry_locations'], pending['registry_locations'], strict=True)) if old != new]
        self.assertEqual(delta, [(12, -1, 8)])

    def test_original_secrets_notice_and_the_fresh_research_transition(self):
        pending, after = (self.points[key] for key in ('secrets-notice', 'after-secrets'))
        elements = {item['id']: item for item in pending['locations']['elements']}
        self.assertEqual((elements['title']['label'], elements['title']['bounds']),
                         ('SECRETS OF THE MANIFOLDS', [407, 266, 612, 276]))
        self.assertEqual(elements['ok']['bounds'], [181, 342, 841, 362])
        self.assertEqual(pending['acknowledgment']['click_viewport_point'], [511, 352])
        self.assertEqual(pending['hive_research']['watched_owned_tech_ids'], [83, 84])
        self.assertEqual(after['hive_research'], {'target_id': 86, 'accumulated': 249, 'watched_owned_tech_ids': [83, 84]})

    def test_uninterrupted_registry_agrees_and_followup_differs(self):
        compared = [point['uninterrupted_focus'] for point in self.points.values() if
                    'registry_matches' in point.get('uninterrupted_focus', {})]
        self.assertEqual(len(compared), 5)
        self.assertTrue(all(point['registry_matches'] for point in compared))
        fresh = self.points['MY2844']
        primary = fresh['uninterrupted_focus']
        self.assertEqual((primary['queue'], primary['minerals'], primary['location_slot']), (162, 1, 8))
        self.assertEqual(primary['hive_research']['target_id'], 56)
        self.assertIn(86, primary['hive_research']['watched_owned_tech_ids'])
        self.assertEqual(fresh['hive_research']['target_id'], 86)
        self.assertNotIn(86, fresh['hive_research']['watched_owned_tech_ids'])

    def test_wrong_owner_or_collateral_registry_change_is_rejected(self):
        wrong = deepcopy(self.output)
        wrong['trace'][5]['project']['assignment']['owner_slot'] = 1
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][6]['registry_locations'][11] = -22
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_location_index_includes_notice_click_and_native_city(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        button, = (row for row in index if row['checkpoint'] == 'supercollider-notice'
                   and row.get('label') == 'OK' and row.get('bounds', [None])[0] == 182)
        self.assertEqual(button['bounds'], [182, 442, 840, 462])
        self.assertEqual(button['viewport_size'], [1024, 768])
        for checkpoint, xy in (('secrets-notice', [511, 352]), ('supercollider-notice', [511, 452]),
                               ('MY2843', [890, 584]), ('MY2844', [31, 1]), ('MY2844', [1, 41])):
            self.assertTrue(any(row['checkpoint'] == checkpoint and row.get('point') == xy for row in index))


if __name__ == '__main__':
    unittest.main()
