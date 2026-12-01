"""Check the exact original Rover Formers Sensor Array order and city-loss boundary."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, locations

ROOT = Path(__file__).resolve().parent
CASES = ROOT / 'state_trace/cases'
RECORDS = ROOT / 'state_trace/observations'
SLUG = 'thorny-vineyard-sensor'
SENSOR = 0x80000000
STEPS = ('born', 'moved-west', 'game-menu', 'terraform-menu', 'sensor-issued', 'cityless-next-turn')


class ThornyVineyardSensorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES / f'{SLUG}.json')
        cls.case, = suite['cases']
        cls.archive = read_json(RECORDS / f'smacx-gog-2.0-{SLUG}.json')
        cls.output = validate_observations(cls.archive, suite)[cls.case['id']]
        cls.points = {point['id']: point for point in cls.output['trace']}

    def test_exact_funded_birth_and_original_sensor_assignment(self):
        self.assertEqual(self.archive['repeat'], 2)
        reference = self.archive['reference']
        self.assertEqual(reference['executable_sha256'], '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(reference['source_save_sha256'], self.case['input']['save_sha256'])
        prefix = RECORDS / 'smacx-gog-2.0-thorny-vineyard-funded-production.json'
        proof = self.output['verified_funded_prefix']
        self.assertEqual(proof['archive_sha256'], sha256(prefix.read_bytes()).hexdigest())
        self.assertEqual(proof['archive_sha256'], self.case['input']['funded_archive_sha256'])
        self.assertEqual(proof['phases'][-1], 'born')
        self.assertEqual(tuple(self.points), STEPS)
        born, west, started = (self.points[key] for key in ('born', 'moved-west', 'sensor-issued'))
        self.assertEqual(born['input_key'], 'KP_Left')
        self.assertEqual([(point['former']['x'], point['former']['y'], point['former']['order_code'],
                           point['former']['work'], point['former']['movement_spent']) for point in (born, west, started)],
                         [(39, 37, 0, 0, 0), (37, 37, 0, 0, 3), (37, 37, 13, 2, 6)])
        self.assertEqual({(point['former']['runtime_id'], point['former']['owner'], point['former']['prototype_id'],
                           point['former']['home_base_id']) for point in (born, west, started)}, {(148, 1, 67, 45)})
        self.assertEqual((west['selection'], started['selection']),
                         ({'mode': 1, 'selected_native_slot': 148}, {'mode': 0, 'selected_native_slot': -1}))
        self.assertEqual(started['painted_work_remaining'], 4)
        terraform = self.points['terraform-menu']
        self.assertEqual(terraform['input']['control'], terraform['sensor_control'])
        row, = (element for element in terraform['locations']['elements'] if element['id'] == terraform['sensor_control'])
        self.assertTrue(row['enabled'])
        self.assertEqual((row['label'], row['bounds'], terraform['input']['click_viewport_point']),
                         ('CONSTRUCT SENSOR ARRAY (4 TURNS)', [140, 161, 491, 181], [315, 171]))

    def test_ordinary_next_year_city_and_actor_absence(self):
        ordered, next_year = (self.points[key] for key in ('sensor-issued', 'cityless-next-turn'))
        self.assertEqual((ordered['native_turn'], next_year['native_turn'], next_year['modal']), (644, 645, 0))
        self.assertIsNone(next_year['city'])
        self.assertIsNone(next_year['former'])
        self.assertEqual(next_year['existing_design'], ordered['existing_design'])
        self.assertTrue(next_year['existing_design']['prototyped'])
        self.assertEqual([(p['work_tile']['items'], p['work_tile']['territory_owner_slot']) for p in (ordered, next_year)],
                         [(0x20109402, 1), (0x20108400, -1)])
        self.assertEqual((next_year['home_tile']['items'], next_year['home_tile']['territory_owner_slot']),
                         (0x20108402, -1))
        self.assertTrue(all(not p['work_tile']['items'] & SENSOR for p in self.output['trace']))
        stack = next_year['gaian_units']
        self.assertEqual([unit['runtime_id'] for unit in stack], list(range(136, 145)))
        self.assertEqual(Counter(unit['prototype_id'] for unit in stack), {0: 3, 1: 1, 65: 5})
        self.assertEqual({(unit['x'], unit['y'], unit['home_base_id'], unit['order_code']) for unit in stack}, {(9, 33, -1, 0)})
        self.assertEqual(next_year['selection'], {'mode': 1, 'selected_native_slot': 136})
        old_slot = next(unit for unit in ordered['gaian_units'] if unit['runtime_id'] == 136)
        self.assertEqual((old_slot['prototype_id'], stack[0]['prototype_id']), (65, 0))
        self.assertEqual([q for q in next_year['world']['queues'] if q['owner'] == 1], [])

    def test_uninterrupted_destination_is_a_separate_actual_branch(self):
        outcome = self.output['outcome']
        old, lost = outcome['primary_comparison']
        self.assertEqual([row['year'] for row in (old, lost)], [2744, 2745])
        self.assertEqual([(row['project'], row['minerals']) for row in old['gaian_cities']], [(65, 4)])
        self.assertEqual(lost['gaian_cities'], [])
        self.assertEqual(Counter(row['prototype_id'] for row in lost['gaian_units']), {0: 3, 1: 1, 65: 5})
        self.assertEqual({(row['x'], row['y']) for row in lost['gaian_units']}, {(4, 38)})
        self.assertEqual(outcome['new_stack_tile'], [9, 33])
        self.assertIsNone(outcome['former_observed_next_turn'])
        self.assertFalse(outcome['sensor_observed_on_work_tile'])

    def test_complete_native_positions_and_measured_menu_locations(self):
        for point in self.output['trace']:
            world = point['world']
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertEqual(set(world['diplomacy']['relationships']), {f'player:{owner}' for owner in range(1, 8)})
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']])
                                  for row in world['native'][group]],
                                 [(row['native_slot'], row['owner'], row['tile'])
                                  for row in world['entity_locations'][group]])
        entries = [row for row in locations(ROOT, ('rectangle', 'point')) if row['case'] == self.case['id']]
        self.assertTrue(entries)
        for row in entries:
            self.assertNotEqual(row['space'], UNSPECIFIED, row['pointer'])
            if row['space'] == VIEWPORT_SPACE:
                self.assertEqual(row['viewport_size'], [1024, 768], row['pointer'])
        controls = {(row['checkpoint'], row['label'], tuple(row['bounds'])) for row in entries if row['kind'] == 'rectangle'}
        self.assertIn(('terraform-menu', 'CONSTRUCT SENSOR ARRAY (4 TURNS)', (140, 161, 491, 181)), controls)
        self.assertIn(('sensor-issued', 'TURNS TO GO: 4', (14, 726, 109, 735)), controls)
        self.assertIn(('cityless-next-turn', 'COLONY POD', (39, 642, 101, 651)), controls)
        self.assertTrue(any(row['checkpoint'] == 'cityless-next-turn' and row['space'] == MAP_TILE and row['point'] == [9, 33]
                            for row in entries))


if __name__ == '__main__':
    unittest.main()
