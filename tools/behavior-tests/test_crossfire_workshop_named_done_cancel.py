"""Verify original compact Workshop publication of a named Laser design."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import VIEWPORT_SPACE, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/crossfire-workshop-named-done-cancel.json'
RECORD = UI / 'observations/smacx-gog-2.0-crossfire-workshop-named-done-cancel.json'
FUNDED = UI / 'observations/smacx-gog-2.0-crossfire-workshop-upgrade.json'
STOCK_OPTIONS = [65, 64, 2, 0, 69, 73]


class OriginalCompactWorkshopNamedDoneCancelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.record = read_json(RECORD)
        funded = read_json(FUNDED)
        cls.out, = validate_observations(cls.record, suite).values()
        cls.trace = {row['id']: row for row in cls.out['trace']}
        cls.funded = {row['id']: row for row in funded['observations'][0]['output']['trace']}
        cls.funded_reference = funded['reference']
        cls.spec = suite['cases'][0]['input']
        cls.steps = {step['id']: step for step in cls.spec['steps']}

    def native(self, phase):
        return self.trace[phase]['native']

    def paint(self, phase):
        return self.trace[phase]['paint']

    def elements(self, phase):
        return {row['id']: row for row in self.paint(phase)['elements']}

    def hit(self, phase, control, action):
        x, y = self.steps[action]['action']
        left, top, right, bottom = self.elements(phase)[control]['bounds']
        self.assertTrue(left <= x < right and top <= y < bottom)

    def test_frozen_original_opening_and_physical_dimensions(self):
        meta = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual(meta['executable_sha256'], EXECUTABLE_SHA256)
        self.assertEqual(meta['engine_version'], 'wine-11.20')
        self.assertEqual(meta['funded_reference_sha256'], sha256(FUNDED.read_bytes()).hexdigest())
        for key in ('gaian_source', 'map_sha256', 'assets_sha256'):
            self.assertEqual(meta[key], self.funded_reference[key])
        self.assertEqual(self.out['desktop'], {'current': [800, 600], 'maximum': [800, 600]})
        self.assertEqual(self.out['matched_prefix'], ['map', 'tour', 'workshop', 'weapon', 'laser'])
        self.assertEqual(list(self.trace), ['workshop', 'weapon', 'laser', *self.steps])
        self.assertEqual(len(self.trace), 27)
        for name in ('workshop', 'weapon', 'laser'):
            self.assertEqual(self.native(name), self.funded[name]['native'])

    def test_original_name_selection_typed_glyphs_caret_and_controls(self):
        for branch, earlier in (('cancel', 'laser'), ('done', 'done-laser')):
            with self.subTest(branch=branch):
                default, typed = f'{branch}-editor', f'{branch}-typed'
                self.hit(earlier, 'rename', default)
                open_dialog = self.elements(default)
                edit_dialog = self.elements(typed)
                self.assertEqual(open_dialog['editor']['bounds'], [167, 249, 633, 353])
                self.assertEqual(open_dialog['field']['bounds'], [177, 286, 621, 315])
                self.assertTrue(open_dialog['field']['focused'])
                self.assertEqual(open_dialog['name-selection']['bounds'], [226, 290, 308, 307])
                self.assertEqual(open_dialog['default-name']['label'], 'LASER INFANTRY')
                self.assertEqual(open_dialog['default-name']['bounds'], [227, 293, 305, 306])
                self.assertEqual(edit_dialog['name-text']['label'], 'RAY SCOUT')
                self.assertEqual(edit_dialog['name-text']['bounds'], [227, 293, 286, 307])
                self.assertEqual(edit_dialog['name-caret']['bounds'], [287, 290, 288, 307])
                self.assertTrue(edit_dialog['name-caret']['focused'])
                self.assertEqual(edit_dialog['editor-ok']['bounds'], [179, 323, 397, 343])
                self.assertEqual(edit_dialog['editor-cancel']['bounds'], [401, 323, 619, 343])
                self.hit(typed, 'editor-ok', f'{branch}-named')
                self.assertEqual(self.native(default)['draft']['custom_name'], '')
                self.assertEqual(self.native(typed), self.native(default))
                self.assertEqual(self.native(f'{branch}-named')['draft']['custom_name'], 'Ray Scout')
                self.assertEqual(self.paint(f'{branch}-named')['preview']['cost_minerals'], 16)

    def test_same_unapplied_design_cancels_or_publishes_its_single_native_row(self):
        self.assertEqual(self.native('cancel-named')['draft'], self.native('done-named')['draft'])
        self.assertEqual(self.native('cancel-named')['prototypes'], self.native('done-named')['prototypes'])
        self.assertEqual(self.elements('cancel-named')['cancel']['bounds'], [563, 347, 668, 367])
        self.assertEqual(self.elements('done-named')['done']['bounds'], [131, 347, 236, 367])
        self.hit('cancel-named', 'cancel', 'cancel-workshop')
        self.hit('done-named', 'done', 'publish')
        self.assertEqual(self.native('cancel-workshop')['draft'], None)
        self.assertEqual(self.native('done-workshop')['draft']['custom_name'], '')
        self.assertEqual(self.native('done-workshop')['draft']['weapon_id'], 0)
        native = self.native('publish')
        self.assertEqual(native['draft'], None)
        recipe, = [row for row in native['prototypes'] if row['slot'] == 66]
        self.assertEqual(recipe, {
            'slot': 66, 'name': 'Ray Scout', 'chassis_id': 0, 'weapon_id': 1, 'armor_id': 0, 'reactor_id': 1,
            'ability_flags': 0, 'stored_cost': 2, 'prototyped': True, 'obsolete_for_player': False,
        })
        old = self.native('workshop')['prototypes']
        self.assertEqual([row for row in native['prototypes'] if row['slot'] != 66], old)
        for phase, step in self.steps.items():
            self.assertEqual(self.native(phase)['prototypes'], native['prototypes'] if step['published'] else old)

    def test_city_change_measures_both_offer_sets_and_guarded_focus(self):
        self.hit('cancel-city', 'city-change', 'cancel-offers')
        self.hit('published-city', 'city-change', 'published-offers')
        self.hit('published-offers', 'production-0', 'published-focus')
        for name, ids, selected in (
            ('cancel-offers', STOCK_OPTIONS, 3),
            ('published-offers', [66, *STOCK_OPTIONS], 4),
            ('published-focus', [66, *STOCK_OPTIONS], 0),
        ):
            with self.subTest(name=name):
                picker = self.paint(name)['picker']
                self.assertEqual([row['id'] for row in picker['options']], ids)
                self.assertEqual(picker['selected_index'], selected)
                self.assertEqual((picker['columns'], picker['rows'], picker['capacity']), (5, 3, 15))
                items = self.elements(name)
                self.assertEqual(items['production-focus']['parent'], f'production-{selected}')
                self.assertTrue(all(f'production-{i}' in items for i in range(15)))
                self.assertEqual(self.trace[name]['presentation'], {'city_visible': True, 'picker_visible': True})
        active = self.elements('published-focus')
        self.assertEqual(active['production-0']['bounds'], [64, 4, 196, 109])
        self.assertEqual(active['production-focus']['bounds'], [65, 5, 195, 108])
        self.assertEqual(active['production-0-title-0']['bounds'], [101, 11, 157, 22])
        self.assertEqual(self.paint('published-focus')['picker']['options'][0],
                         {'id': 66, 'label': 'Ray Scout', 'details': ['3 turns', '2-1-1']})
        self.assertEqual(self.steps['published-close-change']['action'], 'Escape')
        self.assertFalse(self.trace['published-close-change']['presentation']['picker_visible'])

    def test_roster_reopens_named_recipe_and_all_seven_worlds_stay_equal(self):
        self.hit('published-roster', 'roster-4', 'published-select-roster')
        before = self.elements('published-roster')['roster-4']
        after = self.elements('published-select-roster')['roster-4']
        self.assertEqual(before['bounds'], [223, 538, 270, 588])
        self.assertEqual(before['label'], '3. RAY')
        self.assertFalse(before['selected'])
        self.assertTrue(after['selected'])
        self.assertEqual(self.native('published-roster')['draft']['slot'], 67)
        self.assertEqual(self.native('published-select-roster')['draft'], self.native('done-named')['draft'])
        self.assertEqual(self.paint('published-select-roster')['preview']['preview_name'], 'RAY SCOUT')
        self.assertEqual(self.native('published-finish'), self.native('publish'))
        baseline = self.native('workshop')
        self.assertEqual([row['id'] for row in baseline['world']['players']], list(range(1, 8)))
        self.assertEqual(baseline['world']['turn'], 1)
        self.assertEqual(baseline['world']['bases'][0]['raw_minerals'], 13)
        self.assertEqual(baseline['cities'][0]['current'], 0)
        self.assertEqual(baseline['cities'][0]['waiting'], [])
        for phase in self.trace:
            for key in ('world', 'cities', 'energy', 'editor'):
                self.assertEqual(self.native(phase)[key], baseline[key], (phase, key))
        inventory = {(phase, label) for _, _, label, phase, space, _ in walk_geometry(self.out, {'rectangle'})
                     if space == VIEWPORT_SPACE and isinstance(label, str)}
        self.assertIn(('cancel-typed', 'Name insertion caret'), inventory)
        self.assertIn(('published-focus', 'RAY SCOUT'), inventory)


if __name__ == '__main__':
    unittest.main()
