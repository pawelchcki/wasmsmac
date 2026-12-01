"""Asset-free checks for the original MY2733 Doctor assignment and continuation."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_late_riot_remedy_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-late-riot-remedy.json')


class LateRiotRemedyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(contract.CASES)
        case, = suite['cases']
        cls.fixture = case['input']
        cls.record = read_json(OBSERVATION)
        cls.output = validate_observations(cls.record, suite)[case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_pinned_original_two_fresh_trace630_loads(self):
        metadata = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(metadata['engine_version'], 'wine-11.20')
        self.assertEqual(metadata['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(metadata['replay_source'], self.fixture['save'])
        self.assertEqual(self.output['prefix']['sha256'], self.fixture['prior_observation_sha256'])
        contract.validate(self.output, self.fixture)

    def test_actual_worker_to_doctor_focus_and_confirmation(self):
        before, opened, focused = (self.points[key] for key in ('before-worker', 'jobs', 'doctor-selected'))
        self.assertEqual(before['input']['click_viewport_point'], [289, 652])
        self.assertEqual(opened['input'], {'control': 'doctor', 'click_viewport_point': [260, 392]})
        self.assertEqual(focused['input'], {'control': 'ok', 'click_viewport_point': [360, 449]})
        for point, expected in ((opened, 'worker'), (focused, 'doctor')):
            controls = {item['id']: item for item in point['locations']['elements']}
            self.assertEqual({name for name, item in controls.items() if item.get('selected')}, {expected})
            self.assertEqual(controls['doctor']['bounds'], [212, 383, 809, 403])
            self.assertEqual(controls['doctor-effect']['label'], '+2 PSYCH')
            self.assertEqual(controls['ok']['bounds'], [213, 441, 508, 461])

    def test_native_doctor_applies_only_after_acknowledgment(self):
        rows = [self.points[key]['gaian_cities'][0] for key in ('before-worker', 'doctor-selected', 'doctor-confirmed')]
        self.assertEqual([city['population'] for city in rows], [8, 8, 8])
        self.assertEqual([city['workers'] for city in rows], [8, 8, 7])
        self.assertEqual([city['worked_mask'] for city in rows], [511, 511, 255])
        self.assertEqual([city['doctor_codes'] for city in rows], [[], [], [1]])
        self.assertEqual([city['facilities'] for city in rows], [[1, 3, 24]] * 3)

    def test_original_next_turn_reports_riot_ended(self):
        settled = self.points['MY2734']
        item, = (element for element in settled['locations']['elements'] if element['id'] == 'riot-ended')
        self.assertEqual(item['label'], "THE DRONE RIOTS AT GAIA'S LANDING HAVE ENDED.")
        self.assertEqual(item['bounds'], [293, 589, 551, 599])
        self.assertEqual((settled['native_turn'], settled['modal'], settled['gaian_cities'][0]['doctor_codes']),
                         (634, 0, [1]))

    def test_fresh_my2737_outcome_keeps_cities_and_actual_unit_locations(self):
        final = self.points['MY2737']
        self.assertEqual([(row['tile_xy'], row['population'], row['doctor_codes']) for row in final['gaian_cities']],
                         [([19, 67], 8, [1]), ([13, 67], 7, [1])])
        self.assertEqual(final['watched_tile'], {'tile_xy': [5, 29], 'unit_counts': []})
        self.assertEqual({tuple(row['tile_xy']) for row in final['gaian_units']},
                         {(19, 67), (17, 67), (13, 67), (23, 67)})
        self.assertEqual(sum(row['count'] for row in final['gaian_units']), 8)
        self.assertEqual([row['native_slot'] for row in final['factions'] if row['alive']], [1, 2, 7])

    def test_wrong_specialist_or_unexpected_year_is_rejected(self):
        invalid = deepcopy(self.output)
        invalid['trace'][3]['gaian_cities'][0]['doctor_codes'] = [2]
        with self.assertRaises(ProtocolError):
            contract.validate(invalid, self.fixture)
        changed = deepcopy(self.output)
        changed['trace'][-1]['native_turn'] += 1
        with self.assertRaises(ProtocolError):
            contract.validate(changed, self.fixture)

    def test_location_index_includes_job_and_riot_and_world_points(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        for stage, label, bounds in (('jobs', 'DOCTOR', [212, 383, 809, 403]),
                                     ('MY2734', "THE DRONE RIOTS AT GAIA'S LANDING HAVE ENDED.", [293, 589, 551, 599])):
            item, = (row for row in index if row['checkpoint'] == stage and row['label'] == label
                     and row.get('bounds') == bounds)
            self.assertEqual(item['viewport_size'], [1024, 768])
        self.assertTrue(any(row['checkpoint'] == 'MY2737' and row.get('point') == [19, 67]
                            and row['space'] == 'original-map-tile' for row in index))


if __name__ == '__main__':
    unittest.main()
