"""Asset-free verification for the original TRACE820 Hive Living Refinery notice."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_hive_living_refinery_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-hive-living-refinery-replay.json')


class HiveLivingRefineryReplayTests(unittest.TestCase):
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

    def test_proletarian_knot_queue_and_pending_clock(self):
        trace = self.output['trace']
        self.assertEqual([(point['native_turn'], point['modal'], point['city']['project'], point['city']['minerals'])
                          for point in trace], [(821, 0, 179, 81), (821, 1, -93, 102),
                                                (822, 0, -93, 146), (822, 0, -93, 146)])
        self.assertTrue(all(point['city']['tile_xy'] == [31, 1] and point['city']['owner_slot'] == 2 for point in trace))
        locations = trace[0]['registry_locations']
        self.assertEqual(locations[23], -1)
        self.assertTrue(all(point['registry_locations'] == locations for point in trace))
        self.assertEqual(self.points['authorization']['uninterrupted_authorization']['location_slot'], -1)
        self.assertEqual(self.points['MY2922']['uninterrupted_focus']['minerals'], 146)

    def test_real_netflash_and_actual_ok(self):
        pending = self.points['authorization']
        elements = {item['id']: item for item in pending['locations']['elements']}
        self.assertEqual((elements['title']['label'], elements['title']['bounds']), ('NETFLASH!', [473, 266, 547, 276]))
        self.assertIn('LIVING REFINERY', elements['codename']['label'])
        self.assertEqual(elements['codename']['bounds'], [389, 313, 622, 328])
        self.assertEqual(elements['ok']['bounds'], [182, 422, 840, 442])
        self.assertEqual(pending['acknowledgment']['click_viewport_point'], [511, 432])
        self.assertNotIn('turn_input', self.points['MY2922'])

    def test_bound_site_units_and_all_seven_research_states(self):
        trace = self.output['trace']
        self.assertTrue(all(len(point['research']) == len(point['faction_credits']) == 7 for point in trace))
        self.assertEqual([(point['research'][1]['target_id'], point['research'][1]['accumulated']) for point in trace],
                         [(88, 2232), (-1, 3431), (88, 233), (88, 233)])
        self.assertTrue(all(point['site'] == trace[0]['site'] and len(point['site_units']) == 7 for point in trace))
        self.assertEqual(trace[0]['site']['tile_xy'], [31, 1])
        self.assertEqual(trace[0]['site']['address_offset_bytes'], 1540)

    def test_unrelated_project_or_incorrect_registration_is_rejected(self):
        wrong = deepcopy(self.output)
        wrong['trace'][1]['city']['project'] = -82
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][-1]['registry_locations'][23] = 8
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_location_index_includes_notice_ack_site_and_turn_input(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        title, = (row for row in index if row['checkpoint'] == 'authorization' and row.get('label') == 'NETFLASH!')
        self.assertEqual(title['bounds'], [473, 266, 547, 276])
        self.assertEqual(title['viewport_size'], [1024, 768])
        for checkpoint, xy in (('authorization', [511, 432]), ('MY2921', [890, 584]), ('MY2922', [31, 1])):
            self.assertTrue(any(row['checkpoint'] == checkpoint and row.get('point') == xy for row in index))


if __name__ == '__main__':
    unittest.main()
