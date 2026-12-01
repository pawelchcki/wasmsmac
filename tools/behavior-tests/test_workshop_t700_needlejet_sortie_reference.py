"""Check the exact original Fusion Needlejet sortie and ordinary home refueling."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, UNSPECIFIED, VIEWPORT_SPACE, locations

ROOT = Path(__file__).resolve().parent
CASES = ROOT / 'state_trace/cases'
RECORDS = ROOT / 'state_trace/observations'
SLUG = 'workshop-t700-needlejet-sortie'
PHASES = ('sortie-born', 'one-east', 'returned-oak', 'turn-cancel-focused', 'turn-yes-focused', 'home-refueled')


class WorkshopT700NeedlejetSortieTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES / f'{SLUG}.json')
        cls.case, = suite['cases']
        cls.archive = read_json(RECORDS / f'smacx-gog-2.0-{SLUG}.json')
        cls.output = validate_observations(cls.archive, suite)[cls.case['id']]
        cls.points = {row['id']: row for row in cls.output['trace']}

    def test_exact_frozen_production_source_and_original_birth_boundary(self):
        self.assertEqual(self.archive['repeat'], 2)
        self.assertEqual(self.archive['reference']['executable_sha256'],
                         '01901cbf7196b0c5d0df9540a029520f5df8fd9a6b343deef8b5663872805fcf')
        self.assertEqual(self.archive['reference']['source_save_sha256'], self.case['input']['save_sha256'])
        original = RECORDS / 'smacx-gog-2.0-workshop-t700-needlejet-production.json'
        self.assertEqual(self.output['verified_production_prefix']['archive_sha256'], sha256(original.read_bytes()).hexdigest())
        self.assertEqual(self.output['verified_production_prefix']['archive_sha256'], self.case['input']['production_archive_sha256'])
        previous = read_json(original)['observations'][0]['output']['trace']
        self.assertEqual(self.output['verified_production_prefix']['phases'], [row['id'] for row in previous])
        self.assertEqual(tuple(self.points), PHASES)
        for field in ('world', 'native_design_registry', 'cities', 'all_faction_energy', 'aircraft'):
            self.assertEqual(self.points['sortie-born'][field], previous[-1][field])

    def test_native_movement_painted_range_and_raw_tile_occupant_field(self):
        born, east, west = (self.points[key] for key in PHASES[:3])
        self.assertEqual(born['input'], {'control': 'keypad-east', 'key': 'KP_Right'})
        self.assertEqual(east['input'], {'control': 'keypad-west', 'key': 'KP_Left'})
        self.assertEqual([point['hud_values'] for point in (born, east, west)], [
            {'moves': moves, 'fuel': [fuel, 24], 'fuel_color_rgb': [0, 255, 0]}
            for moves, fuel in ((12, 24), (11, 23), (10, 22))])
        initial, = born['aircraft']
        self.assertEqual(east['aircraft'], [{**initial, 'x': 6, 'movement_spent': 3}])
        self.assertEqual(west['aircraft'], [{**initial, 'movement_spent': 6}])
        for point in (east, west):
            same = born['world']['native']
            self.assertEqual(point['world']['native'], {**same, 'units': [point['aircraft'][0] if unit['runtime_id'] == 106
                                                                          else unit for unit in same['units']]})
            self.assertEqual(point['all_faction_energy'], born['all_faction_energy'])
            self.assertEqual(point['world']['queues'], born['world']['queues'])
        self.assertEqual([point['local_tiles'][1]['occupant_slot'] for point in self.output['trace']], [7, 1, 1, 1, 1, 1])
        self.assertEqual(east['local_tiles'][1]['items'] ^ born['local_tiles'][1]['items'], 2)
        self.assertEqual(west['local_tiles'][1]['items'], born['local_tiles'][1]['items'])
        self.assertFalse(any((unit['x'], unit['y']) == (6, 38) for unit in west['world']['native']['units']))

    def test_original_turn_confirmation_is_inert_until_ok_and_aircraft_refuels(self):
        west, cancel, yes, end = [self.points[key] for key in PHASES[2:]]
        self.assertEqual(west['input'], {'control': 'turn-complete', 'click_viewport_point': [890, 584]})
        self.assertEqual(cancel['input'], {'control': 'yes', 'click_viewport_point': [400, 373]})
        self.assertEqual(yes['input'], {'control': 'ok', 'click_viewport_point': [511, 402]})
        for point, expected in ((cancel, 'cancel'), (yes, 'yes')):
            self.assertEqual((point['native_turn'], point['modal']), (707, 1))
            self.assertEqual([row['id'] for row in point['locations']['elements'] if row.get('selected')], [expected])
            self.assertEqual(point['world'], {**west['world'], 'diplomacy': {**west['world']['diplomacy'], 'modal': 1}})
            self.assertEqual(point['hud_values'], west['hud_values'])
        self.assertEqual((end['native_turn'], end['modal']), (708, 0))
        self.assertEqual(end['world']['selection'], {'mode': 1, 'selected_native_slot': 101})
        self.assertEqual(end['aircraft'], [{**west['aircraft'][0], 'runtime_id': 101, 'movement_spent': 0}])
        self.assertEqual(end['hud_values'], {'moves': 12, 'fuel': [24, 24], 'fuel_color_rgb': [0, 255, 0]})
        self.assertEqual(end['all_faction_energy'], {**west['all_faction_energy'], 'player:1': 203, 'player:2': 263})
        self.assertEqual(end['cities']['oak'], {**west['cities']['oak'], 'minerals': 1})
        self.assertEqual(end['cities']['children'], west['cities']['children'])

    def test_complete_native_world_and_observed_rival_turn_change(self):
        outcome = self.output['outcome']
        self.assertEqual(outcome['rival_technology_acquired'], [21])
        mound = outcome['rival_mound_project']
        self.assertEqual((mound['base_slot'], mound['owner'], mound['tile'], mound['project'], mound['minerals']),
                         (23, 2, [23, 5], 164, 51))
        design, = [change for change in outcome['registry_changes_during_turn'] if change['slot'] == 164]
        self.assertEqual((design['before']['name'], design['after']['name']), ('Super Quantum Formers', 'Grav Quantum Artillery'))
        for point in self.output['trace']:
            world = point['world']
            self.assertEqual([row['id'] for row in world['native']['players']], list(range(1, 8)))
            self.assertEqual(set(point['all_faction_energy']), {f'player:{owner}' for owner in range(1, 8)})
            self.assertEqual(len(point['standing_speeders']), 5)
            for group in ('units', 'bases'):
                self.assertEqual([(row['runtime_id'], row['owner'], [row['x'], row['y']])
                                  for row in world['native'][group]], [(row['native_slot'], row['owner'], row['tile'])
                                  for row in world['entity_locations'][group]])
        last = self.points['home-refueled']['world']['native']['units']
        self.assertFalse(any((row['owner'], row['prototype_id']) == (2, 164) for row in last))

    def test_rendered_confirmation_and_projected_location_lookup(self):
        entries = [row for row in locations(ROOT, ('rectangle', 'point')) if row['case'] == self.case['id']]
        self.assertTrue(entries)
        for row in entries:
            self.assertNotEqual(row['space'], UNSPECIFIED, row['pointer'])
            if row['space'] == VIEWPORT_SPACE:
                self.assertEqual(row['viewport_size'], [1024, 768], row['pointer'])
        controls = {(row['checkpoint'], row['label'], tuple(row['bounds'])) for row in entries if row['kind'] == 'rectangle'}
        self.assertIn(('turn-cancel-focused', 'CANCEL.', (272, 340, 749, 360)), controls)
        self.assertIn(('turn-yes-focused', 'YES, END THE TURN.', (272, 362, 749, 382)), controls)
        self.assertIn(('turn-yes-focused', 'OK', (272, 392, 749, 412)), controls)
        for phase, fuel in (('one-east', '23/24'), ('returned-oak', '22/24'), ('home-refueled', '24/24')):
            self.assertIn((phase, fuel, (45, 712, 75, 721)), controls)
        clicks = {row['pointer']: (row['checkpoint'], row['label'], row['point'])
                  for row in entries if row['pointer'].endswith('/input/click_viewport_point')}
        self.assertEqual(clicks, {
            '/observations/0/output/trace/2/input/click_viewport_point': ('returned-oak', 'turn-complete', [890, 584]),
            '/observations/0/output/trace/3/input/click_viewport_point': ('turn-cancel-focused', 'yes', [400, 373]),
            '/observations/0/output/trace/4/input/click_viewport_point': ('turn-yes-focused', 'ok', [511, 402]),
        })
        projected = {tuple(row['point']) for row in entries if row['kind'] == 'point' and row['space'] == VIEWPORT_SPACE}
        self.assertTrue({(528, 312), (624, 312)} <= projected)
        self.assertTrue(any(row['checkpoint'] == 'one-east' and row['space'] == MAP_TILE and row['point'] == [6, 38]
                            for row in entries))


if __name__ == '__main__':
    unittest.main()
