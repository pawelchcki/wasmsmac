import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, walk_geometry
from ui.classic_monolith_automation_original import CASES, DECISION_CASE, OPTION, TAB, fingerprint


RECORD = CASES.parent.parent / 'observations/smac-gog-classic-monolith-automation.json'
EXECUTABLE = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'


def controls(step):
    return {element['id']: element for element in step['locations']['elements']}


def checkbox(step):
    return next(row for row in step['locations']['rows'] if row['label'] == OPTION)


class ClassicMonolithAutomationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = read_json(RECORD)
        cls.cases = validate_observations(cls.archive, read_json(CASES))
        cls.steps = {case['choice']: {step['id']: step for step in case['trace']} for case in cls.cases.values()}

    def test_exact_original_source_and_all_faction_locations(self):
        self.assertEqual(self.archive['repeat'], 2)
        reference = self.archive['reference']
        self.assertEqual((reference['kind'], reference['engine_version'], reference['executable_sha256']),
                         ('original-executable', 'wine-11.20', EXECUTABLE))
        self.assertEqual(reference['adapter_sha256'], fingerprint())
        for case in self.cases.values():
            self.assertEqual((case['space'], case['size']), (VIEWPORT_SPACE, [800, 600]))
            self.assertEqual(case['source']['decision_case'], DECISION_CASE)
            self.assertEqual(case['source']['matched_editor_checkpoints'], 14)
            self.assertEqual(case['source']['matched_movement_checkpoints'], 12)
            self.assertEqual(case['rng_fixture'], {'seed': 1, 'readback': {'crt': 1, 'game': 1}})
            for step in case['trace']:
                self.assertEqual([player['slot'] for player in step['world']['players']], list(range(1, 8)))
                self.assertEqual((len(step['world']['bases']), len(step['world']['units'])), (6, 9))

    def test_original_preference_changes_only_for_always_and_survives_reopen(self):
        for choice, steps in self.steps.items():
            active = choice == 'always'
            for phase, checked in (('before-choice', False), ('after-choice', active), ('reopened', active)):
                page = steps[f'{phase}-automation']
                self.assertEqual(page['locations']['selected_tab'], TAB)
                self.assertEqual(len(page['locations']['rows']), 14)
                row = checkbox(page)
                self.assertEqual(row['checked'], checked)
                self.assertEqual(row['label_bounds'], [328, 328, 490, 342])
                self.assertEqual(row['checkbox_bounds'], [306, 325, 324, 343] if checked else [307, 326, 323, 342])
                self.assertEqual(steps[f'{phase}-basic']['world'], page['world'])
                self.assertEqual(steps[f'{phase}-map']['world'], page['world'])
                self.assertEqual(controls(steps[f'{phase}-map'])['menu']['bounds'], [10, 363, 116, 377])

    def test_both_original_choices_repair_same_actor_with_distinct_report(self):
        for choice, steps in self.steps.items():
            focused = steps['monolith-choice-focused']
            self.assertEqual(focused['locations']['selected'], choice)
            expected_bounds = [153, 294, 644, 313] if choice == 'always' else [153, 272, 644, 291]
            self.assertEqual(controls(focused)[choice]['bounds'], expected_bounds)
            self.assertTrue(controls(focused)[choice]['selected'])
            self.assertEqual(focused['world'], steps['monolith-choice-default']['world'])
            actor = focused['world']['units'][6]
            self.assertEqual((actor['x'], actor['y'], actor['damage'], actor['moves_spent']), (28, 18, 5, 3))
            final = steps['monolith-result-map']['world']['units'][6]
            self.assertEqual((final['x'], final['y'], final['damage'], final['moves_spent']), (28, 18, 0, 6))
            self.assertEqual(steps['reopened-map']['world'], steps['monolith-result-map']['world'])
        once = self.steps['investigate']
        self.assertEqual(once['single-investigation-result']['locations']['announced_morale'], 'Veteran (+)')
        always = self.steps['always']
        self.assertEqual(always['monolith-result-map']['input_viewport_point'], [398, 332])
        self.assertEqual(always['monolith-result-map']['world'], once['monolith-result-map']['world'])
        self.assertNotIn('single-investigation-result', always)

    def test_original_locations_index_preference_and_native_rover(self):
        for case in self.cases.values():
            points = [(kind, phase, space, geometry) for kind, _, _, phase, space, geometry in
                      walk_geometry(case, ('rectangle', 'point'))]
            self.assertIn(('point', 'monolith-result-map', MAP_TILE, [28, 18]), points)
            self.assertIn(('rectangle', 'reopened-automation', VIEWPORT_SPACE, [328, 328, 490, 342]), points)
