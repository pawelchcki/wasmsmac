"""Verify the repeated original compact Retire warning and active-design outcome."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import VIEWPORT_SPACE, walk_geometry
from ui.workshop_quote_locations_contract import contains


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/crossfire-workshop-retirement.json'
RECORD = UI / 'observations/smacx-gog-2.0-crossfire-workshop-retirement.json'
FUNDED = UI / 'observations/smacx-gog-2.0-crossfire-workshop-upgrade.json'
OBSOLETE = UI / 'observations/smacx-gog-2.0-crossfire-workshop-obsolete.json'
WORLD_FIELDS = ('world', 'cities', 'energy', 'editor', 'prototypes')


class CrossfireWorkshopRetirementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.out, = validate_observations(cls.record, suite).values()
        cls.trace = {row['id']: row for row in cls.out['trace']}
        spec = suite['cases'][0]['input']
        cls.steps = {row['id']: row for row in spec['steps']}

    def native(self, phase):
        return self.trace[phase]['native']

    def paint(self, phase):
        return self.trace[phase]['paint']

    def elements(self, phase):
        return {row['id']: row for row in self.paint(phase)['elements']}

    def assert_hit(self, phase, identity, successor):
        x, y = self.steps[successor]['action']
        left, top, right, bottom = self.elements(phase)[identity]['bounds']
        self.assertTrue(left <= x < right and top <= y < bottom)

    def test_two_original_runs_match_the_funded_compact_source_unit(self):
        reference = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((reference['executable_sha256'], reference['engine_version']),
                         (EXECUTABLE_SHA256, 'wine-11.20'))
        self.assertEqual(self.out['desktop'], {'current': [800, 600], 'maximum': [800, 600]})
        self.assertEqual(reference['funded_reference_sha256'], sha256(FUNDED.read_bytes()).hexdigest())
        self.assertEqual(list(self.trace), ['hold-turn', 'built-design', *self.steps])
        self.assertEqual(len(self.trace), 13)
        original = read_json(FUNDED)
        self.assertEqual(reference['gaian_source'], original['reference']['gaian_source'])
        prefix = original['observations'][0]['output']['trace'][:17]
        self.assertEqual(self.out['matched_prefix'], [row['id'] for row in prefix])
        old = {row['id']: row['native'] for row in prefix}
        self.assertEqual(self.native('hold-turn'), old['hold-turn'])
        self.assertEqual(self.native('built-design'), old['built-design'])
        baseline = self.native('built-design')
        self.assertEqual([player['id'] for player in baseline['world']['players']], list(range(1, 8)))
        unit = next(row for row in baseline['world']['units'] if row['runtime_id'] == 7)
        self.assertEqual((unit['owner'], unit['home_base_id'], unit['x'], unit['y'], unit['prototype_id']),
                         (1, 0, 19, 67, 66))

    def test_warning_rectangles_reset_focus_and_cancel_preserve_world(self):
        expected = {
            'warning': [134, 171, 665, 428],
            'warning-inset': [141, 178, 658, 423],
            'heading': [147, 184, 652, 208],
            'caption': [341, 191, 457, 201],
            'illustration': [148, 212, 348, 332],
            'message': [351, 212, 652, 272],
            'message-line-0': [358, 218, 590, 232],
            'message-line-1': [357, 235, 618, 249],
            'message-line-2': [357, 252, 437, 263],
            'decline': [153, 343, 644, 362],
            'decline-label': [157, 347, 226, 358],
            'confirm': [153, 365, 644, 384],
            'confirm-label': [157, 369, 329, 383],
            'ok': [153, 393, 644, 413],
            'ok-label': [389, 397, 408, 409],
        }
        baseline = self.native('built-design')
        for phase, key, selected in (('request', 'decline', 0), ('request-again', 'decline', 0),
                                      ('focus-retire', 'confirm', 1)):
            with self.subTest(phase=phase):
                self.assertEqual(self.native(phase), dict(baseline, modal_state=2))
                paint = self.paint(phase)
                self.assertEqual((paint['size'], paint['space']), ([800, 600], VIEWPORT_SPACE))
                self.assertEqual((paint['selected_index'], paint['disbanded_units_named']), (selected, 1))
                items = self.elements(phase)
                self.assertEqual({name: row['bounds'] for name, row in items.items() if name != 'choice-focus'},
                                 expected)
                self.assertEqual(items['choice-focus']['parent'], key)
                self.assertEqual(items['choice-focus']['bounds'], expected[key])
                self.assertEqual([name for name in ('decline', 'confirm') if items[name]['selected']], [key])
                self.assertEqual(items['caption']['label'], 'CHIEF ENGINEER')
                self.assertEqual(items['decline-label']['label'], 'NEVER MIND.')
                self.assertEqual(items['confirm-label']['label'], 'RETIRE "LASER INFANTRY" DESIGN.')
                self.assertIn('1 UNIT OF THAT TYPE', items['message-line-1']['label'])
                for item in items.values():
                    self.assertTrue(contains([0, 0, 800, 600], item['bounds']))
                    if item['parent']:
                        self.assertTrue(contains(items[item['parent']]['bounds'], item['bounds']))
        self.assertEqual(self.paint('request'), self.paint('request-again'))
        self.assertEqual(self.native('cancel'), baseline)
        self.assertEqual(self.paint('cancel')['preview'], self.paint('built-design')['preview'])
        self.assert_hit('built-design', 'retire', 'request')
        self.assert_hit('cancel', 'retire', 'request-again')

    def test_confirm_removes_only_source_unit_and_design_and_replaces_project(self):
        before = self.native('built-design')
        expected = deepcopy({key: before[key] for key in WORLD_FIELDS})
        expected['world']['units'] = [row for row in expected['world']['units'] if row['runtime_id'] != 7]
        expected['world']['bases'][0]['project_id'] = -69
        expected['cities'][0]['current'] = -69
        expected['prototypes'] = [row for row in expected['prototypes'] if row['slot'] != 66]
        confirmed = self.native('confirm')
        self.assertEqual({key: confirmed[key] for key in WORLD_FIELDS}, expected)
        self.assertEqual((confirmed['draft']['slot'], confirmed['draft']['weapon_id']), (66, 0))
        self.assertEqual(confirmed['world']['turn'], 2)
        self.assertEqual(confirmed['map_selection'], {'mode': 1, 'unit_runtime_id': -1})
        self.assertEqual(confirmed['world']['bases'][0]['raw_minerals'], 0)
        self.assertEqual(confirmed['cities'][0]['waiting'], [])
        self.assertEqual(confirmed['energy']['1'], 112)
        self.assertEqual(self.paint('confirm')['preview']['preview_name'], 'SCOUT INFANTRY')
        self.assertEqual(self.paint('confirm')['preview']['cost_minerals'], 8)
        self.assertTrue(self.elements('confirm')['roster-5']['selected'])
        self.assertFalse(self.elements('confirm')['roster-5']['occupied'])
        self.assert_hit('confirm', 'done', 'leave-workshop')

    def test_done_advances_one_year_then_city_and_workshop_preserve_the_world(self):
        advanced = self.native('leave-workshop')
        self.assertEqual(advanced['world']['turn'], 3)
        self.assertEqual(advanced['map_selection'], {'mode': 0, 'unit_runtime_id': -1})
        self.assertEqual(advanced['energy'], {'1': 114, '2': 11, '3': 12, '4': 106, '5': 11, '6': 12, '7': 12})
        self.assertEqual(self.elements('leave-workshop')['year']['label'], 'MISSION YEAR 2103')
        self.assertEqual(self.elements('leave-workshop')['map-project']['label'], '(STOCKPILE ENERGY)')
        self.assertEqual(self.elements('leave-workshop')['map-project']['bounds'], [383, 249, 480, 260])
        self.assert_hit('leave-workshop', 'map-base-art', 'city-after')
        for phase in ('city-after', 'picker-after', 'close-picker', 'close-city', 'reopen-workshop'):
            self.assertEqual({key: self.native(phase)[key] for key in WORLD_FIELDS},
                             {key: advanced[key] for key in WORLD_FIELDS})
        self.assertEqual(self.native('reopen-workshop')['draft'], self.native('confirm')['draft'])
        self.assertEqual(self.paint('reopen-workshop')['roster'], self.paint('confirm')['roster'])
        self.assertNotIn('3. LASE', [row['label'] for row in self.paint('reopen-workshop')['roster']])

    def test_stockpile_city_and_picker_visible_state(self):
        city = self.elements('city-after')
        self.assertEqual((city['project-line-0']['label'], city['project-line-1']['label']), ('STOCKPILE', 'ENERGY'))
        self.assertEqual(city['project-line-0']['bounds'], [36, 475, 101, 484])
        self.assertEqual(city['project-line-1']['bounds'], [47, 489, 91, 498])
        self.assertEqual(city['energy-value']['bounds'], [116, 318, 136, 327])
        self.assertFalse(self.paint('city-after')['turn_estimate_visible'])
        self.assert_hit('city-after', 'city-change', 'picker-after')
        picker = self.paint('picker-after')
        earlier = read_json(OBSOLETE)['observations'][0]['output']['trace']
        before = next(row['paint']['picker']['options'] for row in earlier if row['id'] == 'picker-before')
        self.assertEqual([row['id'] for row in picker['picker']['options']], [row['id'] for row in before if row['id'] != 66])
        self.assertEqual(picker['picker']['selected_index'], 4)
        slots = self.elements('picker-after')
        self.assertEqual([name for name, row in slots.items() if row['role'] == 'option' and row['selected']],
                         ['production-4'])
        self.assertEqual(slots['production-4']['native_id'], 69)
        self.assertEqual(slots['production-focus']['bounds'], [605, 5, 735, 108])
        self.assertEqual(slots['production-4-detail-0']['label'], '1 ENERGY PER TURN')
        self.assertEqual(slots['production-4-detail-1']['label'], 'MINERALS TO ENERGY')
        self.assertEqual(sum(row['role'] == 'option' for row in slots.values()), 15)

    def test_location_index_preserves_the_dialog_and_reopened_project_rectangles(self):
        scopes = [scope for _, _, _, phase, scope, _ in walk_geometry(self.out, {'rectangle'}) if phase == 'request']
        self.assertEqual(scopes, [VIEWPORT_SPACE] * 16)
        self.assertTrue(any(phase == 'picker-after' and label == 'STOCKPILE ENERGY' and scope == VIEWPORT_SPACE
                            for _, _, label, phase, scope, _ in walk_geometry(self.out, {'rectangle'})))


if __name__ == '__main__':
    unittest.main()
