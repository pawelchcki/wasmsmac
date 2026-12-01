"""Verify repeated original Classic Human Genome Project Psych evidence without assets."""

from hashlib import sha256
from pathlib import Path
import unittest

from compare import read_json, validate_observations
from original_locations import MAP_TILE, VIEWPORT_SPACE, element_metadata, walk_geometry


UI = Path(__file__).with_name('ui')
CASES = UI / 'cases/classic-genome-citizen-effect-viewport.json'
RECORD = UI / 'observations/smac-gog-classic-genome-citizen-effect-viewport.json'
ADAPTER = UI / 'classic_genome_citizen_effect_viewport_original.py'
PREFIX = UI / 'observations/smac-gog-classic-secret-project-completion-viewport.json'
PREFIX_CASES = UI / 'cases/classic-secret-project-completion-viewport.json'
FUNDING = UI / 'observations/smac-gog-classic-artifact-project-viewport.json'
FUNDING_CASES = UI / 'cases/classic-artifact-project-viewport.json'
CLASSIC = '0a61eb3642df750c0d5e516c3e3efeb4ad5ae7e1ce3163617759449327952a01'
ADAPTER_SHA = 'aa1950fa8796cbf5069d5a6943f0ec9c0a13f6a6fec6a91a95e9d6f9f461d147'
BUNDLE = 'ab898cc5426e3976902c0d20c2d08ce20bc6a0ad97ad4b8d0c798fcd7255da58'
PHASES = ('bunker-psych', 'sparta-psych', 'ironholm-psych', 'bunker-psych-cycle', 'bunker-resource',
          'editor-gaian-map', 'gaian-resource', 'gaian-psych', 'base-locator', 'bunker-psych-return',
          'bunker-restored')


class ClassicGenomeCitizenEffectViewportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = read_json(CASES)
        cls.record = read_json(RECORD)
        cls.output, = validate_observations(cls.record, cls.cases).values()
        cls.completion, = validate_observations(read_json(PREFIX), read_json(PREFIX_CASES)).values()
        cls.funding, = validate_observations(read_json(FUNDING), read_json(FUNDING_CASES)).values()
        cls.steps = {step['id']: step for step in cls.output['trace']}

    def elements(self, phase):
        return {entry['id']: entry for entry in self.steps[phase]['locations']['elements']}

    def test_pinned_original_two_fresh_runs_and_entire_completion_source(self):
        ref = self.record['reference']
        self.assertEqual(self.record['repeat'], 2)
        self.assertEqual((ref['kind'], ref['engine_version'], ref['executable_sha256']),
                         ('original-executable', 'wine-11.20', CLASSIC))
        self.assertEqual((ref['contract'], ref['adapter_sha256']), (self.cases['cases'][0]['algorithm'], BUNDLE))
        self.assertEqual(sha256(ADAPTER.read_bytes()).hexdigest(), ADAPTER_SHA)
        frozen_case, = read_json(PREFIX_CASES)['cases']
        self.assertEqual(self.output['source'], {
            'case': frozen_case['id'], 'checkpoints': 20, 'title_steps': 7, 'save_steps': 5,
            'first_link_steps': 17, 'contribution_steps': 16, 'bytes_preserved': True,
            'observation_sha256': sha256(PREFIX.read_bytes()).hexdigest(),
        })
        self.assertEqual(self.output['rng_fixtures']['project_completion'], self.completion['rng_fixture'])
        self.assertEqual(tuple(self.steps), tuple(f'{when}-{phase}' for when in ('before', 'after') for phase in PHASES))

    def test_three_original_owned_bases_receive_one_talent(self):
        for label, slot, before, after in (
            ('bunker', 3, ['Content'], ['Talent']),
            ('sparta', 0, ['Content', 'Content'], ['Talent', 'Content']),
            ('ironholm', 2, ['Content'], ['Talent']),
        ):
            previous = self.steps[f'before-{label}-psych']['locations']
            current = self.steps[f'after-{label}-psych']['locations']
            self.assertEqual((previous['mission_year'], current['mission_year']), (2169, 2170))
            for view in (previous, current):
                self.assertEqual((view['city_slot'], view['faction_slot'], view['population']), (slot, 5, len(before)))
                self.assertEqual(view['selected_tab'], 'PSYCH')
            unmodified = {'label': 'Unmodified', 'portraits': before}
            self.assertEqual((previous['inhabitants'], previous['psych']), (before, [unmodified]))
            self.assertEqual((current['inhabitants'], current['psych']),
                             (after, [unmodified, {'label': 'Secret Projects', 'portraits': after}]))
            self.assertEqual(current['flows'], previous['flows'])
            elements = self.elements(f'after-{label}-psych')
            for identity, bounds in (
                ('psych-tab', [466, 234, 594, 254]), ('secret-projects', [454, 87, 542, 98]),
                ('secret-projects-portrait-0', [205, 74, 235, 112]),
                ('inhabitants-portrait-0', [268, 460, 306, 508]),
            ):
                self.assertEqual(elements[identity]['bounds'], bounds, (label, identity))
            self.assertEqual(elements['inhabitants-portrait-0']['label'], 'Talent')
            self.assertEqual('built-project' in elements, label == 'bunker')

    def test_non_owner_keeps_content_while_original_nutrients_change(self):
        previous = self.steps['before-gaian-psych']['locations']
        current = self.steps['after-gaian-psych']['locations']
        for view in (previous, current):
            self.assertEqual((view['city_slot'], view['faction_slot'], view['population']), (1, 1, 2))
            self.assertEqual(view['inhabitants'], ['Content', 'Content'])
            self.assertEqual(view['psych'], [{'label': 'Unmodified', 'portraits': ['Content', 'Content']}])
        self.assertEqual((previous['flows']['nutrients'], current['flows']['nutrients']), ([4, 4, 0], [5, 4, 1]))
        self.assertEqual((self.elements('before-gaian-psych')['energy']['label'],
                          self.elements('after-gaian-psych')['energy']['label']), ('ENERGY: 87', 'ENERGY: 83'))
        self.assertNotIn('secret-projects', self.elements('after-gaian-psych'))
        for when in ('before', 'after'):
            self.assertIn('edit-base', self.elements(f'{when}-gaian-psych'))
            self.assertEqual(self.elements(f'{when}-base-locator')['zoom']['bounds'], [403, 190, 479, 210])
            self.assertEqual(self.steps[f'{when}-bunker-restored']['locations']['city_slot'], 3)
            self.assertEqual(self.steps[f'{when}-bunker-restored']['locations']['selected_tab'], 'RESOURCE')
            self.assertEqual(self.steps[f'{when}-gaian-psych']['camera']['target_tile_xy'], [28, 12])
            self.assertEqual(self.steps[f'{when}-bunker-restored']['camera']['target_tile_xy'], [30, 20])

    def test_native_world_and_city_allocations_guard_both_surveys(self):
        for phase, frozen in (('before', self.funding['trace'][-1]), ('after', self.completion['trace'][-1])):
            checkpoints = [step for key, step in self.steps.items() if key.startswith(phase)]
            for step in checkpoints:
                for key in ('world', 'waypoints', 'tiles'):
                    self.assertEqual(step[key], frozen[key], (step['id'], key))
                self.assertEqual((len(step['world']['players']), len(step['world']['bases']), len(step['world']['units'])),
                                 (7, 6, 9))
                self.assertEqual(step['allocations'], checkpoints[0]['allocations'])
        initial = self.steps['before-bunker-psych']['allocations']
        completed = self.steps['after-bunker-psych']['allocations']
        for slot in (0, 2, 3):
            self.assertEqual(initial[slot], completed[slot])
            self.assertEqual(completed[slot]['specialist_count'], 0)
        self.assertEqual((initial[1]['worked_tile_mask'], completed[1]['worked_tile_mask']), (259, 2051))

    def test_painted_and_native_geometry_is_indexed(self):
        rows = list(walk_geometry(self.output, ('rectangle', 'point')))
        for kind, path, _, phase, space, bounds in rows:
            if kind == 'rectangle':
                self.assertEqual((space, element_metadata(self.output, path, space)['viewport_size']),
                                 (VIEWPORT_SPACE, [800, 600]), phase)
                left, top, right, bottom = bounds
                self.assertTrue(0 <= left < right <= 800 and 0 <= top < bottom <= 600, (phase, bounds))
        for label, phase, point in (
            ('Bunker 118', 'after-bunker-psych', [30, 20]),
            ('Sparta Command', 'after-sparta-psych', [22, 26]),
            ('Ironholm', 'after-ironholm-psych', [23, 21]),
            ("Gaia's High Garden", 'after-gaian-psych', [28, 12]),
        ):
            self.assertTrue(any(kind == 'point' and name == label and step == phase and space == MAP_TILE and bounds == point
                                for kind, _, name, step, space, bounds in rows), (label, phase, point))


if __name__ == '__main__':
    unittest.main()
