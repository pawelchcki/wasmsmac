"""Verify original compact production Help reaches the selected Workshop recipe."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/crossfire-workshop-context-help.json'
RECORD = UI / 'observations/smacx-gog-2.0-crossfire-workshop-context-help.json'
AUTHORED = UI / 'observations/smacx-gog-2.0-crossfire-workshop-named-done-cancel.json'


class OriginalCompactWorkshopContextHelpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.record = read_json(RECORD)
        prior = read_json(AUTHORED)
        cls.out, = validate_observations(cls.record, suite).values()
        cls.trace = {row['id']: row for row in cls.out['trace']}
        cls.authored = {row['id']: row for row in prior['observations'][0]['output']['trace']}
        cls.author_reference = prior['reference']
        cls.spec = suite['cases'][0]['input']
        cls.steps = {step['id']: step for step in cls.spec['steps']}

    def paint(self, phase):
        return self.trace[phase]['paint']

    def native(self, phase):
        return self.trace[phase]['native']

    def elements(self, phase):
        return {row['id']: row for row in self.paint(phase)['elements']}

    def hit(self, phase, control, next_step):
        x, y = self.steps[next_step]['action']
        left, top, right, bottom = self.elements(phase)[control]['bounds']
        self.assertTrue(left <= x < right and top <= y < bottom)

    def test_original_source_and_prepared_named_offer(self):
        meta = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(meta['engine_version'], 'wine-11.20')
        self.assertEqual(meta['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(meta['author_reference_sha256'], sha256(AUTHORED.read_bytes()).hexdigest())
        for key in ('assets_sha256', 'map_sha256', 'gaian_source'):
            self.assertEqual(meta[key], self.author_reference[key])
        self.assertEqual(self.out['desktop'], {'current': [800, 600], 'maximum': [800, 600]})
        self.assertEqual(self.out['matched_route'], self.spec['matched_route'])
        self.assertEqual(list(self.trace), ['ray-focused', *self.steps])
        self.assertEqual(len(self.trace), 15)
        self.assertEqual(self.native('ray-focused'), self.authored['published-focus']['native'])
        self.assertEqual(self.paint('ray-focused'), self.authored['published-focus']['paint'])

    def test_both_city_buttons_open_the_same_focused_custom_design(self):
        self.hit('ray-focused', 'picker-help', 'ray-help')
        self.hit('ray-help-close', 'production-0', 'refocus-ray')
        self.hit('refocus-ray', 'picker-workshop', 'ray-workshop-button')
        original = self.elements('ray-focused')
        self.assertEqual(original['picker-help']['bounds'], [194, 332, 294, 352])
        self.assertEqual(original['picker-workshop']['bounds'], [297, 332, 397, 352])
        slot = self.authored['published-select-roster']['native']['draft']
        for phase in ('ray-help', 'ray-workshop-button', 'ray-weapon-return'):
            with self.subTest(phase=phase):
                self.assertEqual(self.native(phase)['draft'], slot)
                self.assertEqual(self.trace[phase]['presentation'], {'city_visible': False, 'picker_visible': False})
                self.assertEqual(self.paint(phase)['preview'], {
                    'preview_name': 'RAY SCOUT', 'cost_minerals': 16, 'prototype_status_visible': True,
                })
                items = self.elements(phase)
                self.assertTrue(items['roster-5']['selected'])
                self.assertEqual(items['roster-5']['label'], '3. RAY')
                self.assertEqual(items['inspected-weapon-name']['label'], 'LASER')
                self.assertEqual(items['inspected-weapon-strength']['label'], 'WEAPON 2')
                self.assertEqual(items['inspecting-previous']['label'], 'EXAMINING PREVIOUS')
                self.assertEqual(items['inspecting-context']['label'], 'DESIGN')
                self.assertEqual(items['prototype-complete']['label'], 'PROTOTYPE COMPLETE')
        self.assertEqual(self.paint('ray-help'), self.paint('ray-workshop-button'))

    def test_weapon_scroll_removes_painted_selection_with_native_laser_preserved(self):
        self.hit('ray-help', 'weapon-slot', 'ray-weapon')
        self.hit('ray-weapon', 'weapon-scroll-down', 'weapon-scroll-down')
        self.hit('weapon-scroll-down', 'weapon-scroll-up', 'weapon-scroll-up')
        for phase, top, highlight in (('ray-weapon', 49, [[0, 1]]), ('weapon-scroll-down', 129, []),
                                      ('weapon-scroll-up', 49, [])):
            with self.subTest(phase=phase):
                self.assertEqual(self.native(phase)['draft'], self.native('ray-help')['draft'])
                self.assertEqual(self.native(phase)['modal_state'], 2)
                self.assertEqual(self.paint(phase)['highlighted_weapon_cells'], highlight)
                items = self.elements(phase)
                self.assertEqual(items['weapon-scrollbar']['bounds'], [683, 20, 709, 336])
                self.assertEqual(items['weapon-scroll-up']['bounds'], [688, 28, 704, 41])
                self.assertEqual(items['weapon-scroll-down']['bounds'], [688, 314, 704, 327])
                self.assertEqual(items['weapon-scroll-thumb']['bounds'], [687, top, 705, top + 17])
                cards = [row for row in items.values() if 'row' in row and 'column' in row]
                self.assertEqual(len(cards), 20)
                self.assertEqual(sum(row['clipped'] for row in cards), 5)
        before = self.elements('ray-weapon')
        x, y = self.steps['ray-weapon']['hover']
        left, top, right, bottom = before['weapon-0-1']['bounds']
        self.assertTrue(left <= x < right and top <= y < bottom)
        lower = self.elements('weapon-scroll-down')
        after = self.elements('weapon-scroll-up')
        self.assertEqual(before['weapon-0-1-title']['label'], 'LASER')
        self.assertEqual(before['weapon-0-1-title']['bounds'], [275, 8, 307, 15])
        self.assertEqual(before['weapon-0-1-value']['label'], 'WEAPON 2')
        self.assertTrue(before['weapon-0-1']['selected'])
        self.assertIsNone(lower['weapon-0-1']['label'])
        self.assertEqual(lower['weapon-2-2-title']['label'], 'COLONY MODULE')
        self.assertEqual(lower['weapon-2-2-title']['bounds'], [355, 196, 445, 203])
        self.assertEqual(before['weapon-3-2-title']['bounds'], [355, 290, 445, 297])
        self.assertNotEqual(before['weapon-3-0-silhouette']['bounds'], lower['weapon-3-0-silhouette']['bounds'])
        self.assertEqual(after['weapon-0-1-title'], before['weapon-0-1-title'])
        self.assertFalse(after['weapon-0-1']['selected'])

    def test_stock_help_selects_scout_and_cancels_restore_colony_pod_focus(self):
        self.hit('workshop-button-close', 'production-3', 'scout-focus')
        self.hit('scout-focus', 'picker-help', 'scout-help')
        for opened, closed in (('ray-weapon-return', 'ray-help-close'),
                               ('ray-workshop-button', 'workshop-button-close'),
                               ('scout-help', 'scout-help-close')):
            self.hit(opened, 'cancel', closed)
            self.assertEqual(self.trace[closed]['presentation'], {'city_visible': True, 'picker_visible': True})
            self.assertEqual(self.paint(closed)['picker']['selected_index'], 4)
            self.assertEqual(self.elements(closed)['production-focus']['label'], 'COLONY POD')
            self.assertEqual(self.paint(closed)['picker']['options'], self.paint('ray-focused')['picker']['options'])
        scout = self.native('scout-help')['draft']
        self.assertEqual((scout['slot'], scout['weapon_id'], scout['custom_name']), (2, 0, ''))
        self.assertEqual(self.paint('scout-help')['preview'], {
            'preview_name': 'SCOUT PATROL', 'cost_minerals': 8, 'prototype_status_visible': False,
        })
        self.assertEqual(self.elements('scout-help')['inspecting-context']['label'], 'EXAMINING BASIC UNIT')
        self.assertEqual(self.elements('scout-help')['inspected-weapon-strength']['label'], 'WEAPON 1')

    def test_complete_native_world_and_city_production_survive_route(self):
        before = self.native('ray-focused')
        self.assertEqual([row['id'] for row in before['world']['players']], list(range(1, 8)))
        self.assertEqual(before['world']['turn'], 1)
        self.assertEqual(before['world']['bases'][0]['raw_minerals'], 13)
        self.assertEqual(before['cities'][0]['current'], 0)
        self.assertEqual(before['cities'][0]['waiting'], [])
        for phase, point in self.trace.items():
            self.assertFalse(point['datalinks_visible'])
            for key in ('world', 'cities', 'energy', 'editor', 'prototypes', 'map_selection'):
                self.assertEqual(point['native'][key], before[key], (phase, key))
        self.assertEqual(self.trace['return-city']['presentation'], {'city_visible': True, 'picker_visible': False})
        self.assertEqual(self.trace['return-map']['presentation'], {'city_visible': False, 'picker_visible': False})
        index = {(phase, label) for _, _, label, phase, space, _ in walk_geometry(self.out, {'rectangle'})
                 if space == VIEWPORT_SPACE and isinstance(label, str)}
        self.assertIn(('ray-focused', 'HELP'), index)
        self.assertIn(('scout-help', 'EXAMINING BASIC UNIT'), index)
        self.assertIn(('weapon-scroll-down', 'Weapon picker scroll position'), index)


if __name__ == '__main__':
    unittest.main()
