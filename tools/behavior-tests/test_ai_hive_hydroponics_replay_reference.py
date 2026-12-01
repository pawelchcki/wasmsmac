"""Asset-free verification for the fresh original Hive Hydroponics variant."""

from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import locations
from protocol import ProtocolError
from state_trace import ai_hive_hydroponics_replay_contract as contract


OBSERVATION = (Path(__file__).with_name('state_trace') /
               'observations/smacx-gog-2.0-ai-hive-hydroponics-replay.json')


class HiveHydroponicsReplayTests(unittest.TestCase):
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
        selector = contract.elements(self.output['load']['selector'])
        self.assertEqual(selector['file-row']['bounds'], [359, 230, 664, 246])
        self.assertEqual(selector['file-row']['label'], 'TRACE900.SAV')
        contract.validate(self.output, self.fixture)

    def test_two_real_original_launches_bind_to_the_fresh_city(self):
        first, second = (self.points[key] for key in ('launch-1', 'launch-2'))
        self.assertEqual([(point['native_turn'], point['toward_native_turn'], point['launcher']['queue']['minerals'])
                          for point in (first, second)], [(907, 908, 37), (909, 910, 13)])
        for point in (first, second):
            c = point['launcher']['city']
            self.assertEqual((c['name'], c['native_slot'], c['owner_slot'], c['tile_xy']), ('Society Grid', 25, 2, [17, 13]))
            self.assertEqual(point['uninterrupted_builder']['queue']['tile'], [14, 60])
            self.assertEqual(contract.elements(point)['message-1']['bounds'], [389, 293, 723, 308])
            self.assertEqual(contract.elements(point)['ok']['bounds'], [182, 422, 840, 442])
        self.assertEqual([point['uninterrupted_builder']['native_turn'] for point in (first, second)], [906, 909])
        self.assertEqual([self.points[key]['alternate_site']['queue']['minerals'] for key in ('MY3007', 'MY3009')], [109, 85])

    def test_un_headquarters_attempt_and_original_stored_intakes(self):
        rows = [self.points[key] for key in ('MY3001', 'MY3007', 'MY3008', 'MY3009', 'MY3010', 'MY3011')]
        self.assertEqual([(p['queue']['project'], p['queue']['minerals'], p['builder_intake']['nutrients']) for p in rows],
                         [(-30, 80, 57), (-29, 40, 57), (-29, 76, 57), (-65, 32, 58), (-65, 68, 59), (-65, 104, 59)])
        self.assertEqual([p['alternate_site']['intake']['nutrients'] for p in rows], [67, 67, 70, 70, 71, 71])
        self.assertTrue(all(p['builder']['tile_xy'] == [14, 60] and p['builder']['native_slot'] == 3 for p in rows))
        self.assertTrue(all(p['builder_intake']['tile_xy'] == [14, 60] for p in rows))

    def test_only_hive_hydroponics_counter_changes_across_four_reports(self):
        reports = [self.points[key + '-summary'] for key in contract.REPORTS]
        baseline = reports[0]['satellite_rows']
        self.assertEqual([point['satellite_rows'][1]['counters']['hydroponics'] for point in reports], [0, 1, 2, 2])
        for point, count in zip(reports, (0, 1, 2, 2), strict=True):
            expected = deepcopy(baseline)
            expected[1]['counters']['hydroponics'] = count
            self.assertEqual(point['satellite_rows'], expected)
            self.assertEqual(contract.elements(point)['close']['bounds'], [513, 510, 759, 530])
            self.assertEqual(len([e for e in point['locations']['elements'] if e['id'].startswith('faction-')]), 42)

    def test_actual_city_census_variant_and_no_vehicle_input(self):
        first, after, end = [self.points[key] for key in ('MY3001', 'MY3002', 'MY3011')]
        old = {tuple(row['tile_xy']): row for row in first['city_sites']}
        new = {tuple(row['tile_xy']) for row in after['city_sites']}
        self.assertEqual(old.keys() - new, {(27, 5)})
        self.assertEqual(old[27, 5]['name'], 'Social Artery')
        self.assertEqual([p['native_counts']['cities'] for p in (first, after, end)], [41, 40, 40])
        self.assertEqual([p['native_counts']['actors'] for p in (first, after)], [280, 283])
        self.assertEqual([p['alternate_site']['city']['native_slot'] for p in (first, after, end)], [26, 25, 25])
        self.assertTrue(all('key_input' not in p for p in self.output['trace']))

    def test_repeat_retains_late_city_locations_and_scopes_ambient_fields(self):
        modal = self.points['perihelion-recession']
        late = self.points['MY3010']
        final = self.points['MY3011']
        self.assertTrue(all('actors' not in p['native_counts'] and 'actor_owner_counts' not in p
                            for p in (modal, late, final)))
        self.assertEqual([row['owner_slot'] for row in late['research']], list(range(1, 8)))
        self.assertEqual([row['owner_slot'] for row in final['research']], [1, 3, 4, 5, 6, 7])
        self.assertNotIn('player:2', final['faction_credits'])
        self.assertEqual({tuple(row['tile_xy']) for row in late['city_sites'] if 'population' not in row}, {(34, 8)})
        self.assertEqual({tuple(row['tile_xy']) for row in final['city_sites'] if 'population' not in row}, {(34, 8), (9, 13)})
        self.assertEqual({tuple(row['tile_xy']): row['owner_slot'] for row in late['city_sites']},
                         {tuple(row['tile_xy']): row['owner_slot'] for row in final['city_sites']})

    def test_wrong_launch_builder_and_wrong_summary_or_native_input_fail(self):
        mutations = (
            ('launch-1', lambda p: p['launcher']['city'].update(tile_xy=[14, 60])),
            ('after-launch-1-summary', lambda p: p['satellite_rows'][1]['counters'].update(hydroponics=0)),
            ('nano-chooser', lambda p: p['pointer_input'].update(click_viewport_point=[330, 275])),
        )
        for key, mutate in mutations:
            with self.subTest(key=key):
                wrong = deepcopy(self.output)
                mutate(next(p for p in wrong['trace'] if p['id'] == key))
                with self.assertRaises(ProtocolError):
                    contract.validate(wrong, self.fixture)

    def test_location_index_includes_launcher_controls_and_hive_cells(self):
        with TemporaryDirectory() as scratch:
            directory = Path(scratch)
            path = directory / 'state_trace/observations' / OBSERVATION.name
            path.parent.mkdir(parents=True)
            copyfile(OBSERVATION, path)
            index = list(locations(directory, ('rectangle', 'point')))
        self.assertTrue(any(row['checkpoint'] == 'after-launch-2-summary' and row.get('label') == '2' and
                            row.get('bounds') == [368, 175, 373, 184] and row['viewport_size'] == [1024, 768]
                            for row in index))
        for phase, xy in (('launch-1', [511, 432]), ('launch-1', [17, 13]), ('nano-chooser', [511, 275]),
                          ('MY3009', [890, 584]), ('final-summary', [636, 520]), ('final-closed', [14, 60])):
            self.assertTrue(any(row['checkpoint'] == phase and row.get('point') == xy for row in index))
        clicks = [row for row in index if row['pointer'].endswith('/pointer_input/click_viewport_point')]
        expected = {
            f'/observations/0/output/trace/{i}/pointer_input/click_viewport_point': (
                stage['id'], stage['pointer_input']['click_viewport_point'])
            for i, stage in enumerate(self.output['trace']) if 'pointer_input' in stage
        }
        self.assertEqual(len(clicks), 31)
        self.assertEqual({row['pointer']: (row['checkpoint'], row['point']) for row in clicks}, expected)
        self.assertTrue(all(row['viewport_size'] == [1024, 768] for row in clicks))


if __name__ == '__main__':
    unittest.main()
