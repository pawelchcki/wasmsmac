"""Asset-free checks for the original MY2691–MY2698 Command Nexus race."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_late_nexus_race_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-late-nexus-race.json')


class LateNexusRaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_pinned_original_two_fresh_trace590_loads(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(metadata['primary_seal'], self.fixture['primary_seal'])
        contract.validate(self.output, self.fixture)

    def test_native_rival_identity_and_queues(self):
        for point in self.points.values():
            self.assertEqual([(city['native_slot'], city['owner_slot'], city['name'], city['tile_xy'])
                              for city in point['rivals']],
                             [(2, 7, 'Morgan Industries', [37, 53]), (4, 2, 'New Jerusalem', [9, 13])])
            self.assertTrue(all(not city['waiting'] for city in point['rivals']))
            self.assertEqual([slot['native_slot'] for slot in point['factions'] if slot['alive']], [1, 2, 7])

    def test_original_lal_authorization_precedes_ordinary_settlement(self):
        old, pending, after = (self.points[key] for key in ('MY2693', 'lal-authorizes-nexus', 'MY2694'))
        self.assertEqual((old['native_turn'], pending['native_turn'], pending['pending_toward'], after['native_turn']),
                         (593, 593, 2694, 594))
        self.assertEqual([point['modal'] for point in (old, pending, after)], [0, 1, 0])
        self.assertEqual(pending['input'], {'control': 'ok', 'click_viewport_point': [511, 432]})
        self.assertEqual([(pt['rivals'][0]['project'], pt['rivals'][0]['minerals']) for pt in (old, pending, after)],
                         [(478, 69), (-71, 9), (-71, 9)])
        self.assertEqual(pending['project']['location_slot'], -1)

    def test_native_installation_and_both_follow_on_queues(self):
        old, pending, after = (self.points[key] for key in ('MY2697', 'command-nexus-completion', 'MY2698'))
        self.assertEqual((old['native_turn'], pending['native_turn'], pending['pending_toward'], after['native_turn']),
                         (597, 597, 2698, 598))
        self.assertEqual([point['modal'] for point in (old, pending, after)], [0, 1, 0])
        self.assertEqual(pending['input'], {'control': 'ok', 'click_viewport_point': [511, 498]})
        self.assertEqual(old['project']['location_slot'], -1)
        self.assertEqual(pending['project'], {'index': 1, 'name': 'The Command Nexus', 'location_slot': 4,
                                               'tile_xy': [9, 13], 'owner_slot': 2})
        self.assertEqual(pending['project'], after['project'])
        queues = [[(city['project'], city['minerals']) for city in point['rivals']] for point in (old, pending, after)]
        self.assertEqual(queues, [[(-71, 39), (-71, 197)], [(-71, 39), (-71, 8)], [(478, 56), (128, 8)]])

    def test_unbuilt_slot_is_directly_read_through_last_settled_prebuild_year(self):
        points = list(self.points.values())
        when = next(index for index, point in enumerate(points) if point['id'] == 'command-nexus-completion')
        self.assertEqual(len(points), 11)
        self.assertTrue(all(point['project']['location_slot'] == -1 for point in points[:when]))
        self.assertTrue(all(point['project']['location_slot'] == 4 for point in points[when:]))

    def test_missing_rival_or_unexpected_year_is_rejected(self):
        missing = deepcopy(self.output)
        missing['trace'][-1]['rivals'].pop()
        with self.assertRaises(ProtocolError):
            contract.validate(missing, self.fixture)
        changed = deepcopy(self.output)
        changed['trace'][-1]['native_turn'] += 1
        with self.assertRaises(ProtocolError):
            contract.validate(changed, self.fixture)

    def test_location_index_includes_distinct_ok_controls_and_installation(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for stage, bounds in (('lal-authorizes-nexus', [182, 422, 840, 442]),
                              ('command-nexus-completion', [182, 488, 840, 508])):
            button, = (item for item in index if item['checkpoint'] == stage and item['label'] == 'OK'
                       and item.get('bounds') == bounds)
            self.assertEqual(button['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'MY2698' and row.get('point') == [9, 13]
                            and row['space'] == 'original-map-tile' for row in index))


if __name__ == '__main__':
    unittest.main()
