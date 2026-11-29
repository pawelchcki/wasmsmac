"""Verify original compact Workshop Obsolete and restoration."""

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original import EXECUTABLE_SHA256
from original_locations import VIEWPORT_SPACE, walk_geometry
from ui.workshop_quote_locations_contract import contains


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/crossfire-workshop-obsolete.json'
RECORD = UI / 'observations/smacx-gog-2.0-crossfire-workshop-obsolete.json'
FUNDED = UI / 'observations/smacx-gog-2.0-crossfire-workshop-upgrade.json'
GAME_FIELDS = ('world', 'cities', 'energy', 'editor', 'prototypes')
OPTIONS = [66, 65, 64, 2, 0, 69, 73]
GOLD = ('hold-turn', 'built-design')


class CrossfireWorkshopObsoleteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        suite = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.out, = validate_observations(cls.record, suite).values()
        cls.spec = suite['cases'][0]['input']
        cls.steps = {row['id']: row for row in cls.spec['steps']}
        cls.trace = {row['id']: row for row in cls.out['trace']}

    def native(self, phase):
        return self.trace[phase]['native']

    def paint(self, phase):
        return self.trace[phase]['paint']

    def elements(self, phase):
        return {item['id']: item for item in self.paint(phase)['elements']}

    def check_hit(self, phase, identity, next_step):
        x, y = self.steps[next_step]['action']
        left, top, right, bottom = self.elements(phase)[identity]['bounds']
        self.assertTrue(left <= x < right and top <= y < bottom)

    def test_exact_original_display_and_matched_built_unit(self):
        reference = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((reference['executable_sha256'], reference['engine_version']), (EXECUTABLE_SHA256, 'wine-11.20'))
        self.assertEqual(reference['funded_reference_sha256'], sha256(FUNDED.read_bytes()).hexdigest())
        self.assertEqual(self.out['desktop'], {'current': [800, 600], 'maximum': [800, 600]})
        self.assertEqual(list(self.trace), [*GOLD, *self.steps])
        self.assertEqual(len(self.trace), 24)
        original = read_json(FUNDED)['observations'][0]['output']['trace']
        self.assertEqual(self.out['matched_prefix'], [row['id'] for row in original[:17]])
        baseline = {point['id']: point['native'] for point in original}
        for phase in GOLD:
            self.assertEqual(self.native(phase), baseline[phase])
        before = self.native('built-design')
        unit = next(row for row in before['world']['units'] if row['runtime_id'] == 7)
        self.assertEqual((unit['owner'], unit['prototype_id'], unit['home_base_id'], unit['x'], unit['y']),
                         (1, 66, 0, 19, 67))
        self.assertEqual([player['id'] for player in before['world']['players']], list(range(1, 8)))

    def test_flag_only_changes_game_state_and_persists_on_reopen(self):
        baseline = {key: self.native('built-design')[key] for key in GAME_FIELDS}
        for phase, step in self.steps.items():
            with self.subTest(phase=phase):
                native = self.native(phase)
                expected = deepcopy(baseline)
                target = next(row for row in expected['prototypes'] if row['slot'] == 66)
                target['obsolete_for_player'] = step['marked']
                self.assertTrue(target['prototyped'])
                self.assertEqual({key: native[key] for key in GAME_FIELDS}, expected)
        for phase in ('mark', 'done-marked', 'city-marked', 'picker-marked', 'workshop-reopen', 'apply-marked'):
            slot = next(row for row in self.native(phase)['prototypes'] if row['slot'] == 66)
            self.assertTrue(slot['obsolete_for_player'])
        before = self.native('city-before')
        self.assertEqual((before['energy']['1'], before['world']['bases'][0]['raw_minerals']), (112, 0))
        self.assertEqual(before['cities'][0]['current'], 66)
        self.assertTrue(all(city['waiting'] == [] for city in before['cities']))
        self.assertEqual(self.native('restore')['draft']['slot'], 0)
        self.assertEqual(self.native('restore')['draft']['weapon_id'], 17)

    def test_workshop_marked_card_and_deliberate_restore_geometry(self):
        self.check_hit('workshop-before', 'roster-4', 'select-before')
        self.check_hit('select-before', 'obsolete', 'mark')
        self.check_hit('workshop-reopen', 'roster-0', 'select-marked')
        self.check_hit('select-marked', 'apply', 'apply-marked')
        self.check_hit('apply-marked', 'obsolete', 'restore')
        marked = (('mark', 0, False), ('workshop-reopen', 0, False), ('select-marked', 0, True),
                  ('apply-marked', 5, True))
        for phase, col, selected in marked:
            with self.subTest(phase=phase):
                name = f'roster-{col}'
                cell, = [row for row in self.paint(phase)['roster'] if row['obsolete_marker']]
                self.assertEqual((cell['column'], cell['label'], cell['selected']), (col, 'OBSOLET', selected))
                elements = self.elements(phase)
                self.assertEqual(elements[f'{name}-name-0']['bounds'], [32 + 49 * col, 542, 68 + 49 * col, 549])
                if selected:
                    self.assertEqual(elements['context-obsolete']['bounds'], [153, 464, 210, 471])
                    self.assertEqual(elements['context-active']['label'], '1 ACTIVE')
                    self.assertEqual(elements['context-building']['label'], '1 IN PRODUCTION')
        self.assertEqual(self.spec['banner_sample_seconds'], 7)
        self.assertEqual([phase for phase, step in self.steps.items() if step.get('sample_banner')],
                         ['select-marked', 'apply-marked'])
        self.assertEqual(self.paint('restore')['preview']['preview_name'], 'COLONY POD')
        self.assertEqual(self.paint('restore')['preview']['cost_minerals'], 24)
        self.assertEqual(self.elements('restore')['roster-9']['label'], '3. LASE')
        self.assertTrue(self.elements('restore')['roster-5']['selected'])

    def test_city_change_options_and_focus_follow_actual_marking(self):
        before, marked, restored = (self.paint(phase) for phase in ('picker-before', 'picker-marked', 'picker-restored'))
        options = lambda point: [row['id'] for row in point['picker']['options']]
        self.assertEqual(options(before), OPTIONS)
        self.assertEqual(options(marked), OPTIONS[1:])
        self.assertEqual(options(restored), OPTIONS)
        self.assertEqual([point['picker']['selected_index'] for point in (before, marked, restored)], [0, -1, 0])
        self.assertEqual(before['picker'], restored['picker'])
        self.assertEqual(before['picker']['options'][1:], marked['picker']['options'])
        for phase, selected in (('picker-before', [0]), ('picker-marked', []), ('picker-restored', [0])):
            with self.subTest(phase=phase):
                rows = self.elements(phase)
                cells = [rows[f'production-{i}'] for i in range(15)]
                self.assertEqual([i for i, cell in enumerate(cells) if cell['selected']], selected)
                self.assertEqual('production-focus' in rows, bool(selected))
                self.assertEqual(rows['picker-cancel']['bounds'], [503, 332, 603, 352])
                self.assertEqual(rows['picker-cancel-label']['bounds'], [525, 337, 580, 347])
                self.assertEqual([cell['native_id'] for cell in cells if cell['occupied']], options(self.paint(phase)))
                for row in rows.values():
                    self.assertTrue(contains([0, 0, 800, 600], row['bounds']))
                    if row['parent']:
                        self.assertTrue(contains(rows[row['parent']]['bounds'], row['bounds']))
        for phase, successor in (('city-before', 'picker-before'), ('city-marked', 'picker-marked'),
                                  ('city-restored', 'picker-restored')):
            self.assertEqual(self.elements(phase)['project-name']['label'], 'LASER INFANTRY')
            self.assertEqual(self.elements(phase)['city-turns']['label'], 'TURNS: 16')
            self.check_hit(phase, 'city-change', successor)
        self.assertEqual(self.trace['city-marked']['presentation'], {'city_visible': True, 'picker_visible': False})
        self.assertEqual(self.trace['picker-marked']['presentation'], {'city_visible': True, 'picker_visible': True})

    def test_location_index_preserves_painted_cells_and_native_controls(self):
        indexed = list(walk_geometry(self.out, {'rectangle'}))
        self.assertTrue(any(scope == VIEWPORT_SPACE and phase == 'picker-marked' and label == 'LASER SQUAD'
                            for _, _, label, phase, scope, _ in indexed))
        self.assertEqual(self.paint('select-before')['size'], [800, 600])
        self.assertEqual(self.paint('select-before')['native_controls']['obsolete']['native_client_bounds'],
                         self.paint('apply-marked')['native_controls']['obsolete']['native_client_bounds'])


if __name__ == '__main__':
    unittest.main()
