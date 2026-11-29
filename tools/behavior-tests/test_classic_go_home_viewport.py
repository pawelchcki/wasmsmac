"""Verify the original compact Classic Go to Home Base evidence without assets."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASE = 'classic-unspent-rover-go-to-ironholm-home-at-800-by-600'
CASES = UI / 'cases/classic-go-home-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-go-home-viewport.json'
ADAPTER = UI / 'classic_go_home_viewport_original.py'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = 'e01f379f1b49b0c7979f98ad606e537ee634dbf08cc0f74327afc40faf0422bd'
FINGERPRINT = 'aa3baa20b47603762c95050955a0c594a8660fb7eefaa7f928eb6fe9b176f6e9'


class ClassicGoHomeViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output = validate_observations(cls.record, cls.cases)[CASE]
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def layout(self, phase):
        return self.steps[phase]['locations']

    def elements(self, phase):
        return {e['id']: e for e in self.layout(phase)['elements']}

    def test_pair_and_actual_original_source(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(ref['executable_sha256'], CLASSIC)
        self.assertEqual(ref['kind'], 'original-executable')
        self.assertEqual(ref['engine_version'], 'wine-11.20')
        self.assertEqual(ref['contract'], self.cases['cases'][0]['algorithm'])
        self.assertEqual(ref['adapter_sha256'], FINGERPRINT)
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        self.assertEqual((self.output['size'], self.output['space']), ([800, 600], VIEWPORT_SPACE))
        self.assertEqual(self.output['source'], {
            'case': 'classic-conquer-rover-fresh-save-resume', 'launch_checkpoints': 7, 'save_checkpoints': 5,
            'executable_sha256': CLASSIC, 'bytes_preserved': True,
        })
        self.assertEqual(list(self.steps), [
            'map-loaded', 'unspent-field-rover', 'field-menu', 'go-home-command', 'ironholm-arrival',
            'set-home-command', 'ironholm-home-reaffirmed', 'map-after-home-menu-closed',
        ])

    def test_real_action_rows_and_resulting_ironholm_stack(self):
        for phase, label, key, bounds, count in (
            ('go-home-command', 'GO TO HOME BASE', 'SHIFT+G', [139, 405, 361, 419], 22),
            ('set-home-command', 'SET HOME BASE', 'CTRL+H', [139, 419, 361, 433], 23),
        ):
            view = self.layout(phase)
            elements = self.elements(phase)
            self.assertEqual(elements[view['home_command']]['label'], label)
            self.assertEqual(elements[view['home_command']]['bounds'], bounds)
            self.assertEqual(elements['home-shortcut-glyph']['label'], key)
            self.assertEqual(sum(e['role'] in {'menuitem', 'separator'} for e in elements.values()), count)
        self.assertEqual(self.layout('unspent-field-rover')['tile_xy'], [26, 20])
        self.assertEqual(self.elements('unspent-field-rover')['moves']['label'], 'MOVES: 2')
        for phase in ('ironholm-arrival', 'ironholm-home-reaffirmed', 'map-after-home-menu-closed'):
            view = self.layout(phase)
            elements = self.elements(phase)
            self.assertEqual(view['tile_xy'], [23, 21])
            self.assertEqual(view['rover_stack_slots'], [6, 7])
            self.assertTrue(elements['selected-card']['selected'])
            self.assertEqual(elements['selected-card']['bounds'], [209, 539, 274, 587])
            self.assertEqual(elements['moves']['label'], 'MOVES: 0 2/3')
            self.assertEqual(elements['orders']['label'], 'NO ORDERS')
            self.assertEqual(elements['home']['label'], 'IRONHOLM')
            self.assertIn('resident-rover', elements)
            self.assertIn('stack-city', elements)

    def test_only_the_traveling_rover_changes_and_its_home_stays_two(self):
        initial = self.steps['map-loaded']['world']
        self.assertEqual((len(initial['players']), len(initial['bases']), len(initial['units']),
                          len(initial['focus_tiles'])), (7, 6, 9, 3))
        traveled = deepcopy(initial)
        rover = traveled['units'][6]
        self.assertEqual((rover['x'], rover['y'], rover['home_slot'], rover['moves_spent'], rover['order']),
                         (26, 20, 2, 0, 0))
        self.assertEqual((initial['bases'][2]['name'], initial['units'][7]['x'], initial['units'][7]['y']),
                         ('Ironholm', 23, 21))
        rover.update(x=23, y=21, moves_spent=4, tile_offset_bytes=(24 * 21 + 23 // 2) * 44)
        after = False
        for phase, step in self.steps.items():
            after |= phase == 'ironholm-arrival'
            self.assertEqual(step['world'], traveled if after else initial, phase)
            self.assertEqual([(tile['x'], tile['y'], tile['base_present'], tile['unit_present'])
                              for tile in step['tiles']], [(26, 20, False, not after), (23, 21, True, True)], phase)

    def test_actual_moving_rover_samples_show_intermediate_and_order_clearing(self):
        self.assertEqual(self.steps['ironholm-arrival']['observed_route'], [
            {'tile_xy': [26, 20], 'order': 0, 'moves_spent': 0},
            {'tile_xy': [24, 20], 'order': 24, 'moves_spent': 3},
            {'tile_xy': [23, 21], 'order': 0, 'moves_spent': 4},
        ])

    def test_location_index_retains_actual_field_city_and_hud_positions(self):
        rects = list(walk_geometry(self.output, ('rectangle', 'point')))
        self.assertEqual(sum(row[0] == 'rectangle' and row[4] == VIEWPORT_SPACE for row in rects), 317)
        self.assertEqual(sum(row[0] == 'point' and row[4] == MAP_TILE for row in rects), 168)
        self.assertTrue(any(kind == 'rectangle' and label == 'Selected Rover card' and stage == 'ironholm-arrival'
                            and space == VIEWPORT_SPACE and value == [209, 539, 274, 587]
                            for kind, _, label, stage, space, value in rects))
        self.assertTrue(any(kind == 'point' and label == 'Tile (26,20)' and stage == 'go-home-command'
                            and space == MAP_TILE and value == [26, 20]
                            for kind, _, label, stage, space, value in rects))
        for kind, _, _, phase, space, value in rects:
            if kind == 'rectangle':
                left, top, right, bottom = value
                self.assertEqual(space, VIEWPORT_SPACE, phase)
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, value))


if __name__ == '__main__':
    unittest.main()
