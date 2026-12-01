"""Asset-free verification for the original TRACE830 refinery and asteroid."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_hive_refinery_asteroid_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-hive-refinery-asteroid-replay.json')


class HiveRefineryAsteroidReplayTests(unittest.TestCase):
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
        self.assertEqual(contract.elements(self.output['load']['selector'])['file-row']['bounds'], [359, 230, 664, 246])
        contract.validate(self.output, self.fixture)

    def test_fresh_refinery_completion_precedes_the_uninterrupted_clock(self):
        build = self.points['refinery-completion']
        self.assertEqual((build['native_turn'], build['modal']), (838, 1))
        self.assertEqual((build['society_queue']['project'], build['society_queue']['minerals']), (-93, 0))
        self.assertEqual(build['uninterrupted_focus'], {'native_turn': 839, 'modal': 1, 'queue': -93,
                                                        'minerals': 17, 'location_slot': 30})
        settled = self.points['MY2939']
        self.assertEqual((settled['society_queue']['project'], settled['society_queue']['minerals']), (-25, 0))
        self.assertEqual(settled['uninterrupted_focus'], {'native_turn': 839, 'modal': 0, 'queue': -93,
                                                          'minerals': 396, 'location_slot': -1})

    def test_project_slots_resolve_to_the_same_geographical_cities(self):
        before, after = (self.points[name] for name in ('MY2939', 'MY2940'))
        changes = {slot: (a, b) for slot, (a, b) in enumerate(zip(before['registry_locations'],
                                                                 after['registry_locations'], strict=True)) if a != b}
        self.assertEqual(changes, {12: (8, 7), 15: (8, 7), 23: (30, 26)})
        for project, location in {12: [31, 1], 15: [31, 1], 23: [17, 13]}.items():
            for point in (before, after):
                city, = (row for row in point['cities'] if row['native_slot'] == point['registry_locations'][project])
                self.assertEqual((city['owner_slot'], city['tile_xy']), (2, location))

    def test_asteroid_geometry_world_boundary_and_measured_acknowledgments(self):
        before, asteroid, settled = (self.points[name] for name in ('MY2939', 'asteroid', 'MY2940'))
        self.assertEqual([(point['native_turn'], point['modal'], point['dust_word'], point['native_counts']['actors'])
                          for point in (before, asteroid, settled)], [(839, 0, 0, 193), (840, 1, 10, 188), (840, 0, 10, 184)])
        self.assertEqual([(row['name'], row['tile_xy']) for row in asteroid['removed_city_sites']],
                         [("Hero's Waypoint", [28, 28]), ('Parade Ground', [32, 28]),
                          ('Fort Superiority', [24, 28]), ('Defiance Freehold', [28, 32])])
        self.assertEqual(len(asteroid['contour_changes']), 25)
        self.assertIn({'tile_xy': [28, 28], 'before': 64, 'after': 68}, asteroid['contour_changes'])
        self.assertTrue(asteroid['uninterrupted_contour_sites_match'])
        for name, title, bounds, click in (
            ('refinery-completion', 'OPERATIONS DIRECTOR', [182, 488, 840, 508], [511, 498]),
            ('asteroid', 'CHIEF PLANETOLOGIST', [182, 422, 840, 442], [511, 432]),
        ):
            checkpoint = self.points[name]
            elements = contract.elements(checkpoint)
            self.assertEqual(elements['title']['label'], title)
            self.assertEqual(elements['ok']['bounds'], bounds)
            self.assertEqual(checkpoint['acknowledgment']['click_viewport_point'], click)
        self.assertTrue(all(point['native_counts']['tiles'] == 1600 for point in self.points.values()))

    def test_wrong_modal_registry_and_contour_trace_are_rejected(self):
        wrong = deepcopy(self.output)
        wrong['trace'][-2]['native_turn'] = 839
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][-1]['registry_locations'][23] = 30
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)
        wrong = deepcopy(self.output)
        wrong['trace'][-2]['contour_changes'].pop()
        with self.assertRaises(ProtocolError):
            contract.validate(wrong, self.fixture)

    def test_location_index_includes_notice_ack_camera_and_asteroid_site(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        title, = (row for row in index if row['checkpoint'] == 'asteroid' and row.get('label') == 'CHIEF PLANETOLOGIST')
        self.assertEqual(title['bounds'], [430, 266, 590, 276])
        self.assertEqual(title['viewport_size'], [1024, 768])
        for checkpoint, xy in (('refinery-completion', [511, 498]), ('MY2939', [890, 584]),
                               ('asteroid', [511, 432]), ('asteroid', [28, 28]), ('MY2940', [17, 13])):
            self.assertTrue(any(row['checkpoint'] == checkpoint and row.get('point') == xy for row in index))


if __name__ == '__main__':
    unittest.main()
